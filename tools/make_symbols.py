#!/usr/bin/env python3
"""
make_symbols.py - write umacore.kicad_sym, the symbol library for the UMACORE schematics.

Functional block symbols: every pin visible, inputs left, outputs right,
supply pins at the bottom of the left side (no hidden power pins, so nothing
is connected that is not on the board).

Pin functions: SN75325 from the TI Memory Interface Data Book 1977, p. 198;
TTL parts from the standard TI pinouts (cross-checked against the supply nets
of the traced board).

Core board parts, where the pin functions come from:
  7524      TI Memory Interface Data Book 1977, p. 42 (J or N package)
  74H01     TI TTL Data Book 1976, pp. 5-6, 5-7: pinout of the 7403, not of the 7401
  7410/7474 standard TI pinouts, the same for the 74H types in the DIP
  LM300     National data sheet LM100/LM200/LM300, p. 1-1, metal can package
  2N4919    onsemi data sheet 2N4918/D, case 77, style 1: E C B
  2N1132    Central Semiconductor data sheet of the sister type 2N1131, TO-39:
            E B C; no 2N1132 data sheet seen
The wiring traced on the core board so far fits these pinouts.

The schematics are drawn by function, so some parts are also there split into
units: SN75325 and SN7450 on the driver board; SN7524, SN75453, R_Array_?_Units and
CARD_EDGE_96_Units on the core board. The block symbols of the same parts stay.

Usage: python3 make_symbols.py [out.kicad_sym]

Written with Claude (Anthropic).
"""
import math
import sys

P = 2.54
I, O, PW, PS, OC, NC = "input", "output", "power_in", "passive", "open_collector", "no_connect"

