#!/usr/bin/env python3
"""
check_core_schematic.py - compare the core board schematic with the traced copper.

Usage:
    kicad-cli sch export netlist --format kicadsexpr -o /tmp/core.net kicad/core_board/core_board.kicad_sch
    python3 tools/check_core_schematic.py /tmp/core.net kicad/core_board/core_board.kicad_pcb

Three lists:
    COPPER ONLY      the copper joins pins that are apart in the schematic:
                     draw the connection in the schematic, or the track is wrong
    SCHEMATIC ONLY   the schematic joins pins that the copper does not:
                     a track is missing, or the schematic is wrong
    PART DIFFERS     another footprint in the schematic than on the board, e.g. a
                     diode array with common cathode instead of common anode; pin
                     numbers alone do not show that
Pins and pads that exist on one side only are listed too. Only copper counts,
stored net names of the board are not used. The two ends of a closed via jumper
(JP_VIA_CLOSED) count as joined on both sides.

Save board and schematic first: the files on disk are read, not the open editors.
Exit code 1 if the two sides differ.

Written with Claude (Anthropic).
"""
import argparse
import sys
from collections import defaultdict

from board_nets import DSU, build_groups, find, findall, load_board, natural_key, parse_sexpr


def footprint_name(fpid):
    """Name without the library; the same footprint is used from different libraries."""
    return fpid.split(":")[-1]


def load_netlist(path):
    """pin -> net name, the references of the closed via jumpers, reference -> footprint name."""
    with open(path, "rb") as f:
        root = parse_sexpr(f.read())
    closed = {find(c, "ref")[1] for c in findall(find(root, "components"), "comp")
              if find(c, "libsource") and find(find(c, "libsource"), "part")[1] == "JP_VIA_CLOSED"}
    parts = {find(c, "ref")[1]: footprint_name(find(c, "footprint")[1]) for c in findall(find(root, "components"), "comp")
             if find(c, "footprint")}
    pins = {}
    for n in findall(find(root, "nets"), "net"):
        for node in findall(n, "node"):
            pins[f"{find(node, 'ref')[1]}.{find(node, 'pin')[1]}"] = find(n, "name")[1]
    return pins, closed, parts


def merge(pins, closed):
    """pin -> group number, from a list of (pin, key); equal keys and closed jumpers join."""
    index, keys = {}, {}
    dsu = DSU(len(pins) * 2)
    for pin, key in pins:
        i = index.setdefault(pin, len(index))
        dsu.union(keys.setdefault(key, i), i)
    for ref in closed:
        if f"{ref}.1" in index and f"{ref}.2" in index:
            dsu.union(index[f"{ref}.1"], index[f"{ref}.2"])
    return {pin: dsu.find(i) for pin, i in index.items()}


def differences(have, other):
    """Groups of 'have' whose pins lie in more than one group of 'other'."""
    groups = defaultdict(lambda: defaultdict(list))
    for pin, g in have.items():
        groups[g][other[pin]].append(pin)
    return [sorted((sorted(p, key=natural_key) for p in parts.values()), key=len, reverse=True)
            for parts in groups.values() if len(parts) > 1]


def main():
    ap = argparse.ArgumentParser(description="Core board schematic against the traced copper.")
    ap.add_argument("netlist", help="netlist of the schematic, kicad-cli format kicadsexpr")
    ap.add_argument("board", help=".kicad_pcb file")
    args = ap.parse_args()
    sch_pins, closed, sch_parts = load_netlist(args.netlist)
    _, items, _ = load_board(args.board)
    dsu, _ = build_groups(items)
    pads = [(f"{it.ref}.{it.num}", dsu.find(i)) for i, it in enumerate(items) if it.kind == "pad" and it.num]
    copper, sch = merge(pads, closed), merge(list(sch_pins.items()), closed)

    one_side = sorted(set(copper) ^ set(sch), key=natural_key)
    for pin in one_side:
        print(f"ONE SIDE ONLY: {pin} is missing in the {'schematic' if pin in copper else 'board'}")
    both = set(copper) & set(sch)
    copper, sch = ({p: g for p, g in side.items() if p in both} for side in (copper, sch))
    count = len(one_side)
    board_parts = {it.ref: footprint_name(it.fpid) for it in items if it.kind == "pad" and it.fpid}
    same = sorted(set(board_parts) & set(sch_parts), key=natural_key)
    for ref in same:
        if board_parts[ref] != sch_parts[ref]:
            count += 1
            print(f"PART DIFFERS: {ref} is {board_parts[ref]} on the board, {sch_parts[ref]} in the schematic")
    for title, have, other in (("COPPER ONLY", copper, sch), ("SCHEMATIC ONLY", sch, copper)):
        for parts in differences(have, other):
            count += 1
            print(f"{title}: " + " | ".join(" ".join(p[:6]) + (f" +{len(p) - 6}" if len(p) > 6 else "") for p in parts))
    print(f"{len(both)} pins and {len(same)} parts compared, {count} differences")
    return 1 if count else 0


if __name__ == "__main__":
    sys.exit(main())
