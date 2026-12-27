#!/usr/bin/env python3
"""timing_sketch_ic36.py - unit-delay sketch of delay line 3 (IC36 -> IC25/IC26), IC33 gate 3 (7411)
and the IC28 pin 11 strobe (write strobe), with the factory wire (tap at stage 4) and in the original
layout (tap at stage 10).
Usage: python3 timing_sketch_ic36.py ../docs/driver_board_timing_ic36.svg
1 unit = one gate delay (about 10 ns). IC33 pin 12 (IC34 Q, A4, +5V divider) is taken as high.
Written by Claude; not a measurement."""
import sys
T = 29
T0, T1 = -4, T + 16
ts = range(T0 - 40, T1 + 1)
def at(s, t): return s[max(min(t, T1), T0 - 40)]
def inv(s, d=1): return {t: 1 - at(s, t - d) for t in ts}
def dly(s, d=1): return {t: at(s, t - d) for t in ts}
def chain(n, s):
    for _ in range(n): s = inv(s)
    return s
def and_(a, b): return {t: a[t] & b[t] for t in ts}
Q = {t: 1 if 0 <= t < T else 0 for t in ts}
def gate3(tap): return dly(and_(Q, chain(tap, Q)))          # IC33 pins 9/10 = tap, pin 11 = IC36 Q
def strobe(g3): return inv(g3)                               # IC28D = NAND(IC33.8, IC33.12), IC33.12 high
taps = [("IC36.6  Q  (0)", Q), ("IC25.10  (4)", chain(4, Q)), ("IC27.1  (7)", chain(7, Q)),
        ("IC26.10  (10)", chain(10, Q)), ("IC27.12  (11)", chain(11, Q)), ("IC29.1  (12)", chain(12, Q))]
g_wire, g_fact = gate3(4), gate3(10)
gates = [("IC33.8  wire (4)", g_wire, "#1f5fa8"), ("IC28.11  wire (4)", strobe(g_wire), "#b5470b"),
         ("IC33.8  factory (10)", g_fact, "#1f5fa8"), ("IC28.11  factory (10)", strobe(g_fact), "#b5470b")]
U = 15; LX = 200; RH = 26; AMP = 13
W = LX + (T1 - T0) * U + 20
H = 40 + 34 + len(taps) * RH + 22 + 34 + len(gates) * RH + 22 + 56
o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
     'font-family="DejaVu Sans Mono, monospace" font-size="12">', f'<rect width="{W}" height="{H}" fill="#fff"/>',
     '<text x="10" y="22" font-size="15" font-weight="bold">Delay line 3 (IC36 → IC25/IC26), IC33 gate 3 and write strobe (IC28 pin 11)</text>']
def x(t): return LX + (t - T0) * U
def panel(y, title, rows):
    o.append(f'<text x="10" y="{y + 18}" font-weight="bold" font-size="13">{title}</text>')
    y += 34
    for t in range(T0, T1 + 1):
        if t % 5 == 0 or t == T:
            red = t in (0, T)
            o.append(f'<line x1="{x(t)}" y1="{y - 4}" x2="{x(t)}" y2="{y + len(rows) * RH}" stroke="{"#c33" if red else "#ddd"}"'
                     + ('' if red else ' stroke-dasharray="2,3"') + '/>')
    for i, row in enumerate(rows):
        nm, s = row[0], row[1]
        color = row[2] if len(row) > 2 else ("#222" if i == 0 else "#1f5fa8")
        yb = y + i * RH + RH - 6
        o.append(f'<text x="10" y="{yb - 3}">{nm}</text>')
        pts, prev = [], None
        for t in range(T0, T1 + 1):
            v = s[t]
            if prev is not None and v != prev: pts.append((x(t), yb - AMP * prev))
            pts.append((x(t), yb - AMP * v)); prev = v
        o.append('<polyline points="' + " ".join(f"{a},{b}" for a, b in pts) +
                 f'" fill="none" stroke="{color}" stroke-width="2"/>')
    y += len(rows) * RH
    for t in range(T0, T1 + 1):
        if (t % 5 == 0 and abs(t - T) > 1) or t == T:
            o.append(f'<text x="{x(t) - 4}" y="{y + 12}" fill="#777" font-size="10">{"T" if t == T else t}</text>')
    return y + 22
y = panel(40, "Taps of the delay line (traced; number of inverter stages after IC36 Q in brackets)", taps)
y = panel(y, "IC33 pin 8 = IC36 Q AND tap; IC28 pin 11 = write strobe, low = on (tap stage in brackets)", gates)
o.append(f'<text x="10" y="{y + 4}" fill="#555">1 unit = one gate delay (about 10 ns); IC36 pulse T = {T} units (estimate, C24 assumed 100 pF like C25).</text>')
o.append(f'<text x="10" y="{y + 20}" fill="#555">IC33 pin 12 taken as high. Unit-delay sketch by Claude from the traced board, not a measurement.</text>')
o.append('</svg>')
open(sys.argv[1], "w").write("\n".join(o))
for nm, s, _ in gates[1::2]:
    runs, st = [], None
    for t in range(T0, T1 + 2):
        v = (t <= T1 and s[t] == 0)
        if v and st is None: st = t
        if not v and st is not None: runs.append((st, t)); st = None
    print(f"{nm:24s} strobe on: {runs}")
