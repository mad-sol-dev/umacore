#!/usr/bin/env python3
"""
mark_board.py - prediction copy of the board with marked check points.

Takes the traced board and writes a copy that
  - applies the net renames and pin assignments of the prediction overlay
    (the same file the predicted schematic uses), so KiCad shows the predicted
    connections as ratsnest lines, and
  - draws a numbered circle on User.Comments around every place listed in the
    checks file, plus a legend next to the board.

The traced board itself is not changed.

Usage
  python3 mark_board.py board.kicad_pcb checks.csv out.kicad_pcb [--overlay prediction.csv]

checks.csv: id;targets;text   targets = space separated REF.PIN or x,y (mm)

Written with Claude (Anthropic).
"""
import argparse
import os
import re
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sch_build import read_rows  # noqa: E402

LAYER = "Cmts.User"
TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|[()]')


def block_end(text, start):
    """Index just past the ')' closing the '(' at start."""
    depth = 0
    for m in TOKEN.finditer(text, start):
        t = m.group()
        if t == "(":
            depth += 1
        elif t == ")":
            depth -= 1
            if depth == 0:
                return m.end()
    raise ValueError("unbalanced")


def footprints(text):
    """(ref, start, end) of every footprint block."""
    out = []
    for m in re.finditer(r"^\t\(footprint ", text, re.M):
        s = m.start() + 1
        e = block_end(text, s)
        r = re.search(r'\(property "Reference" "([^"]*)"', text[s:e])
        out.append((r.group(1) if r else "?", s, e))
    return out


def pad_span(text, fs, fe, num):
    m = re.search(r'^\t\t\(pad "' + re.escape(num) + r'" ', text[fs:fe], re.M)
    if not m:
        return None
    s = fs + m.start() + 2
    return s, block_end(text, s)


def pad_net(text, span):
    m = re.search(r'\(net "((?:[^"\\]|\\.)*)"\)', text[span[0]:span[1]])
    return m.group(1) if m else ""


NET_RE = re.compile(r'\s*\(net "(?:[^"\\]|\\.)*"\)')


def set_pad_net(text, span, net):
    """Set, replace or remove the net of one pad."""
    s, e = span
    blk = NET_RE.sub("", text[s:e], count=1)
    if net:
        blk = blk[:-1].rstrip() + f'\n\t\t\t(net "{net}")\n\t\t)'
    return text[:s] + blk + text[e:]


def circle(x, y, r, width=0.3):
    return (f'\t(gr_circle\n\t\t(center {x:.4f} {y:.4f})\n\t\t(end {x + r:.4f} {y:.4f})\n'
            f'\t\t(stroke\n\t\t\t(width {width})\n\t\t\t(type solid)\n\t\t)\n\t\t(fill no)\n'
            f'\t\t(layer "{LAYER}")\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n')


def text_item(s, x, y, size=1.5):
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return (f'\t(gr_text "{s}"\n\t\t(at {x:.4f} {y:.4f} 0)\n\t\t(layer "{LAYER}")\n\t\t(uuid "{uuid.uuid4()}")\n'
            f'\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t\t(thickness {size * 0.13:.3f})\n'
            f'\t\t\t)\n\t\t\t(justify left top)\n\t\t)\n\t)\n')


def main():
    ap = argparse.ArgumentParser(description="Prediction copy of the board with marked check points.")
    ap.add_argument("board")
    ap.add_argument("checks")
    ap.add_argument("out")
    ap.add_argument("--overlay")
    args = ap.parse_args()

    text = open(args.board, encoding="utf-8").read()
    fps = footprints(text)

    def find_pad(ref, num):
        for r, s, e in fps:
            if r == ref:
                sp = pad_span(text, s, e, num)
                if sp:
                    return sp
        return None

    # pad positions via the board reader
    import importlib.util
    spec = importlib.util.spec_from_file_location("bn", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                                     "board_nets.py"))
    bn = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bn)
    pads, _, footprint_list = bn.load_board(args.board)
    pos = {}
    for p in pads:
        pos.setdefault(f"{p.ref}.{p.num}", (p.c, p.radius))

    log = []
    if args.overlay:
        ops = read_rows(args.overlay)
        # renames first (net name everywhere), then pin assignments
        for op in ops:
            if op[0] != "rename":
                continue
            old = op[1]
            fps = footprints(text)
            if old.startswith("@"):
                r, n = old[1:].rsplit(".", 1)
                sp = find_pad(r, n)
                old = pad_net(text, sp) if sp else ""
            if not old:
                log.append(f"rename {op[1]}: no net")
                continue
            text = text.replace(f'(net "{old}")', f'(net "{op[2]}")')
            log.append(f"rename {old} -> {op[2]}")
        for op in ops:
            if op[0] != "pin":
                continue
            r, n = op[1].rsplit(".", 1)
            target = op[2] if len(op) > 2 else ""
            if target.startswith("@"):
                r2, n2 = target[1:].rsplit(".", 1)
                sp2 = find_pad(r2, n2)
                target = pad_net(text, sp2) if sp2 else ""
            fps = footprints(text)
            sp = find_pad(r, n)
            if not sp:
                log.append(f"pin {op[1]}: not found")
                continue
            text = set_pad_net(text, sp, target)
            fps = footprints(text)
            log.append(f"pin {op[1]} -> {target or '(none)'}")

    # markers and legend
    items, legend = [], []
    for row in read_rows(args.checks):
        if row[0] == "id":
            continue
        cid, targets, msg = row[0], row[1].split(), row[2]
        first = None
        for t in targets:
            if "," in t:
                x, y = (float(v) for v in t.split(","))
                r = 1.5
            elif t in pos:
                (x, y), rad = pos[t]
                r = max(1.5, rad + 0.6)
            else:
                log.append(f"check {cid}: {t} not found")
                continue
            items.append(circle(x, y, r))
            if first is None:
                first = (x, y, r)
                items.append(text_item(cid, x + r * 0.8, y - r - 1.6, 1.4))
        legend.append(f"{cid}  {msg}")
    xs = [p.c[0] for p in pads]
    lx = max(xs) + 12
    items.append(text_item("Check points (Claude, from the circuit analysis)\n" + "\n".join(legend), lx, 5, 1.4))

    i = text.rstrip().rfind("(embedded_fonts")
    if i < 0:
        i = text.rstrip().rfind(")")
    text = text[:i] + "".join(items).lstrip("\t") + "\t" + text[i:]
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(text)
    for l_ in log:
        print(l_)
    print(f"written: {args.out} ({len(legend)} checks)")


if __name__ == "__main__":
    main()
