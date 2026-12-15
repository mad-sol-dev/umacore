#!/usr/bin/env python3
"""timing_sketch_ic36.py - unit-delay sketch of delay line 3 (IC36 -> IC25/IC26) and the IC28 pin 11 strobe.
Usage: python3 timing_sketch_ic36.py ../docs/driver_board_timing_ic36.svg
1 unit = one gate delay (about 10 ns for a 7404). Written by Claude; not a measurement."""
import sys
T = 29
T0, T1 = -4, T + 16
ts = range(T0 - 40, T1 + 1)
def at(s, t): return s[max(min(t, T1), T0 - 40)]
def inv(s, d=1): return {t: 1 - at(s, t - d) for t in ts}
def comb(a, b, op): return {t: op(a[t], b[t]) for t in ts}
Q = {t: 1 if 0 <= t < T else 0 for t in ts}
def chain(n, s):
    for _ in range(n): s = inv(s)
    return s
def strobe(node):                      # IC33D, then IC28D (IC34 Q assumed low); low = on
    return inv(inv(node))
AND = lambda a, b: a & b; OR = lambda a, b: a | b
s1 = chain(1, Q)
taps = [("IC36.6  Q", Q), ("IC33.10  (1)", s1), ("IC25.10  (4)", chain(4, Q)),
        ("IC27.1  (7)", chain(7, Q)), ("IC26.10  (10)", chain(10, Q)),
        ("IC27.12  (11)", chain(11, Q)), ("IC29.1  (12)", chain(12, Q))]
strobes = [("A  follows IC33E", strobe(s1)),
           ("B  node, low wins", strobe(comb(chain(4, Q), s1, AND))),
           ("B  node, high wins", strobe(comb(chain(4, Q), s1, OR))),
           ("C  factory, low wins", strobe(comb(chain(10, Q), s1, AND))),
           ("C  factory, high wins", strobe(comb(chain(10, Q), s1, OR)))]
U = 15; LX = 200; RH = 26; AMP = 13
W = LX + (T1 - T0) * U + 20
H = 40 + 34 + len(taps) * RH + 22 + 34 + len(strobes) * RH + 22 + 56
o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
     'font-family="DejaVu Sans Mono, monospace" font-size="12">', f'<rect width="{W}" height="{H}" fill="#fff"/>',
     '<text x="10" y="22" font-size="15" font-weight="bold">Delay line 3 (IC36 → IC25/IC26) and the IC28 pin 11 strobe</text>']
def x(t): return LX + (t - T0) * U
def panel(y, title, rows, color, axis_note):
    o.append(f'<text x="10" y="{y + 18}" font-weight="bold" font-size="13">{title}</text>')
    y += 34
    for t in range(T0, T1 + 1):
        if t % 5 == 0 or t == T:
            red = t in (0, T)
            o.append(f'<line x1="{x(t)}" y1="{y - 4}" x2="{x(t)}" y2="{y + len(rows) * RH}" stroke="{"#c33" if red else "#ddd"}"'
                     + ('' if red else ' stroke-dasharray="2,3"') + '/>')
    for i, (nm, s) in enumerate(rows):
        yb = y + i * RH + RH - 6
        o.append(f'<text x="10" y="{yb - 3}">{nm}</text>')
        pts, prev = [], None
        for t in range(T0, T1 + 1):
            v = s[t]
            if prev is not None and v != prev: pts.append((x(t), yb - AMP * prev))
            pts.append((x(t), yb - AMP * v)); prev = v
        o.append('<polyline points="' + " ".join(f"{a},{b}" for a, b in pts) +
                 f'" fill="none" stroke="{"#222" if (i == 0 and color != "#b5470b") else color}" stroke-width="2"/>')
    y += len(rows) * RH
    for t in range(T0, T1 + 1):
        if (t % 5 == 0 and abs(t - T) > 1) or t == T:
            o.append(f'<text x="{x(t) - 4}" y="{y + 12}" fill="#777" font-size="10">{"T" if t == T else t}</text>')
    return y + 22
y = panel(40, "Taps of the delay line (traced; number of inverter stages after IC36 Q in brackets)", taps, "#1f5fa8", "")
y = panel(y, "IC28 pin 11 (strobe, low = on) for the readings of the IC33 pin 9/10 node", strobes, "#b5470b", "")
o.append(f'<text x="10" y="{y + 4}" fill="#555">1 unit = one gate delay (about 10 ns); IC36 pulse T = {T} units (estimate, C24 assumed 100 pF).</text>')
o.append(f'<text x="10" y="{y + 20}" fill="#555">IC34 Q assumed low. Unit-delay sketch by Claude from the traced board, not a measurement.</text>')
o.append('</svg>')
open(sys.argv[1], "w").write("\n".join(o))
for nm, s in strobes:
    on = [t for t in range(T0, T1 + 1) if s[t] == 0]
    runs, st = [], None
    for t in range(T0, T1 + 2):
        v = (t <= T1 and s[t] == 0)
        if v and st is None: st = t
        if not v and st is not None: runs.append((st, t)); st = None
    print(f"{nm:24s} strobe on: {runs}")
