#!/usr/bin/env python3
"""
net_highlight.py - copper geometry per net of both KiCad boards, for the page "Nets on the copper"
(docs/module_nets.html) and for a poster.

Reads the .kicad_pcb files directly (parser shared with board_nets.py, no KiCad installation
needed) and writes into docs/net_highlight/:

  driver_board.js     board geometry as SVG path data grouped by net, in board millimetres
  core_board.js       (tracks, arcs, vias, pads with their drill holes, zone fills, copper
                      polygons) and the pad list of every net; loaded by the page with a
                      <script> tag, so the page also works when opened from disk
  signal_names.js     what docs/data/signal_names.csv says about each name (card edge, job)
  core_board_edge.jpg the solder side of the card edge P1 alone: its contacts lie exactly behind those of
                      the component side, so the page shows them once more, folded up over the edge
  <board>_<side>.jpg  the backgrounds, taken from the reference images the maintainer keeps on the
                      user layers of the boards, so picture and copper line up as in KiCad;
                      driver_board_parts.jpg comes from tools/align_photo.py instead

Usage:
    python3 tools/net_highlight.py                      both boards
    python3 tools/net_highlight.py kicad/driver_board/driver_board.kicad_pcb        one of them
    python3 tools/net_highlight.py --stills             also the still images (list STILLS)
    python3 tools/net_highlight.py kicad/driver_board/driver_board.kicad_pcb \\
        --poster _local/driver_board_poster.svg --hires stitched/driver_board_backlit_rectified.jpg --pdf

Re-run after every change to a board (save it in pcbnew first; the file on disk is read).
Positions are read from the file every time, so moving a board and its reference image in
KiCad needs no change here.

Another background: put the new picture on a user layer in KiCad, align it there, and name the
layer in BOARDS below (or exchange the picture on the same layer). Nothing else changes.

Alignment: the image is placed as KiCad places it: centre at (at x y), size =
pixels / ppi * 25.4 mm * scale, ppi from the PNG pHYs chunk or 300 if there is none (KiCad's
default). --hires takes a larger photo of the same board (any of the 8 rotations/mirrorings),
finds the orientation that matches the embedded image and puts it on the same rectangle.

Stills: --stills renders the images in STILLS below from the page itself (?still=1, with the
page's default slider values, nothing moving) in headless Chromium.

Which nets of the two boards belong together is worked out by the page from the contacts A1-A73.

Model signals: docs/net_highlight/signal_pins.json maps the signals of the function model
(simulation/interactive_model.html) to pins such as "IC31.6" (driver board) or "C:IC6.15" (core board);
this script looks up the net of each pin and writes the result into the .js file of its board. Pins
rather than net names, so that a net renamed in KiCad does not break the mapping.

Written by Claude (Anthropic).
"""
import argparse
import base64
import csv
import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board_nets import (parse_sexpr, find, findall, xy, net_of, rotate,   # noqa: E402
                        expand_layers, natural_key, arc_points, Pad, Via, Track, ZoneFill)
import heapq   # noqa: E402

# The two boards.
# photos: key, text on the page, where the picture comes from, brightness on the page. It comes from
#   a user layer of the board (reference image), or is a file that tools/align_photo.py wrote, given
#   with its rectangle on the board (x, y, width, height in mm; x, y from the upper left corner of the outline).
#   The first one is the default. "solder" pictures are mirrored, so they lie under the copper as
#   seen from the component side.
# supply: supply nets, on the page they also glow and flow. Value: where
#   the current comes from (pins), and 'out' (flows away from them) or 'in' (returns to them).
#   No pins: the card edge P1 if the net reaches it, else the contacts A1-A73. Claude's choice,
#   assumed: on the driver board VCC_TIM is fed through R13 (from A31/A68), its contacts A35/A69 are
#   taken as outputs; GND returns to its contacts. On the core board VCC2 comes from the regulator
#   through J21, VEE_SENSE through L2 from A32.
BOARDS = {
    "core": dict(
        path="kicad/core_board/core_board.kicad_pcb", title="Core board",
        photos=[("parts", "component side", "User.3", 1.0),
                ("solder", "solder side", "User.1", 1.0)],
        supply={"GND": (None, "in"), "+5V": (None, "out"), "VIN_HIGH": (None, "out"),
                "VIN_HIGH_A68": (None, "out"), "VCC2": (["J21.2"], "out"), "VCC_TIM": (None, "out"),
                "VCC_TIM_A69": (None, "out"), "VEE": (None, "out"), "VEE_SENSE": (["L2.1"], "out")}),
    "driver": dict(
        path="kicad/driver_board/driver_board.kicad_pcb", title="Driver board",
        photos=[("parts", "component side", ("driver_board_parts.jpg", [-0.8915, -0.9374, 154.0, 154.0]), 0.8),
                ("backlit", "light from behind", "User.2", 0.5),
                ("solder", "solder side", "User.1", 1.0)],
        supply={"GND": (None, "in"), "+5V": (None, "out"), "VCC2": (None, "out"),
                "VCC_TIM": (["R13.2"], "out"), "VIN_HIGH": (None, "out")}),
}

