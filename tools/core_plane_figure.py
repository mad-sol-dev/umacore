#!/usr/bin/env python3
"""core_plane_figure.py - figures of Claude's model of the core plane (core board).

Writes two SVG files:
  core_plane_model.svg    the plane: 5 strip pairs x 2 halves = 10 fields, one example
                          wire of each kind (black X, copper Y, I, S)
  core_plane_details.svg  right edge (rows to round pads and fingers), the chandelier on
                          the solder side, the narrow gap inside a strip pair

Usage: python3 core_plane_figure.py ../docs
Schematic, not to scale. The wire paths are Claude's reading of the maintainer's photos
(assumed, see docs/core_plane.md, "Model of the plane"); this script draws them, it does
not check them. Written by Claude.
"""
import os
import sys

BLACK, COPPER, INHIBIT, SENSE = "#2c2c2a", "#d85a30", "#ba7517", "#1d9e75"
FIELD, FIELD_LINE, PART, TEXT = "#f1efe8", "#888780", "#d3d1c7", "#444441"


def svg(width, height, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" font-family="sans-serif" font-size="12" fill="{TEXT}">\n'
            f'<title>{title}</title>\n'
            f'<rect width="{width}" height="{height}" fill="#ffffff"/>\n{body}</svg>\n')


def text(x, y, s, anchor="middle", size=12, weight="normal"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{weight}" dominant-baseline="central">{s}</text>\n')


def rect(x, y, w, h, fill=FIELD, stroke=FIELD_LINE, sw=0.6, rx=2):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>\n'


def path(d, color, sw=1.5, dash=None, opacity=1):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linejoin="round" opacity="{opacity}"{extra}/>\n')


def model():
    b = ""
    pair_x = [156 + 82 * p for p in range(5)]          # left edge of each strip pair
    top, bar_top, bar_bot, bot = 130, 263, 283, 416     # upper half, bar, lower half
    for x0 in pair_x:
        for dx in (0, 38):                               # two strips of 16 cores per pair
            b += rect(x0 + dx, top, 32, bar_top - top)
            b += rect(x0 + dx, bar_bot, 32, bot - bar_bot)
    b += rect(150, bar_top + 2, 406, bar_bot - bar_top - 4, PART)                # bar between halves
    b += rect(150, 120, 406, 6, PART, rx=1)                                       # top comb
    b += rect(150, 420, 324, 6, PART, rx=1)                                       # bottom comb, not under pair 5
    b += rect(138, 126, 6, 294, PART, rx=1)                                       # inner left comb
    b += rect(102, 126, 4, 294, PART, rx=1)                                       # outer left comb
    b += f'<polygon points="136,130 127,273 136,416" fill="{COPPER}" opacity="0.35"/>\n'  # copper bundle
    ys = [134 + 9 * i for i in range(32)]
    b += path("".join(f"M56 {y}H98" for y in ys), FIELD_LINE, 1)                  # CL-X00 fingers WL1-32
    b += path("".join(f"M592 {y}H630" for y in ys), FIELD_LINE, 1)                # CL-Y00 fingers WR1-32
    for i in range(16):                                                            # round pads WV1-16
        b += f'<circle cx="572" cy="{130 + 18 * i}" r="3" fill="none" stroke="{FIELD_LINE}"/>\n'
    for i in range(8):                                                             # collector pads WB1-8
        b += f'<rect x="{488 + 8 * i}" y="440" width="5" height="10" fill="{FIELD_LINE}"/>\n'
    b += path("M124 118L98 170M124 118L98 250M124 118L98 404", BLACK, 0.8, opacity=0.35)
    # one X line: up pair 5, over the top comb, down pair 4, ... up pair 1, out top left to a WL end
    b += path("M538 440L538 123L458 123L458 423L376 423L376 123L294 123L294 423L212 423L212 116"
              "L118 116L118 332L98 332", BLACK, 1.6)
    # one Y line: finger, upper row to the left, down the bundle, mirrored lower row back to WV16
    b += path("M592 143L584 139L133 139L133 407L566 407L570 403", COPPER, 1.8)
    # S winding of the upper field of pair 1 (rows change in the narrow gap)
    b += path("M231 104L231 206L194 206L188 216L156 216Q151 211 156 206L188 206L194 216L226 216"
              "Q232 224 226 232L194 232L188 242L156 242Q151 237 156 232L188 232L194 242L226 242"
              "L235 242L235 104", SENSE, 1.4)
    # I winding of the lower field of pair 1
    b += path("M146 104L146 292L226 292Q232 297 226 302L156 302Q151 307 156 312L226 312Q232 317 226 322"
              "L156 322Q151 327 156 332L226 332Q232 337 226 342L156 342Q151 347 156 352L226 352"
              "Q232 357 226 362L149 362L149 104", INHIBIT, 1.4, dash="4 3")
    for i, x0 in enumerate(pair_x):
        b += text(x0 + 30, 175, f"Bit {9 - 2 * i}")
        b += text(x0 + 30, 380, f"Bit {8 - 2 * i}")
    for x, s in [(77, "CL-X00"), (140, "I9 I8"), (232, "S9–S6"), (314, "I7–I4"),
                 (396, "S5–S2"), (478, "I3–I0"), (560, "S1 S0"), (612, "CL-Y00")]:
        b += text(x, 96, s)
    for x, s in [(77, "WL"), (572, "WV"), (612, "WR")]:
        b += text(x, 112, s)
    for x, s in [(210, "A44–A51"), (380, "A52–A59"), (518, "WB1–8"), (612, "A60–A67")]:
        b += text(x, 466, s)
    for i, (color, dash, label) in enumerate([(BLACK, None, "X drive, black"), (COPPER, None, "Y drive, copper"),
                                              (INHIBIT, "4 3", "I winding, copper"), (SENSE, None, "S winding, green")]):
        x = 44 + 156 * i
        b += path(f"M{x} 500H{x + 26}", color, 1.6, dash)
        b += text(x + 32, 500, label, anchor="start")
    b += text(340, 30, "Core plane, component side, KiCad view (model, assumed)", size=14, weight="bold")
    b += text(340, 52, "pairs 1–5 from the left; one example wire of each kind")
    return svg(680, 530, b, "Model of the core plane")


def details():
    b = ""
    b += text(130, 36, "Right edge", size=14, weight="bold")
    b += text(340, 36, "Chandelier, solder side", size=14, weight="bold")
    b += text(560, 36, "Narrow gap in a pair", size=14, weight="bold")
    # right edge: per four rows two to a round pad, two to two fingers
    b += rect(40, 60, 20, 176)
    for d in ["M60 70Q110 70 146 80", "M60 92Q110 92 146 82", "M60 114H180", "M60 136H180",
              "M60 158Q110 158 146 168", "M60 180Q110 180 146 170", "M60 202H180", "M60 224H180"]:
        b += path(d, COPPER, 1.4)
    for y in (81, 169):
        b += f'<circle cx="150" cy="{y}" r="4" fill="none" stroke="{FIELD_LINE}"/>\n'
    for y in (114, 136, 202, 224):
        b += path(f"M182 {y}H214", FIELD_LINE, 3)
    b += text(50, 256, "rows 1–8")
    b += text(150, 256, "WV1, WV2")
    b += text(198, 274, "WR1–WR4")
    # chandelier: WV k joined with WV 17-k at one via each
    for i in range(16):
        y = 62 + 12 * i
        b += path(f"M262 {y}H276", FIELD_LINE, 4)
    for k in range(8):
        y1, y2, xv = 62 + 12 * k, 242 - 12 * k, 404 - 16 * k
        b += path(f"M276 {y1}L{xv} 152L276 {y2}", TEXT, 1)
        b += f'<circle cx="{xv}" cy="152" r="3" fill="{TEXT}"/>\n'
    b += text(269, 50, "WV1")
    b += text(269, 256, "WV16")
    b += text(360, 274, "8 vias, one contact each (A59 … A52)")
    # narrow gap: drive and I straight, S changes rows
    b += rect(470, 60, 50, 176)
    b += rect(590, 60, 50, 176)
    for y in (84, 114, 166, 196):
        b += path(f"M470 {y}H640", COPPER, 1.4)
        b += path(f"M470 {y + 6}H640", INHIBIT, 1.2, dash="4 3")
    for y1, y2 in ((78, 108), (160, 190)):
        b += path(f"M470 {y1}H520L590 {y2}H640", SENSE, 1.3)
        b += path(f"M470 {y2}H520L590 {y1}H640", SENSE, 1.3)
    b += text(495, 256, "strip A")
    b += text(615, 256, "strip B")
    return svg(680, 300, b, "Details of the core plane wiring")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for name, content in (("core_plane_model.svg", model()), ("core_plane_details.svg", details())):
        with open(os.path.join(out, name), "w") as f:
            f.write(content)
        print("wrote", os.path.join(out, name))


if __name__ == "__main__":
    main()
