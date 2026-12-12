#!/usr/bin/env python3
"""
sch_build.py - generate a schematic from the traced board.

The schematic is rebuilt from scratch on every run, so it always shows the
current state of the board. Do not edit it by hand; change the inputs instead.

Inputs
  pads CSV     <board>_pads.csv from board_nets.py (pad -> net)
  parts CSV    ref;symbol;value  - symbol and value per IC (other parts by prefix)
  layout CSV   block;title;x0;y0;x1;y1;refs  - areas on the sheet; a title draws a framed
               block, refs are placed top to bottom, then in further columns
  overlay CSV  optional, makes a prediction from the traced state (see below)

Overlay operations (';'-separated, '#' lines ignored, last column = note):
  rename;<net>;<new name>;note        rename a net (two nets renamed alike merge);
                                      '@REF.PIN' instead of <net> = the net on that pin
  pin;<REF.PIN>;<net>;note            put a pin on a net ('@REF.PIN' = that pin's net,
                                      empty = disconnect)
  symbol;<REF>;<symbol>;<value>;note  use another symbol/value for a part
  note;<text>                         only printed on the sheet (assumption not applied)
Every overlay line is printed as a note on the sheet.

Usage
  python3 sch_build.py pads.csv parts.csv layout.csv umacore.kicad_sym out.kicad_sch
      [--overlay prediction.csv] [--uuid <root sheet uuid>] [--title "..."]

Written with Claude (Anthropic).
"""
import argparse
import csv
import datetime
import math
import os
import re
import sys
import uuid
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sch_sync import (Q, q, unq, num, dump, find, findall, load_lib, flatten, pins_of, lib_bbox,  # noqa: E402
                      make_wire, make_label, new_uuid, natural_key, PAPERS)

GRID = 2.54
STUB = 2.54
CHAR_W = 1.15   # label width estimate per character, mm


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        lines = [ln for ln in f if ln.strip() and not ln.lstrip().startswith("#")]
    return [r for r in csv.reader(lines, delimiter=";")]


def read_pads(path):
    pads, meta, seen = defaultdict(dict), {}, defaultdict(int)
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    for r in rows:
        seen[(r["ref"], r["pad"])] += 1
    dups = {ref for (ref, pad), n in seen.items() if n > 1}
    for r in rows:
        if r["ref"] in dups:
            continue
        pads[r["ref"]][r["pad"]] = r["label"]
        meta.setdefault(r["ref"], (r["value"], r["footprint"]))
    return pads, meta, dups


def default_symbol(ref):
    if re.fullmatch(r"A\d+", ref):
        return "CONTACT_L" if int(ref[1:]) <= 35 else "CONTACT_R"
    if ref.startswith("CR"):
        return "D"
    if ref.startswith("TR"):
        return "Q4"
    if ref.startswith("R"):
        return "R"
    if ref.startswith("C"):
        return "C"
    return None


def apply_overlay(ops, pads, parts):
    notes = []
    renames = {}
    for op in ops:
        if op[0] == "rename":
            src = op[1]
            if src.startswith("@"):
                r2, p2 = src[1:].rsplit(".", 1)
                src = pads.get(r2, {}).get(p2, "")
                if not src:
                    print(f"overlay: {op[1]} has no net", file=sys.stderr)
                    continue
                op[1] = f"{op[1][1:]} ({src})"
            renames[src] = op[2]
    for ref in pads:
        for pad, net in pads[ref].items():
            if net in renames:
                pads[ref][pad] = renames[net]
    for op in ops:
        kind = op[0]
        if kind == "rename":
            notes.append(f"{op[1]} -> {op[2]}" + (f": {op[3]}" if len(op) > 3 and op[3] else ""))
        elif kind == "pin":
            ref, pad = op[1].rsplit(".", 1)
            target = op[2] if len(op) > 2 else ""
            if target.startswith("@"):
                r2, p2 = target[1:].rsplit(".", 1)
                target = pads.get(r2, {}).get(p2, "")
            if ref not in pads:
                print(f"overlay: {op[1]} not found", file=sys.stderr)
                continue
            pads[ref][pad] = target
            notes.append(f"{op[1]} on {target or '(nothing)'}" + (f": {op[3]}" if len(op) > 3 and op[3] else ""))
        elif kind == "note":
            notes.append("not applied: " + op[1])
        elif kind == "symbol":
            parts[op[1]] = (op[2], op[3] if len(op) > 3 and op[3] else parts.get(op[1], ("", ""))[1])
            notes.append(f"{op[1]} as {op[2]}" + (f": {op[4]}" if len(op) > 4 and op[4] else ""))
    return notes