# Still images rendered by --stills into docs/net_highlight/: file name, width in pixels, board
# (core, driver, both), lit net (None: none), further options of the page.
STILLS = [
    # start page: a line switch of the driver board and its wire to the core plane (choice of the maintainer)
    ("both_boards_x_line3.jpg", 1600, "both", "X_LINE3", dict(cu=25, photo=130, sup=0, glow=80)),
    ("driver_board_copper.jpg", 2400, "driver", None, dict(side="backlit", photo=175, cu=48)),        # driver board page, full size
    ("driver_board_copper_small.jpg", 1040, "driver", None, dict(side="backlit", photo=175, cu=48)),  # the same, shown at 520 px
    ("core_board_copper_small.jpg", 1040, "core", None, {}),                        # core board page, shown at 520 px
]

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PAGE = os.path.join(REPO, "docs", "module_nets.html")


def f2(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def P(p):
    return f"{f2(p[0])} {f2(p[1])}"


# ---------------------------------------------------------------- shapes as SVG path data
def circle_d(c, r):
    x, y = c
    return f"M{f2(x - r)} {f2(y)}a{f2(r)} {f2(r)} 0 1 0 {f2(2 * r)} 0a{f2(r)} {f2(r)} 0 1 0 {f2(-2 * r)} 0Z"


def arc_d(s, m, e):
    """SVG arc command from start/mid/end (KiCad arc); None if the points are collinear."""
    (x1, y1), (x2, y2), (x3, y3) = s, m, e
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return None
    ux = ((x1**2 + y1**2) * (y2 - y3) + (x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x1**2 + y1**2) * (x3 - x2) + (x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    r = math.hypot(x1 - ux, y1 - uy)
    a1, a2, a3 = (math.atan2(y - uy, x - ux) for x, y in (s, m, e))
    ccw = lambda a, b: (b - a) % (2 * math.pi)   # noqa: E731  (increasing angle, y down)
    span = ccw(a1, a3)
    if ccw(a1, a2) > span:
        span -= 2 * math.pi
    large = 1 if abs(span) > math.pi else 0
    sweep = 1 if span > 0 else 0
    return f"A{f2(r)} {f2(r)} 0 {large} {sweep} {P(e)}", r, (ux, uy), a1, span


def local_outline(shape, w, h, rr):
    """Pad outline in pad coordinates as a list of path commands with points:
    ('M', p) ('L', p) ('A', r, large, sweep, p) ('Z',)."""
    hw, hh = w / 2, h / 2
    if shape == "circle":
        r = hw
        return [("M", (-r, 0)), ("A", r, 1, 0, (r, 0)), ("A", r, 1, 0, (-r, 0)), ("Z",)]
    if shape == "oval":
        r = min(hw, hh)
        if hw >= hh:
            a = hw - r
            return [("M", (-a, -r)), ("L", (a, -r)), ("A", r, 0, 1, (a, r)), ("L", (-a, r)),
                    ("A", r, 0, 1, (-a, -r)), ("Z",)]
        a = hh - r
        return [("M", (r, -a)), ("L", (r, a)), ("A", r, 0, 1, (-r, a)), ("L", (-r, -a)),
                ("A", r, 0, 1, (r, -a)), ("Z",)]
    r = rr * min(w, h) if shape == "roundrect" else 0.0
    if r <= 1e-6:
        return [("M", (-hw, -hh)), ("L", (hw, -hh)), ("L", (hw, hh)), ("L", (-hw, hh)), ("Z",)]
    return [("M", (-hw + r, -hh)), ("L", (hw - r, -hh)), ("A", r, 0, 1, (hw, -hh + r)),
            ("L", (hw, hh - r)), ("A", r, 0, 1, (hw - r, hh)), ("L", (-hw + r, hh)),
            ("A", r, 0, 1, (-hw, hh - r)), ("L", (-hw, -hh + r)), ("A", r, 0, 1, (-hw + r, -hh)), ("Z",)]


def outline_d(cmds, c, ang):
    out = []
    for cmd in cmds:
        if cmd[0] == "Z":
            out.append("Z")
            continue
        p = cmd[-1]
        q = rotate(p[0], p[1], ang)
        q = (c[0] + q[0], c[1] + q[1])
        if cmd[0] == "A":
            out.append(f"A{f2(cmd[1])} {f2(cmd[1])} 0 {cmd[2]} {cmd[3]} {P(q)}")
        else:
            out.append(f"{cmd[0]}{P(q)}")
    return "".join(out)


def pts_d(pts_node):
    """Path data of a (pts (xy ..) (arc ..)) list, closed."""
    out, first = [], True
    for p in pts_node[1:]:
        if not isinstance(p, list):
            continue
        if p[0] == "xy":
            out.append(("M" if first else "L") + P(xy(p)))
            first = False
        elif p[0] == "arc":
            s, m, e = xy(find(p, "start")), xy(find(p, "mid")), xy(find(p, "end"))
            out.append(("M" if first else "L") + P(s))
            first = False
            a = arc_d(s, m, e)
            out.append(a[0] if a else "L" + P(e))
    return "".join(out) + "Z" if out else ""


# ---------------------------------------------------------------- board
def board_image(root, layer):
    for im in findall(root, "image"):
        if find(im, "layer")[1] != layer:
            continue
        cx, cy = xy(find(im, "at"))
        sc = find(im, "scale")
        scale = float(sc[1]) if sc else 1.0
        png = base64.b64decode("".join(s for s in find(im, "data")[1:] if isinstance(s, str)))
        w, h = struct.unpack(">II", png[16:24])
        ppi = 300.0
        i = png.find(b"pHYs")
        if 0 < i < 4096:
            px, _py, unit = struct.unpack(">IIB", png[i + 4:i + 13])
            if unit == 1 and px:
                ppi = px * 0.0254
        mm = 25.4 / ppi * scale
        return dict(png=png, px=(w, h), x=cx - w * mm / 2, y=cy - h * mm / 2, w=w * mm, h=h * mm, ppi=ppi, scale=scale)
    raise SystemExit(f"no image on layer {layer} in the board file")


def bare(name):
    """Net name without KiCad's leading "/" of a local label."""
    return name[1:] if name.startswith("/") and not name.startswith("/Net-(") else name


def board_view(nets, outline, m=1.0):
    """Outline and all pads (the tongue of the card edge lies outside the drawn outline), plus a margin."""
    bbs = [e["bb"] for e in nets.values()] + ([outline] if outline else [])
    x0, y0 = min(b[0] for b in bbs) - m, min(b[1] for b in bbs) - m
    return [round(v, 3) for v in (x0, y0, max(b[2] for b in bbs) + m - x0, max(b[3] for b in bbs) + m - y0)]


def web_photo(img, view, max_px, keep):
    """The part of a reference image inside `view`, clipped to the image, as RGB; and where it lies.
    Outside the rectangles `keep` (the board) the scanner background is painted dark."""
    from PIL import Image, ImageChops
    ref = Image.open(io.BytesIO(img["png"])).convert("RGBA")
    k = ref.width / img["w"]
    x0, y0 = max(view[0], img["x"]), max(view[1], img["y"])
    x1, y1 = min(view[0] + view[2], img["x"] + img["w"]), min(view[1] + view[3], img["y"] + img["h"])
    px = [round((x0 - img["x"]) * k), round((y0 - img["y"]) * k), round((x1 - img["x"]) * k), round((y1 - img["y"]) * k)]
    cut = ref.crop(px)
    mask = Image.new("L", cut.size, 0)
    for a0, b0, a1, b1 in keep:
        mask.paste(255, tuple(round(v) for v in ((a0 - img["x"]) * k - px[0], (b0 - img["y"]) * k - px[1],
                                                 (a1 - img["x"]) * k - px[0], (b1 - img["y"]) * k - px[1])))
    cut.putalpha(ImageChops.multiply(cut.getchannel("A"), mask))
    im = Image.new("RGBA", cut.size, (12, 13, 14, 255))
    im.alpha_composite(cut)
    if im.width > max_px:
        im = im.resize((max_px, round(im.height * max_px / im.width)), Image.LANCZOS)
    rect = [img["x"] + px[0] / k, img["y"] + px[1] / k, (px[2] - px[0]) / k, (px[3] - px[1]) / k]
    return im.convert("RGB"), [round(v, 3) for v in rect]


def load(path):
    with open(path, "rb") as f:
        root = parse_sexpr(f.read())
    copper = [lay[1] for lay in find(root, "layers")[1:]
              if isinstance(lay, list) and len(lay) >= 3 and lay[1].endswith(".Cu")]

    nets = defaultdict(lambda: dict(t=defaultdict(list), z=defaultdict(list), pad=[], edge=[], via=[], hole=[],
                                    pads=[], len=0.0, layers=set(), bb=[1e9, 1e9, -1e9, -1e9],
                                    raw=dict(tracks=[], pads=[], vias=[], zones=[])))

    def grow(n, x0, y0, x1, y1):
        b = nets[n]["bb"]
        b[0], b[1], b[2], b[3] = min(b[0], x0), min(b[1], y0), max(b[2], x1), max(b[3], y1)

    pinnet = {}
    for fp in findall(root, "footprint"):
        fx, fy, *frot = [float(v) for v in find(fp, "at")[1:]]
        frot = frot[0] if frot else 0.0
        props = {p[1]: p[2] for p in findall(fp, "property") if len(p) >= 3}
        ref = props.get("Reference", "?")
        if re.match(r"G\d", ref):               # logos and marks in the copper belong to no net
            continue
        for pd in findall(fp, "pad"):
            num, shape = pd[1], pd[3]
            layers = expand_layers(find(pd, "layers")[1:], copper)
            if not layers:
                continue
            at = [float(v) for v in find(pd, "at")[1:]]
            ox, oy = rotate(at[0], at[1], frot)
            c = (fx + ox, fy + oy)
            ang = at[2] if len(at) > 2 else 0.0
            w, h = xy(find(pd, "size"))
            rr = find(pd, "roundrect_rratio")
            d = outline_d(local_outline(shape, w, h, float(rr[1]) if rr else 0.25), c, ang)
            dr = find(pd, "drill")
            if dr and len(dr) > 1:
                vals = [v for v in dr[1:] if isinstance(v, str) and v != "oval"]
                if vals:
                    dw = float(vals[0])
                    dh = float(vals[1]) if len(vals) > 1 else dw
                    off = find(dr, "offset")
                    oc = rotate(*(xy(off) if off else (0.0, 0.0)), ang)
                    hc = (c[0] + oc[0], c[1] + oc[1])
                    hole = "oval" if dr[1] == "oval" and abs(dw - dh) > 1e-6 else "circle"
                    # the hole goes into its own path; the page and the poster cut all holes out of
                    # the copper with one mask (pads stay solid: two pads on one spot, as on the
                    # edge contacts, would cancel out with an even-odd hole in the same path)
                    nets[net_of(pd)]["hole"].append(outline_d(local_outline(hole, dw, dh, 0), hc, ang))
            n = net_of(pd)
            # contacts of the card edge on the solder side: drawn apart, see core_board_edge.jpg
            nets[n]["edge" if ref == "P1" and layers == {"B.Cu"} else "pad"].append(d)
            nets[n]["pads"].append(f"{ref}.{num}")
            nets[n]["raw"]["pads"].append(Pad(ref, "", "", num, shape, c[0], c[1], ang, w, h, layers, n))
            nets[n]["layers"].update(layers)
            pinnet[f"{ref}.{num}"] = n
            r = math.hypot(w, h) / 2
            grow(n, c[0] - r, c[1] - r, c[0] + r, c[1] + r)

    for s in findall(root, "segment"):
        a, b = xy(find(s, "start")), xy(find(s, "end"))
        w, lay, n = float(find(s, "width")[1]), find(s, "layer")[1], net_of(s)
        if not n:                               # drawn marks; board_nets.py reports loose tracks
            continue
        nets[n]["t"][(lay, w)].append(f"M{P(a)}L{P(b)}")
        nets[n]["raw"]["tracks"].append(("seg", a, None, b, w, lay))
        nets[n]["len"] += math.hypot(b[0] - a[0], b[1] - a[1])
        nets[n]["layers"].add(lay)
        grow(n, min(a[0], b[0]) - w, min(a[1], b[1]) - w, max(a[0], b[0]) + w, max(a[1], b[1]) + w)
    for s in findall(root, "arc"):
        a, m, b = xy(find(s, "start")), xy(find(s, "mid")), xy(find(s, "end"))
        w, lay, n = float(find(s, "width")[1]), find(s, "layer")[1], net_of(s)
        ad = arc_d(a, m, b)
        nets[n]["t"][(lay, w)].append(f"M{P(a)}" + (ad[0] if ad else f"L{P(b)}"))
        nets[n]["raw"]["tracks"].append(("arc", a, m, b, w, lay) if ad else ("seg", a, None, b, w, lay))
        nets[n]["len"] += abs(ad[4]) * ad[1] if ad else math.hypot(b[0] - a[0], b[1] - a[1])
        nets[n]["layers"].add(lay)
        xs, ys = (a[0], m[0], b[0]), (a[1], m[1], b[1])
        grow(n, min(xs) - w, min(ys) - w, max(xs) + w, max(ys) + w)
    for v in findall(root, "via"):
        c, size, n = xy(find(v, "at")), float(find(v, "size")[1]), net_of(v)
        drl = find(v, "drill")
        d = circle_d(c, size / 2)
        nets[n]["via"].append(d)
        if drl:
            nets[n]["hole"].append(circle_d(c, float(drl[1]) / 2))
        nets[n]["raw"]["vias"].append(Via(c, size, set(copper), n))
        grow(n, c[0] - size / 2, c[1] - size / 2, c[0] + size / 2, c[1] + size / 2)
    for z in findall(root, "zone"):
        n = net_of(z)
        for fpoly in findall(z, "filled_polygon"):
            lay = find(fpoly, "layer")[1]
            pts = find(fpoly, "pts")
            nets[n]["z"][lay].append(pts_d(pts))
            nets[n]["layers"].add(lay)
            q = [xy(p) for p in pts[1:] if isinstance(p, list) and p[0] == "xy"]
            nets[n]["raw"]["zones"].append(ZoneFill(q, lay, n))
            grow(n, min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q))
    for g in findall(root, "gr_poly"):
        lay = find(g, "layer")[1]
        if lay not in copper:
            continue
        n = net_of(g)
        pts = find(g, "pts")
        nets[n]["z"][lay].append(pts_d(pts))
        nets[n]["layers"].add(lay)
        q = [xy(p) for p in pts[1:] if isinstance(p, list) and p[0] == "xy"]
        if q:
            grow(n, min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q))

    edge = []
    for g in findall(root, "gr_line") + findall(root, "gr_rect"):
        if find(g, "layer")[1] == "Edge.Cuts":
            edge += [xy(find(g, "start")), xy(find(g, "end"))]
    outline = [min(p[0] for p in edge), min(p[1] for p in edge), max(p[0] for p in edge), max(p[1] for p in edge)] if edge else None
    return root, copper, nets, pinnet, outline


def label(name, pads):
    """Readable label for KiCad's automatic net names."""
    import re
    m = re.fullmatch(r"/?Net-\((.+)-Pad(\w+?)(_cut)?\)", name)
    if m:
        return f"unnamed net at {m.group(1)} pin {m.group(2)}" + (" (cut part)" if m.group(3) else "")
    if name.startswith("unconnected-"):
        return "unconnected pad"
    return name or "no net"


def supply_flow(raw, sources):
    """Every track of a net oriented away from the source pins, with its copper distance from them.
    Returns [[width, path d, distance at path start, layer], ...]; tracks not reached are left out."""
    tr = []
    for kind, a, m, b, w, lay in raw["tracks"]:
        pts = arc_points(a, m, b, 12) if kind == "arc" else [a, b]
        L = sum(math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]) for i in range(1, len(pts)))
        tr.append((kind, a, m, b, w, lay, Track(pts, w, lay, ""), L))
    hubs = [("p", x) for x in raw["pads"]] + [("v", x) for x in raw["vias"]] + [("z", x) for x in raw["zones"]]
    adj = defaultdict(list)

    def link(u, v, d):
        d = max(0.0, d)       # rounding can give -1e-16, and the search below would never end
        adj[u].append((v, d))
        adj[v].append((u, d))
    for i, t in enumerate(tr):
        link((i, 0), (i, 1), t[7])
        trk = t[6]
        for e, p in enumerate((t[1], t[3])):
            for k, (kind, h) in enumerate(hubs):
                if h.on(t[5]) and h.hit(p, 0.05):
                    link((i, e), ("h", k), 0.0 if kind == "z" else math.hypot(p[0] - h.c[0], p[1] - h.c[1]))
            for j, u in enumerate(tr):
                if j == i or u[5] != t[5] or not u[6].hit(p, 0.05):
                    continue
                # position of p along track j
                pts, best, acc = u[6].pts, (1e9, 0.0), 0.0
                for q in range(1, len(pts)):
                    (x0, y0), (x1, y1) = pts[q - 1], pts[q]
                    sl = math.hypot(x1 - x0, y1 - y0)
                    f = 0.0 if sl == 0 else max(0.0, min(1.0, ((p[0] - x0) * (x1 - x0) + (p[1] - y0) * (y1 - y0)) / sl**2))
                    dd = math.hypot(p[0] - x0 - f * (x1 - x0), p[1] - y0 - f * (y1 - y0))
                    if dd < best[0]:
                        best = (dd, acc + f * sl)
                    acc += sl
                link((i, e), (j, 0), best[1])
                link((i, e), (j, 1), u[7] - best[1])
    for k, (kind, h) in enumerate(hubs):     # pads on a zone fill
        if kind == "p":
            for z, (kz, zf) in enumerate(hubs):
                if kz == "z" and h.on(zf.layer) and zf.hit(h.c):
                    link(("h", k), ("h", z), 0.0)
    dist, pq = {}, []
    for k, (kind, h) in enumerate(hubs):
        if kind == "p" and f"{h.ref}.{h.num}" in sources:
            dist[("h", k)] = 0.0
            pq.append((0.0, len(pq), ("h", k)))
    heapq.heapify(pq)
    while pq:
        d, _, u = heapq.heappop(pq)
        if d > dist.get(u, 1e18):
            continue
        for v, w in adj[u]:
            if d + w < dist.get(v, 1e18):
                dist[v] = d + w
                heapq.heappush(pq, (d + w, id(v), v))
    out = []
    for i, (kind, a, m, b, w, lay, _t, L) in enumerate(tr):
        d0, d1 = dist.get((i, 0)), dist.get((i, 1))
        if d0 is None and d1 is None:
            continue
        rev = d0 is None or (d1 is not None and d1 < d0)
        if rev:
            a, b = b, a
        base = d1 if rev else d0
        ad = arc_d(a, m, b) if kind == "arc" else None
        out.append([round(w, 3), f"M{P(a)}" + (ad[0] if ad else f"L{P(b)}"), round(base, 2), lay[0]])
    return out


