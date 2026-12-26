#!/usr/bin/env python3
"""
check_core_board.py - compare the traced copper of the core board with the
regular structure of its ten data bits, and list what is still missing.

Usage:
    python3 tools/check_core_board.py kicad/core_board/core_board.kicad_pcb

The structure below is a reading by Claude (assumed): most of it shows in the
copper drawn so far, the rest is filled in by analogy with the other bits. Per
link the script prints
    ok      the copper joins the two ends
    open    not joined yet: a track is missing, or the reading is wrong
and as CONFLICT every piece of copper that joins two signals which have to
stay apart, such as the inhibit lines of two bits. Only copper counts, stored
net names are not used. An "open" is a place to look at, not a finding.

Save the board first: the file on disk is read, not the open editor.

Written with Claude (Anthropic).
"""
import argparse
import sys
from collections import defaultdict

from board_nets import build_groups, load_board

# bit: flip-flop (IC, half), inhibit driver, jumper on Q (drilled out), jumper on
# Q_N (plated), resistor across the winding, feed resistor, capacitor, driven end
BITS = {
    0: ("IC13", 2, "IC21", "J2", "J1", "R20", "R22", "C7", "-"),
    1: ("IC13", 1, "IC22", "J4", "J3", "R21", "R23", "C12", "-"),
    2: ("IC14", 2, "IC23", "J5", "J6", "R27", "R26", "C14", "+"),
    3: ("IC14", 1, "IC24", "J7", "J8", "R24", "R25", "C8", "+"),
    4: ("IC15", 2, "IC25", "J11", "J12", "R28", "R30", "C9", "+"),
    5: ("IC15", 1, "IC26", "J9", "J10", "R29", "R31", "C13", "+"),
    6: ("IC16", 1, "IC27", "J15", "J16", "R32", "R33", "C10", "+"),
    7: ("IC16", 2, "IC28", "J13", "J14", "R35", "R34", "C16", "+"),
    8: ("IC17", 2, "IC29", "J17", "J18", "R36", "R38", "C11", "+"),
    9: ("IC17", 1, "IC30", "J19", "J20", "R37", "R39", "C15", "+"),
}
# 7474 pins per half: D, PRE_N, Q, Q_N
FF = {1: ("2", "4", "5", "6"), 2: ("12", "10", "9", "8")}
# card edge input, 74H01 input and output, card edge output
EDGE = {
    0: ("77", "IC18.5", "IC18.6", "79"), 1: ("81", "IC18.2", "IC18.3", "78"),
    2: ("65", "IC19.5", "IC19.6", "56"), 3: ("63", "IC19.9", "IC19.8", "55"),
    4: ("43", "IC19.12", "IC19.11", "54"), 5: ("45", "IC19.2", "IC19.3", "53"),
    6: ("25", "IC20.9", "IC20.8", "15"), 7: ("27", "IC20.5", "IC20.6", "17"),
    8: ("8", "IC20.2", "IC20.3", "10"), 9: ("7", "IC20.12", "IC20.11", "9"),
}
SENSE = ("IC6", "IC8", "IC9", "IC11", "IC12")        # SN7524, two bits each
# inverter between sense amplifier and PRE_N: input, output
INV = {0: ("IC7.13", "IC7.12"), 1: ("IC7.11", "IC7.10"), 2: ("IC7.3", "IC7.4"), 3: ("IC7.5", "IC7.6"),
       4: ("IC10.13", "IC10.12"), 5: ("IC10.11", "IC10.10"), 6: ("IC10.3", "IC10.4"), 7: ("IC10.5", "IC10.6"),
       8: ("IC10.1", "IC10.2"), 9: ("IC10.9", "IC10.8")}

FFS = ("IC13", "IC14", "IC15", "IC16", "IC17")
DRIVERS = [f"IC{n}" for n in range(21, 31)]
FEED = "A31.1"
LINKS = ("CL-I1",)                                    # wire link in the inhibit line of bit 8
COMMON = {
    "clear, all CLR_N": ["IC1.3"] + [f"{i}.{p}" for i in FFS for p in ("1", "13")],
    "clock, all CLK": ["IC1.8"] + [f"{i}.{p}" for i in FFS for p in ("3", "11")],
    "output enable": ["IC18.1", "IC18.4"] + [f"{i}.{p}" for i in ("IC19", "IC20") for p in ("1", "4", "10", "13")],
    "read or write, A70": ["A70.1", "IC2.12", "IC3.1", "IC5.3", "IC5.4"],
    "inhibit gate from A12": ["A12.1"] + [f"{i}.{p}" for i in DRIVERS for p in ("1", "7")],
    "negative supply from A32": ["L2.1"] + [f"{i}.8" for i in SENSE],
    "sense supply behind L1": ["L1.2"] + [f"{i}.16" for i in SENSE],
    "GND": ["A2.1"] + [f"{i}.7" for i in ("IC1", "IC2", "IC3", "IC4", "IC5", "IC7", "IC10", "IC18", "IC19", "IC20") + FFS]
           + [f"{i}.4" for i in DRIVERS] + [f"{i}.{p}" for i in SENSE for p in ("4", "9", "13")],   # pin 4: assumed from IC12
    "+5V": ["A29.1"] + [f"{i}.14" for i in ("IC1", "IC2", "IC3", "IC4", "IC10", "IC18", "IC19", "IC20") + FFS]
           + [f"{i}.8" for i in DRIVERS],
}
LINE2 = {f"A{60 - k}.1": (f"WVB{k}.1", f"WVB{17 - k}.1") for k in range(1, 9)}   # chandelier


