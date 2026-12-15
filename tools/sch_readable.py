#!/usr/bin/env python3
"""
sch_readable.py - gate-level schematic generated from the traced board.

Same netlist as the board (or board + overlay), drawn for reading:
  - multi-unit logic symbols (KiCad 74xx library): one symbol per gate,
    supply units collected in their own block
  - chains of gates (e.g. inverter delay lines) are found automatically and
    drawn as a row of gates wired output to input; a net that also goes
    elsewhere gets a label on the wire
  - every other pin gets a short stub and a global label with the net name

Rebuilt from scratch on every run; do not edit by hand.

Usage
  python3 sch_readable.py pads.csv parts.csv blocks.csv out.kicad_sch
      --lib 74xx=/usr/share/kicad/symbols/74xx.kicad_sym --lib umacore=umacore.kicad_sym
      [--overlay prediction.csv] [--uuid ...] [--project ...] [--title ...]

parts.csv   ref;lib_id;value      (lib_id with nickname, e.g. 74xx:74LS04)
blocks.csv  block;title;x0;y0;x1;y1;refs   (refs: parts in this block; the block
            named 'power' receives the supply units of all multi-unit parts)

Written with Claude (Anthropic).
"""
import argparse
import datetime
import math
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sch_sync import (units_of, q, unq, num, dump, find, findall, load_lib, flatten, pins_of, lib_bbox,  # noqa: E402
                      make_wire, make_label, new_uuid, natural_key, PAPERS, make_instance)
from sch_build import read_rows, read_pads, default_symbol, apply_overlay, text_node, rect_node  # noqa: E402

G = 2.54
STUB = 2.54
CW = 1.15          # label width per character, mm
LABEL_PAD = 3.0    # global label shape


def snap(v, g=G):
    return round(v / g) * g


def lab_w(text):
    return CW * len(text) + LABEL_PAD if text else 0.0


class Unit:
    def __init__(self, ref, unit, lib_id, libsym, value, footprint):
        self.ref, self.unit, self.lib_id, self.libsym = ref, unit, lib_id, libsym
        self.value, self.footprint = value, footprint
        self.pins = [p for p in pins_of(libsym, unit) if p["unit"] in (0, unit)]
        self.multi = len(units_of(libsym)) > 1
        self.power = self.multi and all(p["type"] == "power_in" for p in self.pins)
        self.bbox = lib_bbox(libsym, unit)
        self.X = self.Y = None

    @property
    def ins(self):
        return [p for p in self.pins if p["type"] == "input"]

    @property
    def outs(self):
        return [p for p in self.pins if p["type"] in ("output", "open_collector")]

    def pin_xy(self, p):
        return (self.X + p["x"], self.Y - p["y"])

    def key(self):
        return f"{self.ref}/{self.unit}"