def export_nets(nets, copper, pinnet, signals, supplies):
    order = sorted(nets, key=natural_key)
    idx = {n: i for i, n in enumerate(order)}
    out = []
    for n in order:
        e = nets[n]
        t = {}
        for (lay, w), ds in sorted(e["t"].items(), key=lambda kv: (kv[0][0], -kv[0][1])):
            t.setdefault(lay, []).append([round(w, 3), "".join(ds)])
        out.append(dict(
            n=bare(n), l=bare(label(n, e["pads"])),
            p=sorted(set(e["pads"]), key=natural_key),   # edge contacts: same number front and back
            L=[x for x in copper if x in e["layers"]],
            mm=round(e["len"], 1),
            t=t, z={k: "".join(v) for k, v in e["z"].items()},
            pad="".join(e["pad"]), via="".join(e["via"]), h="".join(e["hole"]),
            **({"eb": "".join(e["edge"])} if e["edge"] else {}),
            bb=[round(v, 2) for v in e["bb"]]))
    supply = []
    byname = {bare(n): n for n in nets}
    for name, (src, direction) in supplies.items():
        if name not in byname:
            print("supply net not on the board:", name)
            continue
        e = nets[byname[name]]
        src = src or [p for p in e["pads"] if p.startswith("P1.")] or [p for p in e["pads"] if re.match(r"A\d+\.", p)]
        flow = supply_flow(e["raw"], set(src))
        supply.append(dict(n=name, i=idx[byname[name]], dir=direction, src=sorted(set(src), key=natural_key), flow=flow))
        print(f"supply {name}: from {', '.join(sorted(set(src), key=natural_key))} ({direction}), "
              f"{len(flow)} of {len(e['raw']['tracks'])} tracks reached")
    sig_out, missing = {}, []
    for key, s in signals.items():
        ids = []
        for pin in s["pins"]:
            if pin in pinnet:
                if idx[pinnet[pin]] not in ids:
                    ids.append(idx[pinnet[pin]])
            else:
                missing.append(f"{key}: {pin}")
        sig_out[key] = dict(label=s.get("label", key), cls=s.get("cls", "on"), pins=s["pins"], nets=ids)
    return out, sig_out, missing, supply


