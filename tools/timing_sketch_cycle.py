#!/usr/bin/env python3
"""timing_sketch_cycle.py - unit-delay sketch of one cycle with A9 = A10 = high (assumed):
IC34 opens the window and starts IC31, delay line 1, IC18, IC36 started from the end of delay line 1,
write strobe through IC33 (7411), and the clear of IC34 from the end of delay line 3 (IC29 1Y, C22, IC35).
Usage: python3 timing_sketch_cycle.py ../docs/driver_board_timing_cycle.svg
1 unit = one gate delay (about 10 ns for a 7404). Monoflop trigger delays are left out; IC31 starts two gates (IC28A, IC30A) after IC34 Q; the IC34
pulse is taken as longer than the cycle, so the clear ends it. A4 and the +5V divider on IC33 are
taken as high. IC18 pulse width estimated from R33 1.83 kOhm and C16 99.3 pF. Written by Claude; not a measurement."""
import sys
T31 = 29; T36 = 29; T18 = 13
T0, T1 = -4, 100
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
Q34_open = {t: 1 if t >= 0 else 0 for t in ts}       # IC34 Q rises at 0, ended by the clear below
Q31 = {t: 1 if 2 <= t < 2 + T31 else 0 for t in ts}  # IC31 B = A26: IC28A, IC30A after IC34 Q
d11 = chain(11, Q31); d12 = chain(12, Q31)
s1_17 = inv(d12)                                 # IC32B: S1 of IC1/IC7
Q18 = mono(d12, T18)                             # IC18 B = end of delay line 1
A71 = chain(6, Q18)
trig36 = inv(d11)                                # IC29 2Y = NOT(IC24 pin 6) with IC27 pin 8 low
Q36 = mono(inv(trig36, 0), T36)                  # 74121 A inputs: falling edge of 2Y starts it
y1 = inv(chain(12, Q36))                         # IC29 1Y = NOT(IC32 pin 2) with A9 = A10 = high
clr = {t: 0 if any(at(y1, t - 1 - k) == 1 and at(y1, t - 2 - k) == 0 for k in range(3)) else 1 for t in ts}
t_clr = min([t for t in ts if t >= 0 and clr[t] == 0] + [T1 + 1])
Q34 = {t: 1 if 0 <= t < t_clr else 0 for t in ts}  # C22/R27 edge pulse, IC35 (5 -> 6), clear low
en = dly(Q34, 1)                                 # IC33 gate 1: IC34 Q AND A4 AND divider
strobeB = inv({t: Q31[t] & en[t] for t in ts})   # IC28B: NAND(IC31 Q, IC33 pin 12)
g3 = dly({t: Q36[t] & chain(4, Q36)[t] for t in ts}, 1)   # IC33 gate 3: IC36 Q AND stage 4
strobeA = inv({t: g3[t] & en[t] for t in ts})    # IC28D: NAND(IC33 pin 8, IC33 pin 12)
rows = [("IC34.8  Q, window", Q34, "#222"), ("IC31.6  Q", Q31, "#222"), ("IC28.6  read strobe (L = on)", strobeB, "#b5470b"),
        ("IC24.8  line 1, stage 12", d12, "#1f5fa8"), ("IC32.4  S1 IC1/IC7 (L = on)", s1_17, "#b5470b"),
        ("IC18.6  Q (estimate)", Q18, "#888"), ("A71  (IC17, +6 stages)", A71, "#1f5fa8"),
        ("IC29.6  trigger IC36", trig36, "#1f5fa8"), ("IC36.6  Q", Q36, "#222"),
        ("IC33.8  Q AND stage 4", g3, "#1f5fa8"), ("IC28.11  write strobe (L = on)", strobeA, "#b5470b"),
        ("IC29.8  1Y", y1, "#1f5fa8"), ("IC35.6  clear IC34 (L)", clr, "#1f5fa8")]
U = 9; LX = 230; RH = 26; AMP = 13
W = LX + (T1 - T0) * U + 20; H = 70 + len(rows) * RH + 70
o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
     'font-family="DejaVu Sans Mono, monospace" font-size="12">', f'<rect width="{W}" height="{H}" fill="#fff"/>',
     '<text x="10" y="22" font-size="15" font-weight="bold">One cycle as traced, A9 = A10 = high (assumed): IC34 window, IC31, then IC36</text>',
     '<text x="10" y="42" fill="#555">read strobe: line sinks, group sources IC6/IC12 · S1 IC1/IC7: X group sources · write strobe: line sources, all group sinks</text>']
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
o.append(f'<text x="10" y="{y}" fill="#555">1 unit = one gate delay (about 10 ns). IC31 and IC36 pulses 29 units each (estimate, C21/C24 assumed 100 pF like C25), IC18 13 units (estimate, R33 1.83 kΩ, C16 99.3 pF).</text>')
o.append(f'<text x="10" y="{y + 16}" fill="#555">IC34 pulse taken as longer than the cycle, A4 high, trigger delays left out. Unit-delay sketch by Claude from the traced board, not a measurement.</text>')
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
