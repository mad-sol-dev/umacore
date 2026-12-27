#!/usr/bin/env python3
"""
sim_netlist.py - export the netlist of the driver board for the simulation page.

Reads kicad/driver_board/driver_board.kicad_pcb (the traced board is the reference, not the
schematic) and writes every footprint with its value and the net of each pad as
JSON. The simulation page (docs/sim_probe.html) builds its circuit from this
file only; it holds no wiring of its own. The "/" that KiCad puts in front of a local
label is left out, so the page does not depend on how a net is labelled in the schematic.

Two checks run on the way, using the copper geometry from board_nets.py:
  - a copper group that carries pads with different net names (short or naming error)
  - a net name that spans several copper groups (joined by name only, e.g. a wire
    that is not drawn as copper)
Both are written into the JSON as "checks" so that the page can show them.

Usage:
    python3 tools/sim_netlist.py kicad/driver_board/driver_board.kicad_pcb --inline docs/sim_probe.html
    python3 tools/sim_netlist.py kicad/driver_board/driver_board.kicad_pcb --check docs/sim_probe.html
    python3 tools/sim_netlist.py kicad/driver_board/driver_board.kicad_pcb -o /tmp/netlist.json

--inline replaces the JSON block <script id="netlist" type="application/json"> in the
page, so that the page works as a single file. Run it after every change to the board.
--check writes nothing and fails if parts, values or nets in the page differ from the board.

Written by Claude (Anthropic) for the maintainer.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board_nets import load_board, build_groups, natural_key   # noqa: E402

BLOCK = re.compile(r'(<script id="netlist" type="application/json">)(.*?)(</script>)', re.S)


def main():
    ap = argparse.ArgumentParser(description="Netlist of the board as JSON for the simulation page.")
    ap.add_argument("board", help=".kicad_pcb file")
    ap.add_argument("-o", "--out", help="write JSON to this file")
    ap.add_argument("--inline", help="HTML page whose netlist block is replaced")
    ap.add_argument("--check", help="HTML page to compare with the board, nothing is written")
    args = ap.parse_args()
    if not (args.out or args.inline or args.check):
        ap.error("give -o, --inline or --check")

    raw = open(args.board, "rb").read()
    pads, items, footprints = load_board(args.board)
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

    checks = []
    for g, names in group_nets.items():
        if len(names) > 1:
            checks.append({"kind": "short", "nets": sorted(names),
                           "text": "one copper group carries several net names: " + ", ".join(sorted(names))})
    for net, groups in net_groups.items():
        if len(groups) > 1 and not net.startswith("unconnected-"):
            checks.append({"kind": "name-join", "nets": [net],
                           "text": f"net {net} spans {len(groups)} copper groups, joined by its name only"})

    out = {
        "source": {
            "file": os.path.relpath(args.board),
            "sha1": hashlib.sha1(raw).hexdigest()[:12],
            "tool": "tools/sim_netlist.py",
        },
        "parts": {r: parts[r] for r in sorted(parts, key=natural_key)},
        "nets": {n: sorted(v, key=natural_key) for n, v in sorted(net_pads.items(), key=lambda kv: natural_key(kv[0]))},
        "checks": checks,
    }
    text = json.dumps(out, ensure_ascii=False, separators=(",", ":"))

    if args.check:
        m = BLOCK.search(open(args.check, encoding="utf-8").read())
        old = json.loads(m.group(2)) if m else {}
        diff = [r for r in sorted(set(parts) | set(old.get("parts", {})), key=natural_key)
                if parts.get(r) != old.get("parts", {}).get(r)]
        if diff:
            sys.exit(f"{args.check} is out of date, differing parts: {', '.join(diff)}")
        print(f"{args.check} matches the board")

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    if args.inline:
        page = open(args.inline, encoding="utf-8").read()
        if not BLOCK.search(page):
            sys.exit(f"{args.inline}: no <script id=\"netlist\" type=\"application/json\"> block")
        page = BLOCK.sub(lambda m: m.group(1) + text.replace("</", "<\\/") + m.group(3), page, count=1)
        with open(args.inline, "w", encoding="utf-8") as f:
            f.write(page)

    print(f"{len(parts)} parts, {len(net_pads)} nets, {len(checks)} check findings, board sha1 {out['source']['sha1']}")
    for c in checks:
        print("  " + c["text"])


if __name__ == "__main__":
    main()