# ---------------------------------------------------------------- photos
def match_orientation(big, ref):
    """Transpose of `big` that best matches `ref` (PIL images), with the correlation."""
    import numpy as np
    from PIL import Image
    T = Image.Transpose
    cands = [None, T.ROTATE_90, T.ROTATE_180, T.ROTATE_270, T.FLIP_LEFT_RIGHT, T.FLIP_TOP_BOTTOM,
             T.TRANSPOSE, T.TRANSVERSE]
    r = np.asarray(ref.convert("L").resize((256, 256)), float).ravel()
    best = None
    for t in cands:
        im = big if t is None else big.transpose(t)
        if abs(im.width / im.height - ref.width / ref.height) > 0.02:
            continue
        b = np.asarray(im.convert("L").resize((256, 256)), float).ravel()
        c = float(np.corrcoef(r, b)[0, 1])
        if best is None or c > best[1]:
            best = (t, c)
    return best


def jpeg_bytes(im, q):
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=q, optimize=True, progressive=True)
    return buf.getvalue()


# ---------------------------------------------------------------- poster
POSTER_CSS = {"F.Cu": "#c83434", "B.Cu": "#4d7fc4", "pad": "#c2a14d", "via": "#c2a14d"}


def poster_svg(board, nets_out, photo_b64, width_mm, title):
    x, y, w, h = board["view"]
    m = w * 0.04
    cap = w * 0.07
    vb = [x - m, y - m, w + 2 * m, h + 2 * m + cap]
    hmm = width_mm * vb[3] / vb[2]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
         f'width="{width_mm:.1f}mm" height="{hmm:.1f}mm" viewBox="{" ".join(f2(v) for v in vb)}">',
         f'<rect x="{f2(vb[0])}" y="{f2(vb[1])}" width="{f2(vb[2])}" height="{f2(vb[3])}" fill="#141517"/>',
         f'<image x="{f2(x)}" y="{f2(y)}" width="{f2(w)}" height="{f2(h)}" preserveAspectRatio="none" '
         f'href="data:image/jpeg;base64,{photo_b64}"/>',
         f'<rect x="{f2(x)}" y="{f2(y)}" width="{f2(w)}" height="{f2(h)}" fill="#000" opacity="0.25"/>',
         # drill holes cut out of all copper, so the tracks that end in a pad do not show through its hole
         f'<mask id="holes" maskUnits="userSpaceOnUse" x="{f2(x)}" y="{f2(y)}" width="{f2(w)}" height="{f2(h)}">'
         f'<rect x="{f2(x)}" y="{f2(y)}" width="{f2(w)}" height="{f2(h)}" fill="#fff"/>'
         f'<path fill="#000" d="{"".join(n["h"] for n in nets_out)}"/></mask>',
         '<g mask="url(#holes)">']
    for lay in ("B.Cu", "F.Cu"):
        o.append(f'<g fill="none" stroke="{POSTER_CSS[lay]}" stroke-linecap="round" stroke-linejoin="round" opacity="0.72">')
        for n in nets_out:
            for wdt, d in n["t"].get(lay, []):
                o.append(f'<path stroke-width="{wdt}" d="{d}"/>')
        o.append("</g>")
        o.append(f'<g fill="{POSTER_CSS[lay]}" opacity="0.6">' +
                 "".join(f'<path d="{n["z"][lay]}"/>' for n in nets_out if n["z"].get(lay)) + "</g>")
    o.append(f'<g fill="{POSTER_CSS["pad"]}" opacity="0.85">' +
             "".join(f'<path d="{n["pad"]}{n.get("eb", "")}"/><path d="{n["via"]}"/>' for n in nets_out) + "</g>")
    o.append("</g>")
    fs = cap * 0.32
    o.append(f'<text x="{f2(x)}" y="{f2(y + h + m + fs * 1.2)}" font-family="Geist, Helvetica, Arial, sans-serif" '
             f'font-size="{f2(fs)}" fill="#e9eaec">{title}</text>')
    o.append(f'<text x="{f2(x)}" y="{f2(y + h + m + fs * 2.3)}" font-family="Geist, Helvetica, Arial, sans-serif" '
             f'font-size="{f2(fs * 0.55)}" fill="#9a9fa6">Backlit photo with the copper traced in KiCad: '
             f'front copper red, back copper blue, pads and vias ochre. {len([n for n in nets_out if n["p"]])} nets.</text>')
    o.append("</svg>")
    return "\n".join(o)


