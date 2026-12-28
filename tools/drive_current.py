#!/usr/bin/env python3
"""
drive_current.py - drive voltage and drive current of the core plane, from the
regulator on the core board to the source resistor pairs on the driver board,
and the field this current makes in a 14 mil and an 18 mil core. Also the nominal
values behind the readings in circuit, and the threshold of the sense amplifiers.

Usage:
    python3 tools/drive_current.py

Everything here is calculated from part values and data sheets, nothing is
measured in operation. Values and paths: docs/core_board.md (temperature
compensation), docs/driver_board_circuit.md (drive switches), docs/core_plane.md
(size of the cores).

Written by Claude (Anthropic) for the maintainer.
"""
from math import pi

# --- divider of the regulator, readings of the maintainer in circuit (kOhm) ---
R6_READ, R7_READ, R8, R9_READ = 4.177, 9.174, 110.0, 1.95
# --- R14, R16, R18, readings of the maintainer in circuit (kOhm); R15, R17, R19 marked 10R0 ---
R14_READ, R15 = 1.118, 0.010            # three equal dividers from A69 to GND
# LM300 feedback voltage, data sheet: min, typical, max
VFB = (1.63, 1.70, 1.81)

# --- source resistor pairs, measured in circuit without test leads (Ohm) ---
PAIR = {"X group": 27.08, "X line": 23.85, "Y group": 28.71, "Y line": 26.70}
R_WIRE = {"X": 2.0, "Y": 1.75}          # one drive wire, from the readings
R_BASE = 270.0                          # R1-R12
# assumed drops: one switch, one diode (small, typical, large)
V_SWITCH = (0.15, 0.25, 0.50)
V_DIODE = (0.75, 0.85, 1.00)
VBE = 1.5                               # assumed, node R to source output

# --- cores of the Electronic Memories data sheet: OD, ID (mil), mA, ns typ. ---
EM = {"12-100": (18, 11.5, 870, 150), "18-100": (18, 11.5, 750, 190),
      "14-100": (18, 11.5, 900, 185), "22-103": (21, 14, 640, 265),
      "22-105": (23, 14, 640, 240), "31-120": (31, 20, 450, 400),
      "34-107": (30, 18, 700, 450), "38-100": (30, 20, 550, 520)}
FABRITEK = (23, 15, (710, 800))         # US 3,575,862; 800 mA, examples 6, 8, 14: 710 mA


def par(a, b):
    return a * b / (a + b)


def unpar(read, path):
    """true value of a resistor that reads `read` with `path` in parallel"""
    return 1 / (1 / read - 1 / path)


def vcc2(vfb, r6, r7, r9):
    node = vfb * (1 + r7 / r6)
    return node + (vfb / r6 + node / R8) * r9


def line_current(v, pair, wire, diodes, k):
    """k = 0 small, 1 typical, 2 large drops; returns mA"""
    i = 0.15
    for _ in range(50):
        vs = diodes * V_DIODE[k] + i * wire + V_SWITCH[k]
        i = (v - V_SWITCH[k] - vs) / pair + (v - vs - VBE) / R_BASE
    return i * 1000, vs


def field(ma, od, id_):
    """A/m at the mean diameter"""
    return ma / 1000 / (pi * (od + id_) / 2 * 25.4e-6)


r6 = unpar(R6_READ, R7_READ + R8)
r7 = unpar(R7_READ, R6_READ + R8)
print(f"R6, R7 with the parallel paths taken out: {r6:.2f} k, {r7:.2f} k (E96: 4.32 k, 10.0 k)")
print(f"check: 4.32 k and 10.0 k would read {par(4.32, 10 + R8):.3f} k and {par(10, 4.32 + R8):.3f} k in circuit")
# across each of the three lie the other two, through GND and L3: the reading is x in parallel with
# R15 + (x + R15) / 2, solved for x
_b = 3 * (R14_READ - R15)
r14 = (_b + (_b ** 2 + 12 * R14_READ * R15) ** 0.5) / 2
print(f"R14, R16, R18 with the other two dividers taken out: {r14:.2f} k (E96: 3.32 k, would read "
      f"{par(3.32, R15 + (3.32 + R15) / 2):.3f} k in circuit)")
print(f"check from A69 to GND, all three dividers side by side: {(3.32 + R15) / 3:.2f} k, "
      f"with parts of 1.118 k it would be {(R14_READ + R15) / 3:.2f} k")
print("threshold of the sense amplifiers, 3.32 k and 10 Ohm: "
      + ", ".join(f"{1000 * v * R15 / (3.32 + R15):.1f} mV at {v} V" for v in (4.6, 4.7, 5.0)))
volts = [vcc2(v, 4.32, 10.0, R9_READ) for v in VFB]
print("VCC2 with R9 and RT1 together 1.95 k: " + ", ".join(f"{v:.2f} V" for v in volts))
print(f"VCC2 with RT1 = 0 (hot), typical: {vcc2(VFB[1], 4.32, 10.0, 0):.2f} V")

res = {}
for name, pair, axis, diodes in (("read X", "X group", "X", 1), ("write X", "X line", "X", 2),
                                 ("read Y", "Y group", "Y", 1), ("write Y", "Y line", "Y", 2)):
    lo, mid, hi = (line_current(volts[j], PAIR[pair], R_WIRE[axis], diodes, k)
                   for j, k in ((0, 2), (1, 1), (2, 0)))
    res[name] = (lo[0], mid[0], hi[0])
    limit = (16 * (volts[1] - mid[1] - 2.2) / 0.27) + 1.6 * (volts[1] - mid[1] - 2.9)
    inner = (16 * (volts[1] - mid[1] - 2.2) / 0.575) + 1.6 * (volts[1] - mid[1] - 2.9)
    print(f"{name:8s} {lo[0]:4.0f} / {mid[0]:4.0f} / {hi[0]:4.0f} mA; base drive good for {limit:.0f} mA "
          f"(with the internal 575 Ohm: {inner:.0f} mA)")

print("A31 for the same inhibit current (47 Ohm, winding 5 Ohm and 0.3 V assumed): "
      + ", ".join(f"{i / 1000 * 52 + 0.3:.1f} V at {i} mA" for i in (150, 180)))

full = {}
for half in ("read", "write"):
    full[half] = [res[half + " X"][k] + res[half + " Y"][k] for k in range(3)]
    print(f"full current, {half}: " + " / ".join(f"{x:.0f}" for x in full[half]) + " mA")

lo, hi = min(f[0] for f in full.values()), max(f[2] for f in full.values())
for od, id_ in ((14, 9), (18, 11.5)):
    print(f"field in a {od}/{id_} mil core: {field(lo, od, id_):.0f} to {field(hi, od, id_):.0f} A/m")
    for ma in FABRITEK[2]:
        h = field(ma, *FABRITEK[:2])
        print(f"   field of the Fabri-Tek patent at {ma} mA ({h:.0f} A/m) would take {h * pi * (od + id_) / 2 * 25.4e-3:.0f} mA")
for n, (od, id_, ma, ns) in EM.items():
    print(f"   {n}: {od}/{id_} mil, {ma} mA, {field(ma, od, id_):.0f} A/m, {ns} ns")