def main():
    ap = argparse.ArgumentParser(description="Core board copper against the structure of the ten bits.")
    ap.add_argument("board", help=".kicad_pcb file")
    args = ap.parse_args()
    _, items, _ = load_board(args.board)
    dsu, _ = build_groups(items)
    group = defaultdict(set)                         # pin -> copper groups (jumpers: one per side)
    for i, it in enumerate(items):
        if it.kind == "pad":
            group[f"{it.ref}.{it.num}"].add(dsu.find(i))
    for link in LINKS:                               # a fitted wire link joins its two sides
        both = group[f"{link}.1"] | group[f"{link}.2"]
        for pads in group.values():
            if pads & both:
                pads |= both

    def joined(a, b):
        for p in (a, b):
            if p not in group:
                sys.exit(f"no pad {p} on this board")
        return bool(group[a] & group[b])

    total = done = 0
    opened, signals = [], {}
    print("bit  " + "  ".join(f"{h:>5}" for h in
          ("in", "sense", "inv", "set", "drive", "coil", "R par", "R sup", "C", "Q_N", "gate", "out")))
    for bit, (ff, half, drv, j_q, j_qn, r_par, r_sup, cap, end) in BITS.items():
        d, pre, q, qn = (f"{ff}.{p}" for p in FF[half])
        amp, ch = SENSE[bit // 2], bit % 2
        w, sa, sb = (f"{amp}.{p}" for p in (("14", "3", "2"), ("12", "7", "6"))[ch])
        hot, cold = ("WIP", "WIN") if end == "+" else ("WIN", "WIP")
        hot, cold = f"{hot}{bit}.1", f"{cold}{bit}.1"
        e_in, g_in, g_out, e_out = EDGE[bit]
        either = lambda part, a, b: (joined(f"{part}.1", a) and joined(f"{part}.2", b)
                                     or joined(f"{part}.2", a) and joined(f"{part}.1", b))
        inv = INV[bit]
        links = [
            ("in", f"{d} - P1.{e_in}", joined(d, f"P1.{e_in}")),
            ("sense", f"WSA{bit}/WSB{bit} - {sa}/{sb}", joined(f"WSA{bit}.1", sa) and joined(f"WSB{bit}.1", sb)),
            ("inv", f"{w} - {inv[0]}", joined(w, inv[0])),
            ("set", f"{inv[1]} - {pre}", joined(pre, inv[1])),
            ("drive", f"{q} - {drv}.2/6", joined(q, f"{drv}.2") and joined(q, f"{drv}.6")),
            ("coil", f"{drv}.3/5 - {hot}", joined(f"{drv}.3", hot) and joined(f"{drv}.5", hot)),
            ("R par", f"{r_par} across {hot} and {cold}", either(r_par, hot, cold)),
            ("R sup", f"{r_sup} from {cold} to {FEED}", either(r_sup, cold, FEED)),
            ("C", f"{cap} from {cold} to {FEED}", either(cap, cold, FEED)),
            ("Q_N", f"{qn} - {j_qn} - {j_q} (F.Cu)", joined(qn, f"{j_qn}.2") and joined(f"{j_qn}.1", f"{j_q}.1")),
            ("gate", f"{j_q} (F.Cu) - {g_in}", joined(f"{j_q}.1", g_in)),
            ("out", f"{g_out} - P1.{e_out}", joined(g_out, f"P1.{e_out}")),
        ]
        print(f"{bit:>3}  " + "  ".join(f"{'ok' if ok else 'open':>5}" for _, _, ok in links))
        total += len(links)
        done += sum(ok for *_, ok in links)
        opened += [f"bit {bit} {name}: {text}" for name, text, ok in links if not ok]
        signals.update({f"bit {bit} {n}": p for n, p in (
            ("data in", d), ("set", pre), ("Q", q), ("Q_N", qn), ("driven coil end", f"{drv}.3"),
            ("supply coil end", cold), ("sense A", sa), ("sense B", sb), ("sense out", w), ("data out", g_out))})

    print("\ncommon lines:")
    for name, pins in COMMON.items():
        miss = [p for p in pins[1:] if not joined(pins[0], p)]
        total += len(pins) - 1
        done += len(pins) - 1 - len(miss)
        print(f"  {name}: {'ok' if not miss else 'not joined to ' + pins[0] + ': ' + ' '.join(miss)}")
        signals[name] = pins[0]
    for c, pads in LINE2.items():
        apart = not joined(*pads)
        ok = joined(c, pads[0])
        total += 2
        done += ok + (not apart)
        if apart or not ok:
            print(f"  {c[:-2]}: {pads[0]} - {pads[1]} {'open' if apart else 'ok'}, contact {'ok' if ok else 'open'}")

    print(f"\nopen links ({len(opened)}):")
    for o in opened:
        print("  " + o)

    by_group = defaultdict(list)
    for name, pin in signals.items():
        for g in group[pin]:
            by_group[g].append(f"{name} ({pin})")
    bad = [v for v in by_group.values() if len(v) > 1]
    print(f"\n{done} of {total} links drawn, {len(bad)} conflicts")
    for v in bad:
        print("  CONFLICT, one piece of copper: " + ", ".join(v))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