def chromium():
    return shutil.which("chromium") or shutil.which("google-chrome") or shutil.which("chromium-browser")


def scene_size(board):
    """Width and height of the picture on the page, in mm; the page prints them for the console."""
    exe = chromium()
    r = subprocess.run([exe, "--headless", "--disable-gpu", "--allow-file-access-from-files",
                        "--virtual-time-budget=8000", "--window-size=1600,900", "--dump-dom",
                        "file://" + PAGE + f"?still=1&board={board}"], capture_output=True, text=True, timeout=300)
    m = re.search(r'data-scene="([\d.]+) ([\d.]+)"', r.stdout)
    if not m:
        raise SystemExit("the page did not report its size\n" + r.stderr[-1500:])
    return float(m.group(1)), float(m.group(2))


def render_still(exe, out, size, name, px, board, net, opt):
    from urllib.parse import urlencode
    from PIL import Image
    h = math.ceil(px * size[1] / size[0])
    url = "file://" + PAGE + "?" + urlencode(dict(still=1, board=board, layout="wide", **({"net": net} if net else {}), **opt))
    with tempfile.TemporaryDirectory() as td:
        png = os.path.join(td, "still.png")
        r = subprocess.run([exe, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                            "--allow-file-access-from-files", f"--user-data-dir={td}/prof",
                            f"--window-size={px},{h}", "--virtual-time-budget=8000",
                            f"--screenshot={png}", url], capture_output=True, text=True, timeout=300)
        if not os.path.exists(png):
            print(f"{name}: no screenshot\n{r.stderr[-1500:]}")
            return
        im = Image.open(png).convert("RGB").crop((0, 0, px, h))
        dst = os.path.join(out, name)
        with open(dst, "wb") as f:
            f.write(jpeg_bytes(im, 85))
        print(f"wrote {dst} ({px}x{h}, {os.path.getsize(dst) // 1024} kB)" + (f", lit net {net}" if net else ""))