def main():
    ap = argparse.ArgumentParser(description="Gate-level schematic from the traced board.")
    ap.add_argument("pads_csv")
    ap.add_argument("parts_csv")
    ap.add_argument("blocks_csv")
    ap.add_argument("out")
    ap.add_argument("--lib", action="append", default=[])
    ap.add_argument("--overlay")
    ap.add_argument("--uuid")
    ap.add_argument("--project")
    ap.add_argument("--title", default="UMACORE driver board - readable")
    args = ap.parse_args()

    pads, meta, dups = read_pads(args.pads_csv)
    parts = {}
    for r in read_rows(args.parts_csv):
        if r[0] != "ref":
            parts[r[0]] = (r[1], r[2] if len(r) > 2 else "")
    notes = []
    if args.overlay:
        sym_over = {}
        notes = apply_overlay(read_rows(args.overlay), pads, sym_over)
        readable = {"74121": "74xx:74LS121", "74122": "74xx:74LS122", "7404": "74xx:74LS04",
                    "7400": "74xx:74LS00", "7442": "74xx:74LS42", "7475": "74xx:74LS75"}
        for ref, (sym, val) in sym_over.items():
            parts[ref] = (sym if ":" in sym else readable.get(sym, "umacore:" + sym), val)

    libs = {}
    for spec in args.lib:
        nick, path = spec.split("=", 1)
        libs[nick] = load_lib(path)
    used = {}

    def libsym_for(lib_id):
        if lib_id not in used:
            nick, name = lib_id.split(":", 1)
            s = flatten(name, libs[nick])
            s[1] = q(lib_id)
            used[lib_id] = s
        return used[lib_id]

    # nets: (ref, pin) -> name, and members per net
    members = {}
    for ref, m in pads.items():
        for pin, net in m.items():
            if net:
                members.setdefault(net, set()).add((ref, pin))

    # units
    units = {}
    for ref in sorted(pads, key=natural_key):
        if ref in parts:
            lib_id, value = parts[ref]
        else:
            s = default_symbol(ref)
            if not s:
                continue
            lib_id, value = "umacore:" + s, meta.get(ref, ("", ""))[0]
        ls = libsym_for(lib_id)
        for u in units_of(ls):
            units[(ref, u)] = Unit(ref, u, lib_id, ls, value, meta.get(ref, ("", ""))[1])

    def net_of(un, p):
        return pads.get(un.ref, {}).get(p["number"], "")

    # blocks
    blocks = []
    assigned = set()
    power_block = None
    for r in read_rows(args.blocks_csv):
        if r[0] == "block":
            continue
        b = {"name": r[0], "title": r[1], "box": tuple(float(v) for v in r[2:6]),
             "refs": r[6].split() if len(r) > 6 else [], "units": []}
        blocks.append(b)
        if r[0] == "power":
            power_block = b
    for b in blocks:
        for ref in b["refs"]:
            for (r2, u), un in units.items():
                if r2 == ref and (r2, u) not in assigned and not (un.power and power_block):
                    b["units"].append(un)
                    assigned.add((r2, u))
    if power_block:
        power_block["units"] += [un for un in units.values() if un.power]
        assigned.update((un.ref, un.unit) for un in units.values() if un.power)
    rest = [un for k, un in units.items() if k not in assigned]
    if rest:
        blocks[-1]["units"] += rest

    items, wires_done = [], set()   # wires_done: (ref, pin) already wired in a chain

    def add_label(un, p, text):
        x, y = un.pin_xy(p)
        d = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[int(p["angle"]) % 360]
        end = (x + STUB * d[0], y + STUB * d[1])
        items.append(make_wire((x, y), end))
        items.append(make_label(text, end, d, "global_label"))

    max_x = max_y = 0.0
    for b in blocks:
        x0, y0, x1, y1 = b["box"]
        top = y0 + 2.54
        if b["title"]:
            items.append(rect_node(x0, y0, x1, y1))
            items.append(text_node(b["title"], x0 + 2.54, y0 + 2.54, 3, True))
            top = y0 + 12.7
        max_x, max_y = max(max_x, x1), max(max_y, y1)
        bu = b["units"]

        # ---- chain detection among gate units of this block
        gates = [u for u in bu if u.multi and not u.power]
        heads_ok = [u for u in bu if not u.power]
        by_in = {}
        for v in gates:
            for p in v.ins:
                n = net_of(v, p)
                if n:
                    by_in.setdefault(n, []).append((v, p))
        succ, pred = {}, {}
        for u in heads_ok:
            for p in u.outs:
                n = net_of(u, p)
                loads = [(v, q_) for v, q_ in by_in.get(n, []) if v is not u]
                inv = [(v, q_) for v, q_ in loads if len(v.ins) == 1]
                pick = inv if len(inv) == 1 else (loads if len(loads) == 1 else [])
                if not pick:
                    continue
                v, q_ = pick[0]
                if v.key() in pred:
                    continue
                # no cycles
                w, cyc = v, False
                while w.key() in succ:
                    w = succ[w.key()][0]
                    if w is u:
                        cyc = True
                        break
                if cyc:
                    continue
                succ[u.key()] = (v, p, q_)
                pred[v.key()] = u
                break
        chains = []
        for u in heads_ok:
            if u.key() in succ and u.key() not in pred:
                c = [(u, None, None)]
                w = u
                while w.key() in succ:
                    v, p, q_ = succ[w.key()]
                    c.append((v, p, q_))
                    w = v
                chains.append(c)
        chains.sort(key=len, reverse=True)
        in_chain = {c[i][0].key() for c in chains for i in range(len(c))}

        # ---- place chains as rows
        cy = top
        for c in chains:
            u0 = c[0][0]
            left_w = max([lab_w(net_of(u0, p)) for p in u0.pins if p["angle"] == 0] + [0]) + STUB
            tap_h = 0.0
            row = []
            X = snap(x0 + 2.54 + left_w - u0.bbox[0])
            Y = None
            for i, (v, p, q_) in enumerate(c):
                if i == 0:
                    v.X, v.Y = X, 0.0
                else:
                    prev = c[i - 1][0]
                    n = net_of(prev, p)
                    tap = True      # every link is labelled, so net names match the board
                    gap = 12.7
                    ox, oy = prev.X + p["x"], prev.Y - p["y"]
                    v.X = snap(ox + gap - q_["x"])
                    v.Y = oy + q_["y"]
                    if tap:
                        tap_h = max(tap_h, lab_w(n) + STUB)
                row.append(v)
            ys_top = min(v.Y - v.bbox[3] for v in row)
            shift = snap(cy + tap_h + 5.08 - ys_top)
            for v in row:
                v.Y += shift
            ys_bot = max(v.Y - v.bbox[1] for v in row)
            cy = ys_bot + 7.62
            if max(v.X + v.bbox[2] for v in row) > x1:
                print(f"WARNING: chain from {u0.ref} wider than block {b['name']}", file=sys.stderr)

        # ---- place the remaining units column-wise
        cx, ctop, col_w = x0 + 2.54, cy, 0.0
        cy2 = ctop
        for un in bu:
            if un.key() in in_chain:
                continue
            bx0, by0, bx1, by1 = un.bbox
            lw = max([lab_w(net_of(un, p)) for p in un.pins if p["angle"] == 0] + [0])
            rw = max([lab_w(net_of(un, p)) for p in un.pins if p["angle"] == 180] + [0])
            tw = max([lab_w(net_of(un, p)) for p in un.pins if p["angle"] == 270] + [0])
            bw = max([lab_w(net_of(un, p)) for p in un.pins if p["angle"] == 90] + [0])
            left = lw + STUB if lw else 1.27
            right = rw + STUB if rw else 1.27
            w = left + (bx1 - bx0) + right + 2.54
            h = (by1 - by0) + (tw + STUB if tw else 0) + (bw + STUB if bw else 0) + (
                3.81 if "CONTACT" in un.lib_id else 7.62)
            if cy2 + h > y1 - 1.27 and cy2 > ctop:
                cx, cy2, col_w = cx + col_w, ctop, 0.0
            if cx + w > x1:
                print(f"WARNING: block {b['name']} too small for {un.ref}/{un.unit}", file=sys.stderr)
            un.X = snap(cx + left - bx0)
            un.Y = snap(cy2 + (tw + STUB if tw else 0) + 3.81 + by1)
            cy2 += h
            col_w = max(col_w, w)

        # ---- symbols, chain wires, labels
        for un in bu:
            inst = make_instance(type("S", (), {"project": args.project or os.path.splitext(
                os.path.basename(args.out))[0], "uuid": root_uuid})(),
                un.lib_id, un.libsym, un.ref, un.unit, un.X, un.Y, un.value, un.footprint)
            if un.multi and un.unit > 1 or un.power or un.lib_id.endswith("CONTACT_L") or un.lib_id.endswith("CONTACT_R"):
                for pr in findall(inst, "property"):
                    if unq(pr[1]) == "Value":
                        pr.insert(4, ["hide", "yes"])
            if "CONTACT" in un.lib_id:
                find(inst, "in_bom")[1] = "no"
            items.append(inst)
        for c in chains:
            for i in range(1, len(c)):
                prev, (v, p, q_) = c[i - 1][0], c[i]
                a, bpt = prev.pin_xy(p), v.pin_xy(q_)
                n = net_of(prev, p)
                if n:
                    mid = (a[0] + 5.08, a[1])
                    items.append(make_wire(a, mid))
                    items.append(make_wire(mid, bpt))
                    up = (mid[0], mid[1] - STUB)
                    items.append(make_wire(mid, up))
                    items.append(["junction", ["at", num(mid[0]), num(mid[1])], ["diameter", "0"],
                                  ["color", "0", "0", "0", "0"], ["uuid", new_uuid()]])
                    items.append(make_label(n, up, (0, -1), "global_label"))
                else:
                    items.append(make_wire(a, bpt))
                wires_done.add((prev.ref, p["number"]))
                wires_done.add((v.ref, q_["number"]))
        for un in bu:
            for p in un.pins:
                n = net_of(un, p)
                if n and (un.ref, p["number"]) not in wires_done:
                    add_label(un, p, n)

    # notes
    nx, ny = 15.0, max_y + 10
    head = [args.title, f"Generated by tools/sch_readable.py on {datetime.date.today().isoformat()} "
            "from the traced board. Same netlist as the board; do not edit by hand."]
    if dups:
        head.append("Not placed, reference used twice on the board: " + ", ".join(sorted(dups, key=natural_key)))
    items.append(text_node("\n".join(head), nx, ny, 1.8))
    if notes:
        items.append(text_node("Prediction, applied on top of the traced board:\n" +
                               "\n".join("- " + n for n in notes), nx, ny + 15, 1.5))
        max_y = ny + 15 + 2.6 * len(notes)
    paper = next((n for n, w, h in PAPERS if max_x + 10 <= w and max_y + 45 <= h), "A0")
    root = ["kicad_sch", ["version", "20260306"], ["generator", q("eeschema")], ["generator_version", q("10.0")],
            ["uuid", q(root_uuid)], ["paper", q(paper)],
            ["title_block", ["title", q(args.title)], ["date", q(datetime.date.today().isoformat())],
             ["comment", "1", q("Generated from the traced board")]],
            ["lib_symbols"] + list(used.values())]
    root += items
    root += [["sheet_instances", ["path", q("/"), ["page", q("1")]]], ["embedded_fonts", "no"]]
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(dump(root) + "\n")
    nsym = sum(1 for it in items if it[0] == "symbol")
    nlab = sum(1 for it in items if it[0] == "global_label")
    nw = sum(1 for k in wires_done) // 2
    print(f"{args.out}: {nsym} symbols, {nlab} labels, {nw} chain wires, paper {paper}")


root_uuid = None
if __name__ == "__main__":
    _a = [a for a in sys.argv if a.startswith("--uuid")]
    root_uuid = str(uuid.uuid4())
    if "--uuid" in sys.argv:
        root_uuid = sys.argv[sys.argv.index("--uuid") + 1]
    main()
