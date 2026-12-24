#!/usr/bin/env python3
"""
make_symbols.py - write umacore.kicad_sym, the symbol library for the UMACORE schematics.

Functional block symbols: every pin visible, inputs left, outputs right,
supply pins at the bottom of the left side (no hidden power pins, so nothing
is connected that is not on the board).

Pin functions: SN75325 from the TI Memory Interface Data Book 1977, p. 198;
TTL parts from the standard TI pinouts (cross-checked against the supply nets
of the traced board).

Usage: python3 make_symbols.py [out.kicad_sym]

Written with Claude (Anthropic).
"""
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


def pin(num, name, typ, x, y, ang, length=P):
    hide = "\n\t\t\t\t(hide yes)" if typ == NC and False else ""
    return (f'\t\t\t(pin {typ} line\n\t\t\t\t(at {fmt(x)} {fmt(y)} {ang})\n\t\t\t\t(length {fmt(length)}){hide}\n'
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


def block(name, desc, fp, left, right):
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
    return symbol(name, "IC", name, desc, fp, body, pins,
                  ref_at=(-half, top + P + 1.27), val_at=(-half, bot - P - 1.27))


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
    # diode arrays of the core board matrices
    parts.append(diode_array("K"))
    parts.append(diode_array("A"))
    parts.append(")\n")
    with open(out, "w", encoding="utf-8") as f:
        f.write("".join(parts))
    print(f"written: {out} ({len(TYPES) + 7} symbols)")


if __name__ == "__main__":
    main()