def render_stills(out):
    """Screenshots of the page in still mode, one per entry of STILLS."""
    exe = chromium()
    if not exe:
        print("no chromium found, stills skipped")
        return
    boards = sorted({s[2] for s in STILLS})
    with ThreadPoolExecutor(3) as pool:
        size = dict(zip(boards, pool.map(scene_size, boards)))
        list(pool.map(lambda s: render_still(exe, out, size[s[2]], *s), STILLS))


def svg_to_pdf(svg_path, pdf_path, w_mm, h_mm):
    exe = chromium()
    if not exe:
        print("no chromium found, PDF skipped")
        return False
    with tempfile.TemporaryDirectory() as td:
        html = os.path.join(td, "poster.html")
        with open(html, "w") as f:
            f.write(f'<!doctype html><style>@page{{size:{w_mm:.1f}mm {h_mm:.1f}mm;margin:0}}'
                    f'html,body{{margin:0}}img{{display:block;width:{w_mm:.1f}mm;height:{h_mm:.1f}mm}}</style>'
                    f'<img src="file://{os.path.abspath(svg_path)}">')
        r = subprocess.run([exe, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                            f"--user-data-dir={td}/prof", f"--print-to-pdf={os.path.abspath(pdf_path)}",
                            f"file://{html}"], capture_output=True, text=True, timeout=600)
        if r.returncode:
            print(r.stderr[-2000:])
    return os.path.exists(pdf_path)


