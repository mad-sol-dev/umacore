#!/usr/bin/env python3
"""
sim_netlist.py - export the netlists of both boards for the simulation page.

Reads the .kicad_pcb files (the traced boards are the reference, not the schematics) and
writes every footprint with its value and the net of each pad as JSON, one block per board.
The simulation page (simulation/sim_probe.html) builds its circuit from these blocks only; it holds
no wiring of its own. It joins the two boards at the contacts A1-A73 itself (joinBoards in
the page), so that the driver board can still be simulated alone. The "/" that KiCad puts in
front of a local label is left out, so the page does not depend on how a net is labelled in
the schematic. Parts marked as not fitted in KiCad carry "dnp".

Two checks run on the way, using the copper geometry from tools/board_nets.py:
  - a copper group that carries pads with different net names (short or naming error)
  - a net name that spans several copper groups (joined by name only, e.g. a wire
    that is not drawn as copper)
Both are written into the JSON as "checks" so that the page can show them.

Usage:
    python3 simulation/tools/sim_netlist.py --inline simulation/sim_probe.html          both boards
    python3 simulation/tools/sim_netlist.py --check simulation/sim_probe.html           both boards
    python3 simulation/tools/sim_netlist.py kicad/core_board/core_board.kicad_pcb --inline simulation/sim_probe.html
    python3 simulation/tools/sim_netlist.py kicad/driver_board/driver_board.kicad_pcb -o /tmp/netlist.json

Without a board file both boards of the project are taken. --inline replaces the JSON blocks
<script id="netlist"> (driver board) and <script id="netlist-core"> (core board) in the page,
so that the page works as a single file. Run it after every change to a board.
--check writes nothing and fails if parts, values or nets in the page differ from the boards.

Written by Claude (Anthropic) for the maintainer.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from board_nets import load_board, build_groups, natural_key, parse_sexpr, findall   # noqa: E402

BLOCKS = {"driver_board.kicad_pcb": "netlist", "core_board.kicad_pcb": "netlist-core"}     # board file -> id of its block
BOARDS = [os.path.relpath(os.path.join(ROOT, "kicad", b, b + ".kicad_pcb")) for b in ("driver_board", "core_board")]


def block(board):
    name = os.path.basename(board)
    if name not in BLOCKS:
        sys.exit(f"{board}: no block in the page for a board of this name ({', '.join(BLOCKS)})")
    return re.compile(r'(<script id="%s" type="application/json">)(.*?)(</script>)' % BLOCKS[name], re.S)


def netlist(board):
    raw = open(board, "rb").read()
    root = parse_sexpr(raw)
    pads, items, footprints = load_board(board, root)
    names = {p.net for p in pads if p.net}
    double = sorted(n for n in names if n.startswith("/") and n[1:] in names)
    if double:
        sys.exit(f"local and global net of the same name: {', '.join(double)}")
    dsu, _grid = build_groups(items)
    index = {id(it): i for i, it in enumerate(items)}

    parts = {}
    for ref, value, _x, _y in footprints:
        parts.setdefault(ref, {"value": value, "pads": {}})
    group_nets = defaultdict(set)      # copper group -> net names on its pads
    net_groups = defaultdict(set)      # net name -> copper groups
    net_pads = defaultdict(list)
    for p in pads:
        part = parts.setdefault(p.ref, {"value": p.value, "pads": {}})
        part["fp"] = p.fpid
        net = (p.net or "").removeprefix("/")      # the "/" of a local label is not part of the name
        part["pads"][p.num] = net
        g = dsu.find(index[id(p)])
        if net:
            group_nets[g].add(net)
            net_groups[net].add(g)
            net_pads[net].append(f"{p.ref}.{p.num}")
    for fp in findall(root, "footprint"):
        if any("dnp" in attr[1:] for attr in findall(fp, "attr")):
            ref = next(p[2] for p in findall(fp, "property") if p[1] == "Reference")
            parts[ref]["dnp"] = True

    checks = []
    for g, names in group_nets.items():
        if len(names) > 1:
            checks.append({"kind": "short", "nets": sorted(names),
                           "text": "one copper group carries several net names: " + ", ".join(sorted(names))})
    for net, groups in net_groups.items():
        if len(groups) > 1 and not net.startswith("unconnected-"):
            checks.append({"kind": "name-join", "nets": [net],
                           "text": f"net {net} spans {len(groups)} copper groups, joined by its name only"})

    return {
        "source": {
            "file": os.path.relpath(board),
            "sha1": hashlib.sha1(raw).hexdigest()[:12],
            "tool": "simulation/tools/sim_netlist.py",
        },
        "parts": {r: parts[r] for r in sorted(parts, key=natural_key)},
        "nets": {n: sorted(v, key=natural_key) for n, v in sorted(net_pads.items(), key=lambda kv: natural_key(kv[0]))},
        "checks": checks,
    }


def main():
    ap = argparse.ArgumentParser(description="Netlists of the boards as JSON for the simulation page.")
    ap.add_argument("board", nargs="*", help=".kicad_pcb files (default: both boards of the project)")
    ap.add_argument("-o", "--out", help="write the JSON of one board to this file")
    ap.add_argument("--inline", help="HTML page whose netlist blocks are replaced")
    ap.add_argument("--check", help="HTML page to compare with the boards, nothing is written")
    args = ap.parse_args()
    if not (args.out or args.inline or args.check):
        ap.error("give -o, --inline or --check")
    boards = args.board or BOARDS
    if args.out and len(boards) != 1:
        ap.error("-o takes one board")

    stale = []
    if len(boards) > 1:
        with ProcessPoolExecutor(len(boards)) as pool:
            outs = list(pool.map(netlist, boards))
    else:
        outs = [netlist(boards[0])]
    for board, out in zip(boards, outs):
        text = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
        parts = out["parts"]
        if args.check:
            m = block(board).search(open(args.check, encoding="utf-8").read())
            old = json.loads(m.group(2)).get("parts", {}) if m and m.group(2).strip() else {}
            diff = [r for r in sorted(set(parts) | set(old), key=natural_key) if parts.get(r) != old.get(r)]
            if diff:
                stale.append(board)
                print(f"{args.check} is out of date, {os.path.basename(board)}, differing parts: {', '.join(diff)}", file=sys.stderr)
            else:
                print(f"{args.check} matches {os.path.basename(board)}")
        if args.out:
            os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(text + "\n")
        if args.inline:
            page = open(args.inline, encoding="utf-8").read()
            if not block(board).search(page):
                sys.exit(f"{args.inline}: no <script id=\"{BLOCKS[os.path.basename(board)]}\" type=\"application/json\"> block")
            page = block(board).sub(lambda m: m.group(1) + text.replace("</", "<\\/") + m.group(3), page, count=1)
            with open(args.inline, "w", encoding="utf-8") as f:
                f.write(page)
        print(f"{os.path.basename(board)}: {len(parts)} parts, {len(out['nets'])} nets, {len(out['checks'])} check findings, sha1 {out['source']['sha1']}")
        for c in out["checks"]:
            print("  " + c["text"])
    if stale:
        sys.exit(1)


if __name__ == "__main__":
    main()