def text_node(text, x, y, size=1.27, bold=False):
    font = ["font", ["size", num(size), num(size)]]
    if bold:
        font.append(["bold", "yes"])
    return ["text", q(text), ["exclude_from_sim", "no"], ["at", num(x), num(y), "0"],
            ["effects", font, ["justify", "left", "top"]], ["uuid", new_uuid()]]


def rect_node(x0, y0, x1, y1):
    return ["rectangle", ["start", num(x0), num(y0)], ["end", num(x1), num(y1)],
            ["stroke", ["width", "0.254"], ["type", "dash"]], ["fill", ["type", "none"]], ["uuid", new_uuid()]]


def snap(v, g=GRID):
    return round(v / g) * g


def main():
    ap = argparse.ArgumentParser(description="Generate a schematic from the traced board.")
    ap.add_argument("pads_csv")
    ap.add_argument("parts_csv")
    ap.add_argument("layout_csv")
    ap.add_argument("library")
    ap.add_argument("out")
    ap.add_argument("--overlay")
    ap.add_argument("--uuid", help="root sheet uuid (keep the project's)")
    ap.add_argument("--project", help="project name for symbol instances (default: output file name)")
    ap.add_argument("--title", default="")
    args = ap.parse_args()

    pads, meta, dups = read_pads(args.pads_csv)
    parts = {}
    for r in read_rows(args.parts_csv):
        if r[0] == "ref":
            continue
        parts[r[0]] = (r[1], r[2] if len(r) > 2 else "")
    notes = apply_overlay(read_rows(args.overlay), pads, parts) if args.overlay else []

    lib_nick = os.path.splitext(os.path.basename(args.library))[0]
    lib = load_lib(args.library)
    root_uuid = args.uuid or str(uuid.uuid4())
    project = args.project or os.path.splitext(os.path.basename(args.out))[0]

    class S:  # minimal stand-in for sch_sync.Schematic used by make_instance
        pass
    sch = S()
    sch.project, sch.uuid = project, root_uuid
    from sch_sync import make_instance

    # ---------------- what to place
    def symbol_for(ref):
        if ref in parts and parts[ref][0]:
            return parts[ref][0], parts[ref][1] or meta.get(ref, ("", ""))[0]
        s = default_symbol(ref)
        return (s, meta.get(ref, ("", ""))[0]) if s else (None, None)

    placeable = {ref for ref in pads if symbol_for(ref)[0]}
    blocks = []
    assigned = set()
    for r in read_rows(args.layout_csv):
        if r[0] == "block":
            continue
        refs = [x for x in r[6].split() if x in placeable and x not in assigned]
        assigned.update(refs)
        blocks.append({"name": r[0], "title": r[1], "box": tuple(float(v) for v in r[2:6]), "refs": refs})
    rest = sorted(placeable - assigned, key=natural_key)
    if rest and blocks:
        blocks[-1]["refs"] += rest

    items, used_syms, max_x, max_y = [], {}, 0.0, 0.0
    overflow = []
    for b in blocks:
        x0, y0, x1, y1 = b["box"]
        top = y0 + 2.54
        if b["title"]:
            items.append(rect_node(x0, y0, x1, y1))
            items.append(text_node(b["title"], x0 + 2.54, y0 + 2.54, 3, True))
            top = y0 + 12.7
        max_x, max_y = max(max_x, x1), max(max_y, y1)
        cx, cy, col_w = x0 + 2.54, top, 0.0
        for ref in b["refs"]:
            sym_name, value = symbol_for(ref)
            if sym_name not in lib:
                print(f"{ref}: symbol {sym_name} not in library", file=sys.stderr)
                continue
            lib_id = f"{lib_nick}:{sym_name}"
            if lib_id not in used_syms:
                s = flatten(sym_name, lib)
                s[1] = q(lib_id)
                used_syms[lib_id] = s
            lsym = used_syms[lib_id]
            bx0, by0, bx1, by1 = lib_bbox(lsym, 1)
            pl = pins_of(lsym, 1)
            netmap = pads.get(ref, {})
            lw = max([len(netmap.get(p["number"], "")) for p in pl if p["angle"] == 0] + [0])
            rw = max([len(netmap.get(p["number"], "")) for p in pl if p["angle"] == 180] + [0])
            left = (STUB + CHAR_W * lw + 1.27) if lw else 0.0
            right = (STUB + CHAR_W * rw + 1.27) if rw else 0.0
            w = left + (bx1 - bx0) + right + 5.08
            h = (by1 - by0) + (7.62 if sym_name.startswith("CONTACT") is False else 2.54)
            if cy + h > y1 - 1.27 and cy > top:
                cx, cy, col_w = cx + col_w, top, 0.0
            if cx + w > x1:
                overflow.append(f"{b['name']}: {ref}")
            X = snap(cx + left - bx0)
            Y = snap(cy + by1 + (3.81 if not sym_name.startswith("CONTACT") else 0))
            inst = make_instance(sch, lib_id, lsym, ref, 1, X, Y, value, meta.get(ref, ("", ""))[1])
            if sym_name.startswith("CONTACT"):
                find(inst, "in_bom")[1] = "no"
                for p in findall(inst, "property"):
                    if unq(p[1]) == "Value":
                        p.insert(4, ["hide", "yes"])
                    if unq(p[1]) == "Reference":
                        at = find(p, "at")
                        at[1] = num(X + (-4.445 if sym_name == "CONTACT_L" else 4.445))
                        at[2] = num(Y)
            items.append(inst)
            # labels
            for p in pl:
                net = netmap.get(p["number"])
                if not net:
                    continue
                px, py = X + p["x"], Y - p["y"]
                d = -1 if p["angle"] == 0 else 1 if p["angle"] == 180 else 0
                dy = 0 if d else (1 if p["angle"] == 90 else -1)
                end = (px + STUB * d, py + STUB * dy)
                items.append(make_wire((px, py), end))
                items.append(make_label(net, end, (d, dy), "global_label"))
            cy += h
            col_w = max(col_w, w)

    # notes
    nx, ny = 15.0, max_y + 10
    head = [args.title or "UMACORE driver board",
            f"Generated by tools/sch_build.py on {datetime.date.today().isoformat()} from the traced board. "
            "Do not edit by hand: the sheet is rebuilt from the board on every run."]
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
            ["title_block", ["title", q(args.title or "UMACORE driver board")],
             ["date", q(datetime.date.today().isoformat())], ["comment", "1", q("Generated from the traced board")]],
            ["lib_symbols"] + list(used_syms.values())]
    root += items
    root += [["sheet_instances", ["path", q("/"), ["page", q("1")]]], ["embedded_fonts", "no"]]
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(dump(root) + "\n")

    placed = sum(1 for it in items if it[0] == "symbol")
    labels = sum(1 for it in items if it[0] in ("label", "global_label"))
    print(f"{args.out}: {placed} parts, {labels} labels, paper {paper}")
    if dups:
        print("not placed (duplicate reference on board): " + ", ".join(sorted(dups, key=natural_key)))
    if overflow:
        print("WARNING, block too small for: " + ", ".join(overflow))


if __name__ == "__main__":
    main()