# ---------------------------------------------------------------- main
def signal_names(out):
    """docs/data/signal_names.csv for the page: name -> card edge, group, direction, function, source."""
    with open(os.path.join(REPO, "docs", "data", "signal_names.csv"), newline="") as f:
        rows = {r["name"]: [r["card_edge"], r["group"], r["direction"], r["function"], r["source"]] for r in csv.DictReader(f)}
    dst = os.path.join(out, "signal_names.js")
    with open(dst, "w") as f:
        f.write("/* generated by tools/net_highlight.py from docs/data/signal_names.csv - do not edit */\nwindow.UMACORE_NAMES=")
        json.dump(rows, f, separators=(",", ":"))
        f.write(";\n")
    print(f"wrote {dst} ({len(rows)} names)")


def export_board(key, a):
    cfg = BOARDS[key]
    path = os.path.join(REPO, cfg["path"])
    root, copper, nets, pinnet, outline = load(path)
    # the signals with a pin on this board; "C:" in front of a pin: core board, as in the simulation
    with open(a.signals or os.path.join(a.out, "signal_pins.json")) as f:
        signals = {k: s for k, s in json.load(f).items() if not k.startswith("_")}
    for k, s in list(signals.items()):
        pins = [p.removeprefix("C:") for p in s["pins"] if p.startswith("C:") == (key == "core")]
        signals[k] = dict(s, pins=pins)
        if not pins:
            del signals[k]
    print(f"--- {cfg['path']}")
    nets_out, sig_out, missing, supply = export_nets(nets, copper, pinnet, signals, cfg["supply"])
    view = board_view(nets, outline)
    # the board: its outline and the tongue of the card edge, which is not in the drawn outline
    keep = [outline]
    tongue = [p.c for e in nets.values() for p in e["raw"]["pads"] if p.ref == "P1"]
    if tongue:
        keep.append((min(c[0] for c in tongue) - 1.6, view[1], max(c[0] for c in tongue) + 1.6, outline[1] + 1))
    photos = []
    for side, text, layer, gain in cfg["photos"]:
        if not isinstance(layer, str):          # a file, placed from the corner of the outline
            x, y, w, h = layer[1]
            rect = [round(outline[0] + x, 3), round(outline[1] + y, 3), w, h]
            photos.append(dict(key=side, label=text, href="net_highlight/" + layer[0], rect=rect, gain=gain, layer="align_photo.py"))
            continue
        img = board_image(root, layer)
        web, rect = web_photo(img, view, a.photo_px, keep)
        name = f"{key}_board_{side}.jpg"
        with open(os.path.join(a.out, name), "wb") as f:
            f.write(jpeg_bytes(web, a.photo_quality))
        photos.append(dict(key=side, label=text, href="net_highlight/" + name, rect=rect, gain=gain, layer=layer))
        print(f"wrote {name} from {layer} ({web.width}x{web.height}, {os.path.getsize(os.path.join(a.out, name)) // 1024} kB)")
    # the solder side of the card edge: a strip of the solder side picture, down to the upper edge of the board
    edge = None
    backs = [p for e in nets.values() for p in e["raw"]["pads"] if p.ref == "P1" and p.layers == {"B.Cu"}]
    if backs:
        x0, _, x1, _ = keep[1]
        img = board_image(root, next(p[2] for p in cfg["photos"] if p[0] == "solder"))
        y0 = min(p.c[1] - p.h / 2 for p in backs) - 0.4       # where the board ends, a little above its contacts
        web, rect = web_photo(img, [x0, y0, x1 - x0, outline[1] - y0], a.photo_px, keep[1:])
        name = f"{key}_board_edge.jpg"
        with open(os.path.join(a.out, name), "wb") as f:
            f.write(jpeg_bytes(web, a.photo_quality))
        edge = dict(href="net_highlight/" + name, rect=rect, pins=sorted({f"P1.{p.num}" for p in backs}, key=natural_key))
        print(f"wrote {name} ({web.width}x{web.height}, {os.path.getsize(os.path.join(a.out, name)) // 1024} kB)")
    # where the contacts to the other board and the card edge are, for the lines and labels on the page
    at = {}
    for e in nets.values():
        for p in e["raw"]["pads"]:
            if re.fullmatch(r"A\d+|P1", p.ref):
                at[p.ref if p.ref != "P1" else f"P1.{p.num}"] = [round(p.c[0], 2), round(p.c[1], 2)]
    data = dict(source=cfg["path"], title=cfg["title"], generated=date.today().isoformat(), view=view,
                photos=photos, at=dict(sorted(at.items(), key=lambda kv: natural_key(kv[0]))),
                nets=nets_out, signals=sig_out, supply=supply, **({"edge": edge} if edge else {}))
    dst = os.path.join(a.out, f"{key}_board.js")
    with open(dst, "w") as f:
        f.write(f"/* generated by tools/net_highlight.py from {cfg['path']} - do not edit */\n")
        f.write(f"(window.UMACORE_BOARDS=window.UMACORE_BOARDS||{{}}).{key}=")
        json.dump(data, f, separators=(",", ":"))
        f.write(";\n")
    named = [n for n in nets_out if n["p"]]
    print(f"wrote {dst} ({os.path.getsize(dst) // 1024} kB): {len(named)} nets with pads, "
          f"{len(nets_out) - len(named)} without, {len(sig_out)} model signals")
    for m in missing:
        print("signal pin not on the board:", m)
    return root, nets_out


