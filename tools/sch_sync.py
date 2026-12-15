#!/usr/bin/env python3
"""
sch_sync.py - build a schematic from a traced board, one IC at a time.

Places symbols for board parts and attaches a short wire stub plus a net label
to every pin, using the pad/net list written by board_nets.py. Can be re-run
at any time: labels written by this script are tracked by UUID in a sidecar
file and are replaced on the next run, so swapping a placeholder symbol for
the real one only needs an edit of the mapping file and another run.

Usage:
    python3 sch_sync.py driver_board.kicad_sch driver_board_pads.csv \\
        --map ic_symbols.csv --lib umacore.kicad_sym [--lib 74xx=/path/74xx.kicad_sym]
        [--only IC5,IC7] [--out other.kicad_sch] [--dry-run]

Mapping file (CSV, ';'-separated, '#' lines ignored): ref;lib_id[;anything]
  - ref not yet in the schematic          -> symbol is placed (all units)
  - ref present with a different lib_id   -> symbol is replaced in place
  - ref present with the same lib_id      -> left as is
  - lib_id blank                          -> ref is ignored
Symbols are taken from the schematic's own symbol cache if present there,
otherwise from the --lib files (nickname = file name without extension,
or given as nick=path).

Labels:
  - every visible pin whose pad has a net (or a copper group) gets a stub and
    a local label; pads without any connection get nothing
  - hidden pins (e.g. power pins of 74xx symbols) cannot carry a label; they
    are listed together with the board net they should end up on
  - symbols whose reference is not on the board are left alone

Close the schematic editor before running. The original file is kept as
<name>.kicad_sch.bak; open the result in KiCad and save once to normalise it.

Written with Claude (Anthropic).
"""
import argparse
import copy
import csv
import json
import math
import os
import re
import shutil
import sys
import uuid
from collections import defaultdict

STUB = 2.54          # wire stub length, mm
GRID = 2.54          # placement grid, mm
CHAR_W = 1.1         # rough label width per character, mm (for layout only)
ROW_WIDTH = 520.0    # max. width of a row of newly placed symbols, mm
PAPERS = [("A4", 297, 210), ("A3", 420, 297), ("A2", 594, 420), ("A1", 841, 594), ("A0", 1189, 841)]


# ------------------------------------------------------------------ s-expressions
class Q(str):
    """Quoted string; holds the raw (still escaped) text between the quotes."""


TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')


def parse(text):
    stack = [[]]
    for m in TOKEN.finditer(text):
        t = m.group()
        if t == "(":
            stack.append([])
        elif t == ")":
            node = stack.pop()
            stack[-1].append(node)
        elif t[0] == '"':
            stack[-1].append(Q(t[1:-1]))
        else:
            stack[-1].append(t)
    return stack[0][0]