# name: (description, footprint, left pins, right pins); pin = (number, name, type) or None for a gap
TYPES = {
    "7404": ("Hex inverter", "Package_DIP:DIP-14_W7.62mm",
             [(1, "1A", I), (3, "2A", I), (5, "3A", I), (9, "4A", I), (11, "5A", I), (13, "6A", I), None,
              (14, "VCC", PW), (7, "GND", PW)],
             [(2, "1Y", O), (4, "2Y", O), (6, "3Y", O), (8, "4Y", O), (10, "5Y", O), (12, "6Y", O)]),
    "7400": ("Quad 2-input NAND (7400, 74H00, 7437)", "Package_DIP:DIP-14_W7.62mm",
             [(1, "1A", I), (2, "1B", I), (4, "2A", I), (5, "2B", I), (9, "3A", I), (10, "3B", I),
              (12, "4A", I), (13, "4B", I), None, (14, "VCC", PW), (7, "GND", PW)],
             [(3, "1Y", O), None, (6, "2Y", O), None, (8, "3Y", O), None, (11, "4Y", O)]),
    "7450": ("Dual 2-wide 2-input AND-OR-invert, one expandable", "Package_DIP:DIP-14_W7.62mm",
             [(1, "1A", I), (13, "1B", I), (9, "1C", I), (10, "1D", I), (12, "1X", PS), (11, "~{1X}", PS), None,
              (2, "2A", I), (3, "2B", I), (4, "2C", I), (5, "2D", I), None, (14, "VCC", PW), (7, "GND", PW)],
             [(8, "1Y", O), None, None, None, None, None, None, (6, "2Y", O)]),
    "7442": ("BCD to decimal decoder, outputs active low", "Package_DIP:DIP-16_W7.62mm",
             [(15, "A", I), (14, "B", I), (13, "C", I), (12, "D", I), None, None, None, None,
              (16, "VCC", PW), (8, "GND", PW)],
             [(1, "~{0}", O), (2, "~{1}", O), (3, "~{2}", O), (4, "~{3}", O), (5, "~{4}", O), (6, "~{5}", O),
              (7, "~{6}", O), (9, "~{7}", O), (10, "~{8}", O), (11, "~{9}", O)]),
    "7475": ("4-bit bistable latch", "Package_DIP:DIP-16_W7.62mm",
             [(2, "1D", I), (3, "2D", I), (13, "E12", I), (6, "3D", I), (7, "4D", I), (4, "E34", I), None,
              (5, "VCC", PW), (12, "GND", PW)],
             [(16, "1Q", O), (1, "~{1Q}", O), (15, "2Q", O), (14, "~{2Q}", O), (10, "3Q", O), (11, "~{3Q}", O),
              (9, "4Q", O), (8, "~{4Q}", O)]),
    "74121": ("Monostable multivibrator", "Package_DIP:DIP-14_W7.62mm",
              [(3, "~{A1}", I), (4, "~{A2}", I), (5, "B", I), None, (9, "Rint", PS), (10, "Cext", PS),
               (11, "RCext", PS), None, (14, "VCC", PW), (7, "GND", PW)],
              [(6, "Q", O), (1, "~{Q}", O), None, (2, "NC", NC), (8, "NC", NC), (12, "NC", NC), (13, "NC", NC)]),
    "74122": ("Retriggerable monostable multivibrator with clear", "Package_DIP:DIP-14_W7.62mm",
              [(1, "~{A1}", I), (2, "~{A2}", I), (3, "B1", I), (4, "B2", I), (5, "~{CLR}", I), None,
               (9, "Rint", PS), (11, "Cext", PS), (13, "RCext", PS), None, (14, "VCC", PW), (7, "GND", PW)],
              [(8, "Q", O), (6, "~{Q}", O), None, (10, "NC", NC), (12, "NC", NC)]),
    "75325": ("Memory core driver, dual source and dual sink switch", "Package_DIP:DIP-16_W7.62mm",
              [(3, "A", I), (14, "B", I), (4, "S1", I), None, (6, "C", I), (11, "D", I), (5, "S2", I), None,
               (13, "R", PS), (12, "Rint", PS), None, (9, "VCC1", PW), (16, "VCC2", PW), (8, "GND", PW)],
              [(1, "SRC", PS), (2, "W", PS), (15, "X", PS), None, (7, "Y", OC), (10, "Z", OC)]),
    "75453": ("Dual peripheral positive-OR driver (TI 1981 Interface Circuits Data Book)", "Package_DIP:DIP-8_W7.62mm",
              [(1, "1A", I), (2, "1B", I), (6, "2A", I), (7, "2B", I), None, (8, "VCC", PW), (4, "GND", PW)],
              [(3, "1Y", OC), None, (5, "2Y", OC)]),
    # core board
    "7524": ("Dual core memory sense amplifier with strobes (TI 1977 Memory Interface Data Book, p. 42)",
             "Package_DIP:DIP-16_W7.62mm",
             [(2, "1A1", I), (3, "1A2", I), (15, "1S", I), None, (6, "2A1", I), (7, "2A2", I), (11, "2S", I), None,
              (5, "+Vref", I), (4, "-Vref", I), (1, "Cext", PS), None,
              (16, "VCC+", PW), (8, "VCC-", PW), (9, "GND1", PW), (13, "GND2", PW)],
             [(14, "1W", O), None, None, None, (12, "2W", O), None, None, None, (10, "NC", NC)]),
    "74H01": ("Quad 2-input NAND, open collector; pinout of the 7403, not of the 7401", "Package_DIP:DIP-14_W7.62mm",
              [(1, "1A", I), (2, "1B", I), (4, "2A", I), (5, "2B", I), (9, "3A", I), (10, "3B", I),
               (12, "4A", I), (13, "4B", I), None, (14, "VCC", PW), (7, "GND", PW)],
              [(3, "1Y", OC), None, (6, "2Y", OC), None, (8, "3Y", OC), None, (11, "4Y", OC)]),
    "7410": ("Triple 3-input NAND (7410, 74H10)", "Package_DIP:DIP-14_W7.62mm",
             [(1, "1A", I), (2, "1B", I), (13, "1C", I), (3, "2A", I), (4, "2B", I), (5, "2C", I),
              (9, "3A", I), (10, "3B", I), (11, "3C", I), None, (14, "VCC", PW), (7, "GND", PW)],
             [(12, "1Y", O), None, None, (6, "2Y", O), None, None, (8, "3Y", O)]),
    "7474": ("Dual D flip-flop with preset and clear (7474, 74H74)", "Package_DIP:DIP-14_W7.62mm",
             [(4, "~{1PRE}", I), (2, "1D", I), (3, "1CLK", I), (1, "~{1CLR}", I), None,
              (10, "~{2PRE}", I), (12, "2D", I), (11, "2CLK", I), (13, "~{2CLR}", I), None,
              (14, "VCC", PW), (7, "GND", PW)],
             [None, (5, "1Q", O), (6, "~{1Q}", O), None, None, None, (9, "2Q", O), (8, "~{2Q}", O)]),
    "LM300": ("Voltage regulator, TO-99; pin 4 connected to the case",
              "Package_TO_SOT_THT:TO-99-8",
              [(3, "VIN", PW), None, (6, "FB", I), (5, "REF_BYP", PS), None, (4, "GND", PW)],
              [(2, "BOOST", PS), (1, "ILIM", PS), (8, "VOUT", PS), None, (7, "COMP", PS)]),
}
for n in (8, 14, 16):
    h = n // 2
    TYPES[f"DIP-{n}"] = (f"Generic DIP-{n}, function unknown", f"Package_DIP:DIP-{n}_W7.62mm",
                         [(i, str(i), PS) for i in range(1, h + 1)],
                         [(n + 1 - i, str(n + 1 - i), PS) for i in range(1, h + 1)])