def write_poster(key, a, root, nets_out):
    from PIL import Image
    cfg = BOARDS[key]
    img = board_image(root, a.image_layer or next(p[2] for p in cfg["photos"] if isinstance(p[2], str)))
    photo = ref = Image.open(io.BytesIO(img["png"]))
    if a.hires:
        big = Image.open(a.hires)
        t, c = match_orientation(big, ref)
        if c < 0.9:
            raise SystemExit(f"{a.hires} does not match the board image (best correlation {c:.3f})")
        photo = big if t is None else big.transpose(t)
        print(f"hires photo {big.width}x{big.height}, transform {t.name if t else 'none'}, correlation {c:.4f}")
    b64 = base64.b64encode(jpeg_bytes(photo, 88)).decode()
    title = f"Fabri-Tek UMACORE core memory module (1973), {cfg['title'].lower()}"
    svg = poster_svg(dict(view=[img["x"], img["y"], img["w"], img["h"]]), nets_out, b64, a.poster_width, title)
    with open(a.poster, "w") as f:
        f.write(svg)
    print(f"wrote {a.poster} ({os.path.getsize(a.poster) // 1024} kB)")
    if a.pdf:
        vb = [float(v) for v in svg.split('viewBox="')[1].split('"')[0].split()]
        pdf = os.path.splitext(a.poster)[0] + ".pdf"
        if svg_to_pdf(a.poster, pdf, a.poster_width, a.poster_width * vb[3] / vb[2]):
            print(f"wrote {pdf} ({os.path.getsize(pdf) // 1024} kB)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("board", nargs="*", help="board files, any of those in BOARDS (default: both)")
    ap.add_argument("--out", default=os.path.join(REPO, "docs", "net_highlight"))
    ap.add_argument("--signals", default=None, help="model signal to pin mapping (default <out>/signal_pins.json)")
    ap.add_argument("--photo-px", type=int, default=2200, help="largest width of the web pictures in pixels")
    ap.add_argument("--photo-quality", type=int, default=78)
    ap.add_argument("--poster", help="write a poster SVG with the photo embedded (name one board)")
    ap.add_argument("--image-layer", help="poster: layer of the reference photo (default: the first layer in BOARDS)")
    ap.add_argument("--hires", help="larger photo of the same board for the poster (orientation found automatically)")
    ap.add_argument("--poster-width", type=float, default=600, help="poster width in mm (default 600)")
    ap.add_argument("--pdf", action="store_true", help="also write the poster as PDF (needs chromium)")
    ap.add_argument("--stills", action="store_true", help="render the still images in STILLS from the page (needs chromium)")
    a = ap.parse_args()
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None

    names = {os.path.basename(c["path"]): k for k, c in BOARDS.items()}
    for b in a.board:
        if os.path.basename(b) not in names:
            ap.error(f"{b} is not one of {', '.join(names)}")
        if os.path.realpath(b) != os.path.realpath(os.path.join(REPO, BOARDS[names[os.path.basename(b)]]["path"])):
            ap.error(f"{b} is not the board of this checkout")
    keys = [names[os.path.basename(b)] for b in a.board] or list(BOARDS)
    if a.poster and len(keys) != 1:
        ap.error("--poster needs exactly one board")
    os.makedirs(a.out, exist_ok=True)
    signal_names(a.out)
    for key in keys:
        root, nets_out = export_board(key, a)
        if a.poster:
            write_poster(key, a, root, nets_out)
    if a.stills:
        render_stills(a.out)


if __name__ == "__main__":
    main()