def q(text):
    return Q(str(text).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n"))


def unq(s):
    return re.sub(r"\\(.)", lambda m: "\n" if m.group(1) == "n" else m.group(1), s)


def num(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def dump(node, ind=0):
    pad = "\t" * (ind + 1)
    out = "(" + str(node[0])
    prev_list = False
    for c in node[1:]:
        if isinstance(c, list):
            out += "\n" + pad + dump(c, ind + 1)
            prev_list = True
        else:
            a = f'"{c}"' if isinstance(c, Q) else str(c)
            out += ("\n" + pad + a) if prev_list else (" " + a)
    if prev_list:
        out += "\n" + "\t" * ind
    return out + ")"


def find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            return c
    return None


def findall(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def new_uuid():
    return q(str(uuid.uuid4()))


def natural_key(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", str(s))]


# ------------------------------------------------------------------ symbol libraries
def load_lib(path):
    with open(path, encoding="utf-8") as f:
        root = parse(f.read())
    return {unq(s[1]): s for s in findall(root, "symbol")}


def flatten(name, lib):
    """Resolve '(extends ...)' so the symbol can be embedded on its own."""
    sym = lib[name]
    ext = find(sym, "extends")
    if not ext:
        return copy.deepcopy(sym)
    base_name = unq(ext[1])
    base = flatten(base_name, lib)
    out = [x for x in base if not (isinstance(x, list) and x[0] == "property")]
    out[1] = q(name)
    props = {unq(p[1]): p for p in findall(base, "property")}
    for p in findall(sym, "property"):
        props[unq(p[1])] = copy.deepcopy(p)
    insert_at = next((i for i, x in enumerate(out) if isinstance(x, list) and x[0] == "symbol"), len(out))
    out[insert_at:insert_at] = list(props.values())
    for sub in findall(out, "symbol"):
        sub[1] = q(re.sub("^" + re.escape(base_name) + "_", name + "_", unq(sub[1])))
    return out


def sub_symbols(libsym):
    """(unit, body_style, node) for every sub-symbol."""
    res = []
    for sub in findall(libsym, "symbol"):
        m = re.search(r"_(\d+)_(\d+)$", unq(sub[1]))
        if m:
            res.append((int(m.group(1)), int(m.group(2)), sub))
    return res


def units_of(libsym):
    u = sorted({unit for unit, _, _ in sub_symbols(libsym) if unit > 0})
    return u or [1]


def pins_of(libsym, unit, style=1):
    pins = []
    for u, s, sub in sub_symbols(libsym):
        if u not in (0, unit) or s not in (0, style):
            continue
        for p in findall(sub, "pin"):
            at = find(p, "at")
            hide = find(p, "hide")
            pins.append({
                "type": p[1],
                "unit": u,
                "x": float(at[1]), "y": float(at[2]),
                "angle": float(at[3]) if len(at) > 3 else 0.0,
                "length": float(find(p, "length")[1]) if find(p, "length") else 0.0,
                "hidden": (hide is not None and (len(hide) < 2 or hide[1] == "yes")) or "hide" in p,
                "name": unq(find(p, "name")[1]) if find(p, "name") else "",
                "number": unq(find(p, "number")[1]) if find(p, "number") else "",
            })
    return pins


def lib_bbox(libsym, unit, style=1):
    """Body + pins bounding box in library coordinates (y up)."""
    xs, ys = [0.0], [0.0]
    for u, s, sub in sub_symbols(libsym):
        if u not in (0, unit) or s not in (0, style):
            continue
        for g in sub:
            if not isinstance(g, list):
                continue
            if g[0] in ("rectangle",):
                for k in ("start", "end"):
                    xs.append(float(find(g, k)[1]))
                    ys.append(float(find(g, k)[2]))
            elif g[0] in ("polyline", "bezier"):
                for p in findall(find(g, "pts"), "xy"):
                    xs.append(float(p[1]))
                    ys.append(float(p[2]))
            elif g[0] == "circle":
                c, r = find(g, "center"), float(find(g, "radius")[1])
                xs += [float(c[1]) - r, float(c[1]) + r]
                ys += [float(c[2]) - r, float(c[2]) + r]
    for p in pins_of(libsym, unit, style):
        a = math.radians(p["angle"])
        xs += [p["x"], p["x"] + p["length"] * math.cos(a)]
        ys += [p["y"], p["y"] + p["length"] * math.sin(a)]
    return min(xs), min(ys), max(xs), max(ys)


# ------------------------------------------------------------------ geometry
def xform(x, y, rot, mirror):
    """Library vector (y up) -> schematic vector (y down) for a placed symbol."""
    u, v = x, -y
    a = math.radians(rot)
    u, v = u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a)
    if mirror == "x":
        v = -v
    elif mirror == "y":
        u = -u
    return u, v


def snap(v):
    return round(v * 10000) / 10000


# ------------------------------------------------------------------ schematic model
class Schematic:
    def __init__(self, path):
        self.path = path
        with open(path, encoding="utf-8") as f:
            self.root = parse(f.read())
        self.uuid = unq(find(self.root, "uuid")[1])
        self.project = os.path.splitext(os.path.basename(path))[0]
        self.libsyms = find(self.root, "lib_symbols")
        if self.libsyms is None:
            self.libsyms = ["lib_symbols"]
            self.root.insert(self.root.index(find(self.root, "paper")) + 1, self.libsyms)

    def embedded(self):
        return {unq(s[1]): s for s in findall(self.libsyms, "symbol")}

    def instances(self):
        return [s for s in self.root if isinstance(s, list) and s and s[0] == "symbol" and find(s, "lib_id")]

    def ref_of(self, inst):
        inst_node = find(inst, "instances")
        if inst_node:
            for proj in findall(inst_node, "project"):
                for path in findall(proj, "path"):
                    r = find(path, "reference")
                    if r:
                        return unq(r[1])
        for p in findall(inst, "property"):
            if unq(p[1]) == "Reference":
                return unq(p[2])
        return None

    def by_ref(self):
        d = defaultdict(list)
        for s in self.instances():
            d[self.ref_of(s)].append(s)
        for v in d.values():
            v.sort(key=lambda s: int(find(s, "unit")[1]) if find(s, "unit") else 1)
        return d

    def remove_uuids(self, uuids):
        uuids = set(uuids)
        keep = []
        n = 0
        for c in self.root:
            if isinstance(c, list) and c and c[0] in ("wire", "label", "no_connect", "junction"):
                u = find(c, "uuid")
                if u and unq(u[1]) in uuids:
                    n += 1
                    continue
            keep.append(c)
        self.root[:] = keep
        return n

    def append(self, node):
        idx = next((i for i, c in enumerate(self.root) if isinstance(c, list) and c[0] == "sheet_instances"),
                   len(self.root))
        self.root.insert(idx, node)

    def remove(self, node):
        self.root.remove(node)

    def write(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(dump(self.root) + "\n")


def inst_geometry(sch, inst, libsym):
    at = find(inst, "at")
    X, Y = float(at[1]), float(at[2])
    rot = float(at[3]) if len(at) > 3 else 0.0
    m = find(inst, "mirror")
    mirror = m[1] if m else None
    unit = int(find(inst, "unit")[1]) if find(inst, "unit") else 1
    style_node = find(inst, "body_style") or find(inst, "convert")
    style = int(style_node[1]) if style_node else 1
    return X, Y, rot, mirror, unit, style


def make_prop(name, value, x, y, hide=False):
    p = ["property", q(name), q(value), ["at", num(x), num(y), "0"]]
    if hide:
        p.append(["hide", "yes"])
    p += [["show_name", "no"], ["do_not_autoplace", "no"],
          ["effects", ["font", ["size", "1.27", "1.27"]]]]
    return p


def make_instance(sch, lib_id, libsym, ref, unit, X, Y, value, footprint):
    x0, y0, x1, y1 = lib_bbox(libsym, unit)
    node = ["symbol",
            ["lib_id", q(lib_id)],
            ["at", num(X), num(Y), "0"],
            ["unit", str(unit)],
            ["body_style", "1"],
            ["exclude_from_sim", "no"],
            ["in_bom", "yes"],
            ["on_board", "yes"],
            ["in_pos_files", "yes"],
            ["dnp", "no"],
            ["uuid", new_uuid()],
            make_prop("Reference", ref, X, Y - y1 - 1.27),
            make_prop("Value", value, X, Y - y0 + 1.27),
            make_prop("Footprint", footprint, X, Y, True),
            make_prop("Datasheet", "", X, Y, True),
            make_prop("Description", "", X, Y, True)]
    for p in pins_of(libsym, unit):
        node.append(["pin", q(p["number"]), ["uuid", new_uuid()]])
    node.append(["instances", ["project", q(sch.project),
                               ["path", q("/" + sch.uuid), ["reference", q(ref)], ["unit", str(unit)]]]])
    return node


def make_wire(a, b):
    return ["wire", ["pts", ["xy", num(a[0]), num(a[1])], ["xy", num(b[0]), num(b[1])]],
            ["stroke", ["width", "0"], ["type", "default"]], ["uuid", new_uuid()]]


def make_label(text, p, direction, kind="label"):
    """Local label, or with kind='global_label' a global one (net name without sheet prefix)."""
    dx, dy = direction
    if abs(dx) >= abs(dy):
        angle, just = ("0", "left") if dx > 0 else ("180", "right")
    else:
        angle, just = ("90", "left") if dy < 0 else ("270", "right")
    if kind == "global_label":
        return ["global_label", q(text), ["shape", "passive"], ["at", num(p[0]), num(p[1]), angle],
                ["fields_autoplaced", "yes"],
                ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", just]],
                ["uuid", new_uuid()],
                ["property", q("Intersheetrefs"), q("${INTERSHEET_REFS}"), ["at", num(p[0]), num(p[1]), "0"],
                 ["hide", "yes"], ["show_name", "no"], ["do_not_autoplace", "no"],
                 ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", just]]]]
    return ["label", q(text), ["at", num(p[0]), num(p[1]), angle],
            ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", just, "bottom"]],
            ["uuid", new_uuid()]]


# ------------------------------------------------------------------ inputs
def read_pads(path):
    pads = defaultdict(dict)
    meta = {}
    dup = set()
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            ref, pad = r["ref"], r["pad"]
            if pad in pads[ref] and pads[ref][pad] != r["label"]:
                dup.add(ref)
            pads[ref][pad] = r["label"]
            meta.setdefault(ref, (r["value"], r["footprint"]))
    return pads, meta, dup


def read_map(path):
    m = {}
    with open(path, newline="", encoding="utf-8") as f:
        rows = [line for line in f if line.strip() and not line.lstrip().startswith("#")]
    for r in csv.reader(rows, delimiter=";"):
        if not r or r[0] == "ref":
            continue
        lib_id = r[1].strip() if len(r) > 1 else ""
        if lib_id:
            m[r[0].strip()] = lib_id
    return m


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description="Place symbols and net labels from a traced board.")
    ap.add_argument("schematic")
    ap.add_argument("pads_csv", help="<board>_pads.csv from board_nets.py")
    ap.add_argument("--map", help="ref;lib_id mapping (CSV)")
    ap.add_argument("--lib", action="append", default=[], help="symbol library, [nick=]path; repeatable")
    ap.add_argument("--only", help="comma-separated refs to (re)process")
    ap.add_argument("--out", help="write here instead of overwriting the schematic")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    sch = Schematic(args.schematic)
    pads, board_meta, dup_refs = read_pads(args.pads_csv)
    mapping = read_map(args.map) if args.map else {}
    only = set(args.only.split(",")) if args.only else None
    libs = {}
    for spec in args.lib:
        nick, path = spec.split("=", 1) if "=" in spec and not os.path.exists(spec) else (
            os.path.splitext(os.path.basename(spec))[0], spec)
        libs[nick] = load_lib(path)

    out_path = args.out or args.schematic
    side_path = os.path.splitext(out_path)[0] + ".sch_sync.json"
    side_in = os.path.splitext(args.schematic)[0] + ".sch_sync.json"
    sidecar = {}
    if os.path.exists(side_in):
        with open(side_in, encoding="utf-8") as f:
            sidecar = json.load(f)

    warnings = []

    def resolve(lib_id):
        emb = sch.embedded()
        if lib_id in emb:
            return emb[lib_id]
        nick, _, name = lib_id.partition(":")
        if nick in libs and name in libs[nick]:
            sym = flatten(name, libs[nick])
            sym[1] = q(lib_id)
            sch.libsyms.append(sym)
            return sym
        return None

    # ---------------- place / replace symbols
    by_ref = sch.by_ref()
    placed, replaced = [], []
    to_place = []                               # (ref, lib_id, libsym, anchor or None)
    for ref in sorted(mapping, key=natural_key):
        if only and ref not in only:
            continue
        lib_id = mapping[ref]
        insts = by_ref.get(ref, [])
        if insts and all(unq(find(i, "lib_id")[1]) == lib_id for i in insts):
            continue
        libsym = resolve(lib_id)
        if libsym is None:
            warnings.append(f"{ref}: symbol {lib_id} not found (schematic cache or --lib)")
            continue
        anchor = None
        if insts:
            at = find(insts[0], "at")
            anchor = (float(at[1]), float(at[2]))
            sch.remove_uuids(sidecar.pop(ref, []))
            for i in insts:
                sch.remove(i)
            replaced.append(ref)
        else:
            placed.append(ref)
        to_place.append((ref, lib_id, libsym, anchor))

    # layout for symbols without an anchor: rows below everything that exists
    emb = sch.embedded()
    bottom = 0.0
    for inst in sch.instances():
        lsym = emb.get(unq(find(inst, "lib_id")[1]))
        if lsym is None:
            continue
        X, Y, rot, mir, unit, style = inst_geometry(sch, inst, lsym)
        x0, y0, x1, y1 = lib_bbox(lsym, unit, style)
        bottom = max(bottom, Y - y0 + 5)
    for c in sch.root:
        if isinstance(c, list) and c and c[0] in ("label", "wire"):
            pts = [find(c, "at")] if c[0] == "label" else findall(find(c, "pts"), "xy")
            bottom = max([bottom] + [float(p[2]) + 3 for p in pts])
    cur_x, cur_y, row_h = 25.4, math.ceil((bottom + 10) / GRID) * GRID if bottom else 25.4, 0.0
    max_x, max_y = 0.0, 0.0

    for ref, lib_id, libsym, anchor in to_place:
        value, footprint = board_meta.get(ref, (lib_id.split(":")[-1], ""))
        labels = [t for t in pads.get(ref, {}).values() if t]
        lab_w = STUB + CHAR_W * max([len(t) for t in labels] + [4]) + GRID
        for k, unit in enumerate(units_of(libsym)):
            x0, y0, x1, y1 = lib_bbox(libsym, unit)
            w = (x1 - x0) + 2 * lab_w
            h = (y1 - y0) + 4 * GRID
            if anchor:
                X = anchor[0] + k * math.ceil(w / GRID) * GRID
                Y = anchor[1]
            else:
                if cur_x + w > ROW_WIDTH and cur_x > 25.4:
                    cur_x, cur_y, row_h = 25.4, cur_y + row_h, 0.0
                X = round((cur_x + lab_w - x0) / GRID) * GRID
                Y = round((cur_y + y1 + 2 * GRID) / GRID) * GRID
                cur_x += math.ceil(w / GRID) * GRID
                row_h = max(row_h, math.ceil(h / GRID) * GRID)
            max_x = max(max_x, X + x1 + lab_w)
            max_y = max(max_y, Y - y0 + 2 * GRID)
            sch.append(make_instance(sch, lib_id, libsym, ref, unit, X, Y, value, footprint))

    # ---------------- labels
    by_ref = sch.by_ref()
    emb = sch.embedded()
    hidden_report, labelled, foreign = [], 0, []
    for ref in sorted(by_ref, key=natural_key):
        if only and ref not in only:
            continue
        if ref not in pads:
            foreign.append(ref)
            continue
        if ref in dup_refs:
            warnings.append(f"{ref}: reference used twice on the board - no labels written")
            continue
        sch.remove_uuids(sidecar.pop(ref, []))
        new_ids, used_pins, common_done = [], set(), False
        for inst in by_ref[ref]:
            lsym = emb.get(unq(find(inst, "lib_id")[1]))
            if lsym is None:
                warnings.append(f"{ref}: symbol {unq(find(inst, 'lib_id')[1])} missing from schematic cache")
                continue
            X, Y, rot, mir, unit, style = inst_geometry(sch, inst, lsym)
            if rot % 90 or mir:
                if mir:
                    warnings.append(f"{ref}: mirrored symbol - check label positions")
            for p in pins_of(lsym, unit, style):
                if p["unit"] == 0 and common_done:
                    continue
                used_pins.add(p["number"])
                net = pads[ref].get(p["number"])
                if net is None:
                    warnings.append(f"{ref}: pin {p['number']} has no pad on the board")
                    continue
                if p["hidden"]:
                    hidden_report.append((ref, p["number"], p["name"], net))
                    continue
                if not net:
                    continue
                dx, dy = xform(p["x"], p["y"], rot, mir)
                pin_pt = (snap(X + dx), snap(Y + dy))
                a = math.radians(p["angle"] + 180)
                ux, uy = xform(math.cos(a), math.sin(a), rot, mir)
                end = (snap(pin_pt[0] + STUB * ux), snap(pin_pt[1] + STUB * uy))
                w, lb = make_wire(pin_pt, end), make_label(net, end, (ux, uy))
                sch.append(w)
                sch.append(lb)
                new_ids += [unq(w[-1][1]), unq(lb[-1][1])]
                labelled += 1
            common_done = True
        sidecar[ref] = new_ids
        missing = sorted((n for n, t in pads[ref].items() if t and n not in used_pins), key=natural_key)
        if missing:
            warnings.append(f"{ref}: connected pads without a symbol pin: {', '.join(missing)}")

    # ---------------- paper size
    paper = find(sch.root, "paper")
    if paper and max_x:
        cur = next((i for i, (n, _, _) in enumerate(PAPERS) if n == unq(paper[1])), 0)
        need = next((i for i, (n, w, h) in enumerate(PAPERS) if max_x + 15 <= w and max_y + 40 <= h),
                    len(PAPERS) - 1)
        if need > cur:
            paper[1] = q(PAPERS[need][0])
            print(f"paper enlarged to {PAPERS[need][0]}")

    # ---------------- report
    print(f"placed: {len(placed)}, replaced: {len(replaced)}, labels written: {labelled}")
    if replaced:
        print("replaced: " + ", ".join(replaced))
    if foreign:
        print("not on the board (left alone): " + ", ".join(sorted(foreign, key=natural_key)))
    if hidden_report:
        print("\nHIDDEN PINS - no label possible, the net name must match the pin name:")
        for ref, n, name, net in hidden_report:
            print(f"  {ref}.{n} '{name}' <- board net {net or '(none)'}")
    if warnings:
        print("\nWARNINGS:")
        for w in warnings:
            print("  " + w)

    if args.dry_run:
        print("\ndry run - nothing written")
        return
    if out_path == args.schematic:
        shutil.copy2(args.schematic, args.schematic + ".bak")
    sch.write(out_path)
    with open(side_path, "w", encoding="utf-8") as f:
        json.dump(sidecar, f, indent=1, sort_keys=True)
    print(f"\nwritten: {out_path}, {side_path}")


if __name__ == "__main__":
    main()