TYPES["Q4"] = ("Transistor, type and pinout unknown", "",
               [(1, "1", PS), (2, "2", PS)], [(3, "3", PS), (4, "4", PS)])


def fmt(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def prop(name, val, x, y, hide=False, just=None):
    j = f"\n\t\t\t\t(justify {just})" if just else ""
    h = "\n\t\t\t(hide yes)" if hide else ""
    return (f'\t\t(property "{name}" "{val}"\n\t\t\t(at {fmt(x)} {fmt(y)} 0){h}\n'
            f'\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t){j}\n\t\t\t)\n\t\t)\n')


def pin(num, name, typ, x, y, ang, length=P, shape="line"):
    hide = "\n\t\t\t\t(hide yes)" if typ == NC and False else ""
    return (f'\t\t\t(pin {typ} {shape}\n\t\t\t\t(at {fmt(x)} {fmt(y)} {ang})\n\t\t\t\t(length {fmt(length)}){hide}\n'
            f'\t\t\t\t(name "{name}"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n'
            f'\t\t\t\t(number "{num}"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)\n')


def rect(x0, y0, x1, y1, fill="background"):
    return (f'\t\t\t(rectangle\n\t\t\t\t(start {fmt(x0)} {fmt(y0)})\n\t\t\t\t(end {fmt(x1)} {fmt(y1)})\n'
            f'\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n'
            f'\t\t\t\t(fill\n\t\t\t\t\t(type {fill})\n\t\t\t\t)\n\t\t\t)\n')


def poly(pts, fill="none"):
    xy = " ".join(f"(xy {fmt(x)} {fmt(y)})" for x, y in pts)
    return (f'\t\t\t(polyline\n\t\t\t\t(pts\n\t\t\t\t\t{xy}\n\t\t\t\t)\n'
            f'\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n'
            f'\t\t\t\t(fill\n\t\t\t\t\t(type {fill})\n\t\t\t\t)\n\t\t\t)\n')


def arc(start, mid, end):
    return (f'\t\t\t(arc\n\t\t\t\t(start {fmt(start[0])} {fmt(start[1])})\n\t\t\t\t(mid {fmt(mid[0])} {fmt(mid[1])})\n'
            f'\t\t\t\t(end {fmt(end[0])} {fmt(end[1])})\n'
            f'\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n'
            f'\t\t\t\t(fill\n\t\t\t\t\t(type none)\n\t\t\t\t)\n\t\t\t)\n')


def circle(x, y, r, fill="none"):
    return (f'\t\t\t(circle\n\t\t\t\t(center {fmt(x)} {fmt(y)})\n\t\t\t\t(radius {fmt(r)})\n'
            f'\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n'
            f'\t\t\t\t(fill\n\t\t\t\t\t(type {fill})\n\t\t\t\t)\n\t\t\t)\n')


def text(t, x, y):
    return (f'\t\t\t(text "{t}"\n\t\t\t\t(at {fmt(x)} {fmt(y)} 0)\n'
            f'\t\t\t\t(effects\n\t\t\t\t\t(font\n\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)\n')


def symbol(name, ref, value, desc, footprint, body, pins, pin_names=True, pin_numbers=True,
           ref_at=(0, 0), val_at=(0, 0)):
    pn = "" if pin_names else "\t\t\t(hide yes)\n"
    nn = "" if pin_numbers else "\t\t(pin_numbers\n\t\t\t(hide yes)\n\t\t)\n"
    s = (f'\t(symbol "{name}"\n{nn}\t\t(pin_names\n\t\t\t(offset 0.508)\n{pn}\t\t)\n'
         f'\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n')
    s += prop("Reference", ref, *ref_at)
    s += prop("Value", value, *val_at)
    s += prop("Footprint", footprint, 0, 0, True)
    s += prop("Datasheet", "", 0, 0, True)
    s += prop("Description", desc, 0, 0, True)
    s += f'\t\t(symbol "{name}_0_1"\n{body}\t\t)\n'
    s += f'\t\t(symbol "{name}_1_1"\n{pins}\t\t)\n'
    s += "\t\t(embedded_fonts no)\n\t)\n"
    return s


def block(name, desc, fp, left, right, ref="IC"):
    rows = max(len(left), len(right))
    def w_of(side):
        return max([len(p[1].replace("~{", "").replace("}", "")) for p in side if p] + [1])
    half = max(5.08, round((1.27 * (w_of(left) + w_of(right)) * 0.75 + 2.54) / P) * P / 2 + 1.27)
    half = round(half / 1.27) * 1.27
    top = 0.0
    bot = -(rows - 1) * P
    pins = ""
    for i, p in enumerate(left):
        if p:
            pins += pin(p[0], p[1], p[2], -(half + P), top - i * P, 0)
    for i, p in enumerate(right):
        if p:
            pins += pin(p[0], p[1], p[2], half + P, top - i * P, 180)
    body = rect(-half, top + P, half, bot - P)
    return symbol(name, ref, name, desc, fp, body, pins,
                  ref_at=(-half, top + P + 1.27), val_at=(-half, bot - P - 1.27))


def multi(name, ref, desc, footprint, units, pin_names=False, pin_numbers=True):
    """Symbol split into units; units = [(body, pins), ...], one entry per unit."""
    s = symbol(name, ref, name, desc, footprint, "", "", pin_names, pin_numbers, (0, 7.62), (0, -7.62))
    head = s[:s.index(f'\t\t(symbol "{name}_0_1"')]
    return head + "".join(f'\t\t(symbol "{name}_{i}_1"\n{body}{pins}\t\t)\n'
                          for i, (body, pins) in enumerate(units, 1)) + "\t\t(embedded_fonts no)\n\t)\n"


def sn7524_units():
    """Two amplifiers and the supply and reference pins."""
    def amp(a1, a2, s, w):
        return (poly([(-5.08, 6.35), (-5.08, -6.35), (6.35, 0), (-5.08, 6.35)], "background"),
                pin(a1, "A1", I, -7.62, 2.54, 0) + pin(a2, "A2", I, -7.62, -2.54, 0)
                + pin(s, "S", I, 0, -7.62, 90, 4.09) + pin(w, "W", O, 10.16, 0, 180, 3.81))
    supply = (rect(-7.62, 10.16, 7.62, -10.16),
              pin(5, "+Vref", I, -10.16, 7.62, 0) + pin(4, "-Vref", I, -10.16, 0, 0)
              + pin(1, "Cext", PS, -10.16, -7.62, 0) + pin(16, "VCC+", PW, 10.16, 7.62, 180)
              + pin(8, "VCC-", PW, 10.16, 2.54, 180) + pin(9, "GND1", PW, 10.16, -2.54, 180)
              + pin(13, "GND2", PW, 10.16, -5.08, 180) + pin(10, "NC", PS, 10.16, -7.62, 180))
    desc, fp = TYPES["7524"][:2]
    return multi("SN7524", "IC", desc, fp, [amp(2, 3, 15, 14), amp(6, 7, 11, 12), supply], pin_names=True)


def sn75325_units():
    """Two source switches, two sink switches and the common pins. S1 switches both
    sources and S2 both sinks, so each strobe pin is on two units. The bubbles follow the
    function table: a switch is on with its input and its strobe low. The arrow is the
    direction of the current: out of a source, into a sink."""
    def switch(kind, a, s, y, typ):
        tip = [(4.318, -2.032), (5.08, -2.54), (4.318, -3.048)] if kind == "source" else \
              [(3.302, -2.032), (2.54, -2.54), (3.302, -3.048)]
        return (rect(-7.62, 2.54, 7.62, -5.08) + text(kind, -1.27, -1.27)
                + poly([(2.54, -2.54), (5.08, -2.54)]) + poly(tip),
                pin(*a, I, -10.16, 0, 0, shape="inverted") + pin(*s, I, -10.16, -2.54, 0, shape="inverted")
                + pin(*y, typ, 10.16, 0, 180))
    s1, s2 = (4, "S1"), (5, "S2")
    common = (rect(-10.16, 7.62, 10.16, -7.62),
              pin(13, "R", PS, -7.62, 10.16, 270) + pin(9, "VCC1", PW, 0, 10.16, 270)
              + pin(16, "VCC2", PW, 7.62, 10.16, 270) + pin(1, "SRC", PS, -7.62, -10.16, 90)
              + pin(8, "GND", PW, 0, -10.16, 90) + pin(12, "Rint", PS, 7.62, -10.16, 90))
    desc, fp = TYPES["75325"][:2]
    return multi("SN75325", "IC", desc, fp,
                 [switch("source", (3, "A"), s1, (2, "W"), PS), switch("source", (14, "B"), s1, (15, "X"), PS),
                  switch("sink", (6, "C"), s2, (7, "Y"), OC), switch("sink", (11, "D"), s2, (10, "Z"), OC), common],
                 pin_names=True)


def sn75453_units():
    """Two OR gates with open collector and the supply pins."""
    def gate(a, b, y):
        return (arc((-3.81, -3.81), (-2.589, 0), (-3.81, 3.81)) + arc((3.81, 0), (2.186, 2.609), (-0.612, 3.81))
                + arc((-0.612, -3.81), (2.186, -2.59), (3.81, 0))
                + poly([(-3.81, 3.81), (-0.612, 3.81)]) + poly([(-3.81, -3.81), (-0.612, -3.81)]),
                pin(a, "A", I, -7.62, 2.54, 0, 4.62) + pin(b, "B", I, -7.62, -2.54, 0, 4.62)
                + pin(y, "Y", OC, 7.62, 0, 180, 3.81))
    supply = (rect(-5.08, 5.08, 5.08, -5.08),
              pin(8, "VCC", PW, 0, 10.16, 270, 5.08) + pin(4, "GND", PW, 0, -10.16, 90, 5.08))
    desc, fp = TYPES["75453"][:2]
    return multi("SN75453", "IC", desc, fp, [gate(2, 1, 3), gate(6, 7, 5), supply])


def sn7450_units():
    """Two AND-OR-invert gates, the first with its expander pins, and the supply pins."""
    def bow(cx, cy, rad, a0, a1, n=12):
        return [(round(cx + rad * math.cos(math.radians(a0 + (a1 - a0) * i / n)), 3),
                 round(cy + rad * math.sin(math.radians(a0 + (a1 - a0) * i / n)), 3)) for i in range(n + 1)]

    def and_shape(y):
        edge = [(-10.16, y - 3.81)] + bow(-6.35, y, 3.81, -90, 90) + [(-10.16, y + 3.81)]
        return poly(edge + edge[:1], "background")

    def or_shape():                                   # back edge and the two sides meet in the tip at 8.89, 0
        angles = [math.pi / 2 * i / 12 for i in range(13)]
        up = [(round(4.468 + 4.422 * math.sin(t), 3), round(abs(3.81 * math.cos(t) ** 0.8), 3)) for t in angles]
        back = bow(-4.064, 0, 6.555, -35.5, 35.5)
        edge = back + up + [(x, -y) for x, y in reversed(up[:-1])]
        return poly(edge + edge[:1], "background")

    def gate(a, b, c, d, y, expander=""):
        body = (and_shape(5.08) + and_shape(-5.08) + or_shape()
                + poly([(-2.54, 5.08), (0, 5.08), (0, 2.032), (2.168, 2.032)])
                + poly([(-2.54, -5.08), (0, -5.08), (0, -2.032), (2.168, -2.032)]))
        inputs = zip((a, b, c, d), (7.62, 2.54, -2.54, -7.62))
        return (body, "".join(pin(*p, I, -15.24, at, 0, 5.08) for p, at in inputs)
                + pin(*y, O, 15.24, 0, 180, 6.35, shape="inverted") + expander)
    supply = (rect(-5.08, 5.08, 5.08, -5.08) + text("VCC", 0, 3.302) + text("GND", 0, -3.302),
              pin(14, "VCC", PW, 0, 12.7, 270, 7.62) + pin(7, "GND", PW, 0, -12.7, 90, 7.62))
    expander = pin(12, "1X", PS, 2.54, -10.16, 90, 6.604) + pin(11, "~{1X}", PS, 5.08, -10.16, 90, 6.35)
    desc, fp = TYPES["7450"][:2]
    return multi("SN7450", "IC", desc, fp,
                 [gate((1, "1A"), (13, "1B"), (9, "1C"), (10, "1D"), (8, "1Y"), expander),
                  gate((2, "2A"), (3, "2B"), (4, "2C"), (5, "2D"), (6, "2Y")), supply])


def resistor_array_units(n):
    """The resistor array with one unit per resistor. Pin 1 of the bus is on every
    resistor, the last unit holds the other bus pins."""
    total = n + n // 4 + 1
    bus = list(range(1, total + 1, 5))
    free = [i for i in range(1, total + 1) if i not in bus]
    units = [(rect(-1.016, 2.54, 1.016, -2.54, "none"),
              pin(num, f"R{i}", PS, 0, 5.08, 270) + pin(1, "COM", PS, 0, -5.08, 90)) for i, num in enumerate(free, 1)]
    rest = bus[1:]
    units.append((rect(-1.27, 0, len(rest) * 5.08 - 3.81, -1.27),
                  "".join(pin(num, "COM", PS, i * 5.08, 2.54, 270) for i, num in enumerate(rest))))
    return multi(f"R_Array_{n}_Units", "RN", f"{n} resistors on a common bus wire, one unit per resistor; "
                 f"bus on pins {', '.join(map(str, bus))}", f"umacore:R_Array_{n}_Bussed_P2.54mm_Standing", units)


def card_edge_units():
    """The card edge with one unit per contact; the contact number shows in the box."""
    return multi("CARD_EDGE_96_Units", "P", "Card edge 2x48, one unit per contact: odd pins on the back, even pins on the front",
                 "umacore:con-edge-96", [(rect(-6.35, 1.016, 0, -1.016), pin(i, f"P1.{i}", PS, 2.54, 0, 180))
                                         for i in range(1, 97)], pin_names=True, pin_numbers=False)


def diode_array(common):
    """Eight diodes on a common bus bar (core board matrices CL-X00, CL-Y00).
    common = "K" (cathodes on the bus) or "A" (anodes on the bus). Pin 1 is the bus,
    pins 2-9 the free diode ends, as in the footprints D_Array_8_Common?_P*_Standing."""
    other = "A" if common == "K" else "K"
    body = rect(-5.08, 10.16, 5.08, -10.16, "none")
    pins = pin(1, common, PS, 7.62, 0, 180)
    for i in range(8):
        y = 8.89 - i * P
        if common == "K":    # anode at the free end, cathode bar towards the bus
            body += poly([(-1.778, y + 0.762), (-1.778, y - 0.762), (-0.254, y), (-1.778, y + 0.762)], "outline")
            body += poly([(-0.254, y + 0.762), (-0.254, y - 0.762)])
        else:                # cathode bar at the free end, anode towards the bus
            body += poly([(-0.254, y + 0.762), (-0.254, y - 0.762), (-1.778, y), (-0.254, y + 0.762)], "outline")
            body += poly([(-1.778, y + 0.762), (-1.778, y - 0.762)])
        body += poly([(-5.08, y), (-1.778, y)]) + poly([(-0.254, y), (2.54, y)])
        pins += pin(i + 2, f"{other}{i + 1}", PS, -7.62, y, 0)
    body += poly([(2.54, 8.89), (2.54, -8.89)]) + poly([(2.54, 0), (5.08, 0)])
    word = "cathodes" if common == "K" else "anodes"
    return symbol(f"D_Array_8_Common{common}", "CL", f"D_Array_8_Common{common}",
                  f"8 diodes, {word} on a common bus bar (pin 1), free ends pins 2-9; "
                  f"footprints umacore:D_Array_8_Common{common}_P2.54mm_Standing / _P5.08mm_Standing",
                  "", body, pins, pin_names=False, ref_at=(0, 11.43), val_at=(0, -11.43))


def resistor_array(n):
    """n resistors on a common bus wire (core board RN1-RN3). Bus on pin 1 and on every
    fifth pin after it, as in the footprints R_Array_?_Bussed_P2.54mm_Standing."""
    total = n + n // 4 + 1
    bus = list(range(1, total + 1, 5))
    free = [i for i in range(1, total + 1) if i not in bus]
    top = (n - 1) * P / 2
    body = rect(-5.08, top + 1.27, 5.08, -top - 1.27, "none")
    pins = ""
    for i, num in enumerate(free):
        y = top - i * P
        body += rect(-2.54, y + 0.635, 1.27, y - 0.635, "none")
        body += poly([(-5.08, y), (-2.54, y)]) + poly([(1.27, y), (2.54, y)])
        pins += pin(num, f"R{i + 1}", PS, -7.62, y, 0)
    body += poly([(2.54, top), (2.54, -top)])
    for i, num in enumerate(bus):
        y = (len(bus) - 1) * P / 2 - i * P
        body += poly([(2.54, y), (5.08, y)])
        pins += pin(num, "COM", PS, 7.62, y, 180)
    return symbol(f"R_Array_{n}_Bussed", "RN", f"R_Array_{n}_Bussed",
                  f"{n} resistors on a common bus wire, bus on pins {', '.join(map(str, bus))}",
                  f"umacore:R_Array_{n}_Bussed_P2.54mm_Standing", body, pins, pin_names=False,
                  ref_at=(0, top + 2.54), val_at=(0, -top - 2.54))


def pnp(name, desc, footprint, e, b, c):
    """PNP transistor, emitter up."""
    body = (circle(1.27, 0, 2.8194) + poly([(0.635, 1.905), (0.635, -1.905)])
            + poly([(0.635, 0.635), (2.54, 2.54)]) + poly([(0.635, -0.635), (2.54, -2.54)])
            + poly([(1.016, 1.016), (1.524, 2.159), (2.159, 1.524), (1.016, 1.016)], "outline"))
    pins = (pin(b, "B", PS, -5.08, 0, 0, 5.715) + pin(e, "E", PS, 2.54, 5.08, 270)
            + pin(c, "C", PS, 2.54, -5.08, 90))
    return symbol(name, "Q", name, desc, footprint, body, pins, pin_names=False,
                  ref_at=(7.62, 1.27), val_at=(7.62, -1.27))


def pulse_transformer():
    """TR1 of the driver board: two windings 1:1, 1-2 and 3-4, drawn by the maintainer.
    The dots mark the like ends, pins 1 and 4 (measured by the maintainer, 21 December 2026)."""
    body = "".join(arc((-2.54, y), (-1.778, y - 0.762), (-2.54, y - 1.524)) for y in (3.048, 1.524, 0, -1.524))
    body += "".join(arc((2.54, y - 1.524), (1.778, y - 0.762), (2.54, y)) for y in (3.048, 1.524, 0, -1.524))
    body += "".join(poly([(x, y), (x, y - 2.032)]) for x in (-2.54, 2.54) for y in (5.08, -3.048))
    body += poly([(-0.635, 3.175), (-0.635, -3.175)]) + poly([(0.635, 3.175), (0.635, -3.175)])
    body += circle(-2.54, 2.286, 0.254, "outline") + circle(2.54, -2.286, 0.254, "outline")
    pins = (pin(1, "~", PS, -5.08, 5.08, 0) + pin(2, "~", PS, -5.08, -5.08, 0)
            + pin(3, "~", PS, 5.08, 5.08, 180) + pin(4, "~", PS, 5.08, -5.08, 180))
    return symbol("FABRI_0514-00", "TR", "0514-00", "Pulse transformer 1:1, windings 1-2 and 3-4, pins 1 and 4 like ends",
                  "umacore:L_Radial_L9.1mm_W9.1mm_Px6.35mm_Py6.35mm_Pulse_4-pin_board", body, pins,
                  pin_names=False, ref_at=(0, 6.35), val_at=(0, -6.858))


def link(name, ref, desc, footprint, closed):
    """Two pins with a bridge (closed) or an open contact."""
    bar = poly([(-1.524, 0), (1.524, 0)]) if closed else poly([(-1.524, 1.27), (1.524, 1.27)])
    return symbol(name, ref, name, desc, footprint, circle(-2.032, 0, 0.508) + circle(2.032, 0, 0.508) + bar,
                  pin(1, "1", PS, -5.08, 0, 0) + pin(2, "2", PS, 5.08, 0, 180),
                  pin_names=False, ref_at=(0, 2.54), val_at=(0, -2.54))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "umacore.kicad_sym"
    parts = ['(kicad_symbol_lib\n\t(version 20241209)\n\t(generator "umacore")\n\t(generator_version "1.0")\n']
    for name, (desc, fp, left, right) in TYPES.items():
        parts.append(block(name, desc, fp, left, right))
    # two-terminal parts, horizontal, pin 1 left
    parts.append(symbol("R", "R", "R", "Resistor", "", rect(-2.54, 0.889, 2.54, -0.889, "none"),
                        pin(1, "~", PS, -5.08, 0, 0) + pin(2, "~", PS, 5.08, 0, 180),
                        pin_names=False, ref_at=(0, 2.032), val_at=(0, -2.032)))
    parts.append(symbol("C", "C", "C", "Capacitor", "",
                        poly([(-0.508, 1.524), (-0.508, -1.524)]) + poly([(0.508, 1.524), (0.508, -1.524)]),
                        pin(1, "~", PS, -3.81, 0, 0, 3.302) + pin(2, "~", PS, 3.81, 0, 180, 3.302),
                        pin_names=False, ref_at=(0, 2.54), val_at=(0, -2.54)))
    # diode: pin 1 = cathode (right), pin 2 = anode (left)
    parts.append(symbol("D", "CR", "D", "Diode, pin 1 cathode", "",
                        poly([(-1.27, 1.27), (-1.27, -1.27), (1.27, 0), (-1.27, 1.27)], "outline")
                        + poly([(1.27, 1.27), (1.27, -1.27)]),
                        pin(2, "A", PS, -3.81, 0, 0) + pin(1, "K", PS, 3.81, 0, 180),
                        pin_names=False, ref_at=(0, 2.54), val_at=(0, -2.54)))
    # board-to-board contact: pin on the right (left row) or on the left (right row)
    for nm, x, ang in (("CONTACT_L", 2.54, 180), ("CONTACT_R", -2.54, 0)):
        circ = (f'\t\t\t(circle\n\t\t\t\t(center 0 0)\n\t\t\t\t(radius 0.635)\n'
                f'\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n'
                f'\t\t\t\t(fill\n\t\t\t\t\t(type none)\n\t\t\t\t)\n\t\t\t)\n')
        parts.append(symbol(nm, "A", "contact", "Board-to-board spring contact", "", circ,
                            pin(1, "~", PS, x, 0, ang, 1.905), pin_names=False, pin_numbers=False,
                            ref_at=(-x, 0), val_at=(0, -1.905)))
    parts.append(pulse_transformer())
    # diode arrays of the core board matrices
    parts.append(diode_array("K"))
    parts.append(diode_array("A"))
    # core board
    parts.append(resistor_array(4))
    parts.append(resistor_array(8))
    parts.append(pnp("2N1132", "PNP transistor, TO-39; pinout from the data sheet of the sister type 2N1131",
                     "Package_TO_SOT_THT:TO-39-3", e=1, b=2, c=3))
    parts.append(pnp("2N4919", "PNP power transistor, TO-126, collector on the tab",
                     "umacore:TO-126-3_Horizontal_TabDown_14mm", e=1, b=3, c=2))
    coil = "".join(arc((x, 0), (x + 0.635, 0.635), (x + 1.27, 0)) for x in (-2.54, -1.27, 0, 1.27))
    parts.append(symbol("L", "L", "L", "Inductor", "", coil,
                        pin(1, "~", PS, -5.08, 0, 0) + pin(2, "~", PS, 5.08, 0, 180),
                        pin_names=False, ref_at=(0, 2.032), val_at=(0, -2.032)))
    parts.append(symbol("RT", "RT", "RT", "Thermistor", "", rect(-2.54, 0.889, 2.54, -0.889, "none")
                        + poly([(-2.794, -1.524), (-1.778, -1.524), (1.778, 1.524)]),
                        pin(1, "~", PS, -5.08, 0, 0) + pin(2, "~", PS, 5.08, 0, 180),
                        pin_names=False, ref_at=(0, 2.794), val_at=(0, -2.794)))
    # polarised capacitor: pin 1 = plus
    parts.append(symbol("CP", "C", "CP", "Polarised capacitor, pin 1 plus",
                        "umacore:CP_Axial_L18.0mm_D6.5mm_P23.30mm_Horizontal",
                        poly([(-0.508, 1.524), (-0.508, -1.524)])
                        + arc((0.889, 1.524), (0.508, 0), (0.889, -1.524))
                        + poly([(-1.905, -1.016), (-1.143, -1.016)]) + poly([(-1.524, -0.635), (-1.524, -1.397)]),
                        pin(1, "+", PS, -3.81, 0, 0, 3.302) + pin(2, "-", PS, 3.81, 0, 180, 3.302),
                        pin_names=False, ref_at=(0, 2.54), val_at=(0, -2.54)))
    parts.append(link("JP_VIA_CLOSED", "J", "Via jumper, plating intact: pad 1 (front) and pad 2 (back) connected",
                      "umacore:JP_VIA", True))
    parts.append(link("JP_VIA_OPEN", "J", "Via jumper, plating drilled out: pad 1 (front) and pad 2 (back) separate",
                      "umacore:JP_VIA", False))
    parts.append(link("WIRE_LINK", "CL-", "Wire link", "umacore:jp_8mm", True))
    parts.append(symbol("PAD", "W", "PAD", "Solder pad for a wire end of the core plane",
                        "Connector_Wire:SolderWirePad_1x01_SMD_1x2mm", rect(-0.635, 0.635, 0.635, -0.635, "none"),
                        pin(1, "~", PS, 2.54, 0, 180, 1.905), pin_names=False, pin_numbers=False,
                        ref_at=(-3.81, 0), val_at=(0, -1.905)))
    parts.append(block("CARD_EDGE_96", "Card edge 2x48: odd pins on the back, even pins on the front",
                       "umacore:con-edge-96", [(i, "~", PS) for i in range(1, 97, 2)],
                       [(i, "~", PS) for i in range(2, 97, 2)], ref="P"))
    # parts split into units
    parts += [sn75325_units(), sn7450_units(), sn7524_units(), sn75453_units(), resistor_array_units(4), resistor_array_units(8), card_edge_units()]
    parts.append(")\n")
    with open(out, "w", encoding="utf-8") as f:
        f.write("".join(parts))
    print(f"written: {out} ({len(parts) - 2} symbols)")


if __name__ == "__main__":
    main()
