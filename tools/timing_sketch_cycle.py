#!/usr/bin/env python3
"""timing_sketch_cycle.py - unit-delay sketch of one cycle with A9 = A10 = high (assumed):
IC31 pulse, delay line 1, IC18, then IC36 started from the end of delay line 1.
Usage: python3 timing_sketch_cycle.py ../docs/driver_board_timing_cycle.svg
1 unit = one gate delay (about 10 ns for a 7404). Monoflop trigger delays and IC34 are left out,
IC34 Q is taken as low. IC18 pulse width is a placeholder (R33*, C16 unknown).
The IC33 node is taken as driven by IC33E alone. Written by Claude; not a measurement."""
import sys
T31 = 29; T36 = 29; T18 = 10
T0, T1 = -4, 90
ts = range(T0 - 60, T1 + 1)
def at(s, t): return s[max(min(t, T1), T0 - 60)]
def inv(s, d=1): return {t: 1 - at(s, t - d) for t in ts}
def dly(s, d): return {t: at(s, t - d) for t in ts}
def chain(n, s):
    for _ in range(n): s = inv(s)
    return s
def mono(trig_rise, width):                    # pulse of given width at each rising edge of trig
    out = {t: 0 for t in ts}
    for t in ts:
        if at(trig_rise, t) == 1 and at(trig_rise, t - 1) == 0:
            for k in range(width):
                if t + k in out: out[t + k] = 1
    return out
Q31 = {t: 1 if 0 <= t < T31 else 0 for t in ts}
d11 = chain(11, Q31); d12 = chain(12, Q31)
strobeB = inv(Q31)                               # IC28B: NAND(Q31, not Q34), Q34 low
s1_17 = inv(d12)                                 # IC32B: S1 of IC1/IC7
Q18 = mono(d12, T18)                             # IC18 B = end of delay line 1
A71 = chain(6, Q18)
trig36 = inv(d11)                                # IC29 2Y = NOT(IC24 pin 6) with IC27 pin 8 low
Q36 = mono(inv(trig36, 0), T36)                  # 74121 A inputs: falling edge of 2Y starts it
strobeA = inv(chain(2, Q36))                     # IC33E, IC33D, IC28D
rows = [("IC31.6  Q", Q31, "#222"), ("IC28.6  strobe B (L = on)", strobeB, "#b5470b"),
        ("IC24.8  line 1, stage 12", d12, "#1f5fa8"), ("IC32.4  S1 IC1/IC7 (L = on)", s1_17, "#b5470b"),
        ("IC18.6  Q (width unknown)", Q18, "#888"), ("A71  (IC17, +6 stages)", A71, "#1f5fa8"),
        ("IC29.6  trigger IC36", trig36, "#1f5fa8"), ("IC36.6  Q", Q36, "#222"),
        ("IC28.11  strobe A (L = on)", strobeA, "#b5470b")]
U = 9; LX = 230; RH = 26; AMP = 13
W = LX + (T1 - T0) * U + 20; H = 70 + len(rows) * RH + 70
o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
     'font-family="DejaVu Sans Mono, monospace" font-size="12">', f'<rect width="{W}" height="{H}" fill="#fff"/>',
     '<text x="10" y="22" font-size="15" font-weight="bold">One cycle as traced, A9 = A10 = high (assumed): IC31, then IC36</text>',
     '<text x="10" y="42" fill="#555">strobe B: line sinks, group sources IC6/IC12 · S1 IC1/IC7: group sources set 1 · strobe A: line sources, all group sinks</text>']
def x(t): return LX + (t - T0) * U
y = 60
for t in range(T0, T1 + 1):
    if t % 10 == 0:
        o.append(f'<line x1="{x(t)}" y1="{y - 4}" x2="{x(t)}" y2="{y + len(rows) * RH}" stroke="#ddd" stroke-dasharray="2,3"/>')
for i, (nm, s, col) in enumerate(rows):
    yb = y + i * RH + RH - 6
    o.append(f'<text x="10" y="{yb - 3}">{nm}</text>')
    pts, prev = [], None
    for t in range(T0, T1 + 1):
        v = s[t]
        if prev is not None and v != prev: pts.append((x(t), yb - AMP * prev))
        pts.append((x(t), yb - AMP * v)); prev = v
    dash = ' stroke-dasharray="5,3"' if col == "#888" else ''
    o.append('<polyline points="' + " ".join(f"{a},{b}" for a, b in pts) + f'" fill="none" stroke="{col}" stroke-width="2"{dash}/>')
y += len(rows) * RH
for t in range(T0, T1 + 1):
    if t % 10 == 0:
        o.append(f'<text x="{x(t) - 6}" y="{y + 12}" fill="#777" font-size="10">{t}</text>')
y += 30
o.append(f'<text x="10" y="{y}" fill="#555">1 unit = one gate delay (about 10 ns). IC31 and IC36 pulses 29 units each (estimate, C21/C24 assumed 100 pF).</text>')
o.append(f'<text x="10" y="{y + 16}" fill="#555">IC34 Q taken as low, monoflop trigger delays left out. Unit-delay sketch by Claude from the traced board, not a measurement.</text>')
o.append('</svg>')
open(sys.argv[1], "w").write("\n".join(o))
def runs(s, v):
    r, st = [], None
    for t in range(T0, T1 + 2):
        c = t <= T1 and s[t] == v
        if c and st is None: st = t
        if not c and st is not None: r.append((st, t)); st = None
    return r
for nm, s, _ in rows: print(f"{nm:30s} high: {runs(s, 1)}")
