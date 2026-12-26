#!/usr/bin/env python3
"""
net_highlight.py - copper geometry per net of a KiCad board, for the net highlight page
(docs/driver_board_nets.html) and for a poster.

Reads the .kicad_pcb file directly (parser shared with board_nets.py, no KiCad installation
needed) and writes:

  <out>/nets.js       board geometry as SVG path data grouped by net, in board millimetres
                      (tracks, arcs, vias, pads with their drill holes, zone fills, copper
                      polygons), the pad list of every net and the model signal mapping
                      resolved to nets; loaded by the page with a <script> tag, so the page
                      also works when opened from disk
  <out>/backlit.jpg   the reference photo, taken from the image the maintainer keeps on a
                      user layer of the board (default User.2), so photo and copper line up
                      exactly as in the KiCad editor

Usage:
    python3 tools/net_highlight.py kicad/driver_board/driver_board.kicad_pcb
    python3 tools/net_highlight.py kicad/driver_board/driver_board.kicad_pcb \\
        --poster _local/driver_board_poster.svg --hires stitched/driver_board_backlit_rectified.jpg --pdf

Re-run after every change to the board (save it in pcbnew first; the file on disk is read).
Positions are read from the file every time, so moving the board and its reference image in
KiCad needs no change here.

Alignment: the image is placed as KiCad places it: centre at (at x y), size =
pixels / ppi * 25.4 mm * scale, ppi from the PNG pHYs chunk or 300 if there is none (KiCad's
default). --hires takes a larger photo of the same board (any of the 8 rotations/mirrorings),
finds the orientation that matches the embedded image and puts it on the same rectangle.

Stills: --stills renders the images in STILLS below from the page itself (docs/driver_board_nets.html
?still=1, with the page's default slider values, nothing moving) in headless Chromium.

Model signals: docs/net_highlight/signal_pins.json maps the signals of the function model
(docs/driver_board_model.html) to pins such as "IC31.6"; this script looks up the net of each
pin on the board and writes the result into nets.js. Pins rather than net names, so that a net
renamed in KiCad does not break the mapping.

Written by Claude (Anthropic).
"""
import argparse
import base64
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
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board_nets import (parse_sexpr, find, findall, xy, net_of, rotate,   # noqa: E402
                        expand_layers, natural_key, arc_points, Pad, Via, Track, ZoneFill)
import heapq   # noqa: E402

# Supply nets: left out of the tour on the page, they glow and flow instead. Value: where the
# current comes from (pins), and 'out' (flows away from them) or 'in' (returns to them).
# Default source: the edge contacts (A..) on the net. Claude's choice, assumed: VCC_TIM is fed
# through R13 (from A31/A68), its contacts A35/A69 are taken as outputs; GND returns to A2/A3/A34.
SUPPLY = {
    "GND": (None, "in"),
    "+5V": (None, "out"),
    "VCC2": (None, "out"),
    "VCC_TIM": (["R13.2"], "out"),
    "A31_A68_VTIM_FEED": (None, "out"),
}

# Still images rendered by --stills into <out>: file name, width in pixels, lit net (None: none).
# The net for the start page preview is the maintainer's choice.
STILLS = [
    ("driver_board_copper.jpg", 2400, None),            # driver board page, full size
    ("driver_board_copper_small.jpg", 1040, None),      # driver board page, shown at 520 px
    ("driver_board_srccol_ic1_ic7.jpg", 1000, "SRCCOL_IC1_IC7"),   # start page preview, shown at 500 px
]

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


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


def load(path):
    with open(path, "rb") as f:
        root = parse_sexpr(f.read())
    copper = [lay[1] for lay in find(root, "layers")[1:]
              if isinstance(lay, list) and len(lay) >= 3 and lay[1].endswith(".Cu")]

    nets = defaultdict(lambda: dict(t=defaultdict(list), z=defaultdict(list), pad=[], via=[], hole=[],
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
            nets[n]["pad"].append(d)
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


def export_nets(nets, copper, pinnet, signals):
    order = sorted(nets, key=natural_key)
    idx = {n: i for i, n in enumerate(order)}
    out = []
    for n in order:
        e = nets[n]
        t = {}
        for (lay, w), ds in sorted(e["t"].items(), key=lambda kv: (kv[0][0], -kv[0][1])):
            t.setdefault(lay, []).append([round(w, 3), "".join(ds)])
        out.append(dict(
            n=n, l=label(n, e["pads"]),
            p=sorted(set(e["pads"]), key=natural_key),   # edge contacts: same number front and back
            L=[x for x in copper if x in e["layers"]],
            mm=round(e["len"], 1),
            t=t, z={k: "".join(v) for k, v in e["z"].items()},
            pad="".join(e["pad"]), via="".join(e["via"]), h="".join(e["hole"]),
            bb=[round(v, 2) for v in e["bb"]]))
    supply = []
    for name, (src, direction) in SUPPLY.items():
        if name not in nets:
            continue
        e = nets[name]
        src = src or [p for p in e["pads"] if p.split(".")[0][:1] == "A" and p.split(".")[0][1:].isdigit()]
        flow = supply_flow(e["raw"], set(src))
        supply.append(dict(n=name, i=idx[name], dir=direction, src=sorted(set(src), key=natural_key), flow=flow))
        print(f"supply {name}: from {', '.join(sorted(set(src), key=natural_key))} ({direction}), "
              f"{len(flow)} of {len(e['raw']['tracks'])} tracks reached")
    sig_out, missing = {}, []
    for key, s in (signals or {}).items():
        if key.startswith("_"):
            continue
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
             "".join(f'<path d="{n["pad"]}"/><path d="{n["via"]}"/>' for n in nets_out) + "</g>")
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


def render_stills(out, view):
    """Screenshots of the page in still mode, one per entry of STILLS."""
    from urllib.parse import quote
    from PIL import Image
    exe = chromium()
    if not exe:
        print("no chromium found, stills skipped")
        return
    page = os.path.join(REPO, "docs", "driver_board_nets.html")
    for name, px, net in STILLS:
        h = math.ceil(px * view[3] / view[2])
        url = "file://" + page + "?still=1" + (f"&net={quote(net)}" if net else "")
        with tempfile.TemporaryDirectory() as td:
            png = os.path.join(td, "still.png")
            r = subprocess.run([exe, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                                "--allow-file-access-from-files", f"--user-data-dir={td}/prof",
                                f"--window-size={px},{h}", "--virtual-time-budget=8000",
                                f"--screenshot={png}", url], capture_output=True, text=True, timeout=300)
            if not os.path.exists(png):
                print(f"{name}: no screenshot\n{r.stderr[-1500:]}")
                continue
            im = Image.open(png).convert("RGB").crop((0, 0, px, h))
            dst = os.path.join(out, name)
            with open(dst, "wb") as f:
                f.write(jpeg_bytes(im, 85))
            print(f"wrote {dst} ({px}x{h}, {os.path.getsize(dst) // 1024} kB)" + (f", lit net {net}" if net else ""))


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
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("board")
    ap.add_argument("--image-layer", default="User.2", help="layer of the reference photo in the board (default User.2)")
    ap.add_argument("--out", default=os.path.join(REPO, "docs", "net_highlight"))
    ap.add_argument("--signals", default=None, help="model signal to pin mapping (default <out>/signal_pins.json)")
    ap.add_argument("--photo-px", type=int, default=3000, help="width of the web photo in pixels")
    ap.add_argument("--photo-quality", type=int, default=80)
    ap.add_argument("--poster", help="write a poster SVG with the photo embedded")
    ap.add_argument("--hires", help="larger photo of the same board for the poster (orientation found automatically)")
    ap.add_argument("--poster-width", type=float, default=600, help="poster width in mm (default 600)")
    ap.add_argument("--pdf", action="store_true", help="also write the poster as PDF (needs chromium)")
    ap.add_argument("--stills", action="store_true", help="render the still images in STILLS from the page (needs chromium)")
    a = ap.parse_args()
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None

    root, copper, nets, pinnet, outline = load(a.board)
    img = board_image(root, a.image_layer)
    sig_path = a.signals or os.path.join(a.out, "signal_pins.json")
    signals = json.load(open(sig_path)) if os.path.exists(sig_path) else {}
    nets_out, sig_out, missing, supply = export_nets(nets, copper, pinnet, signals)

    board = dict(
        source=os.path.relpath(os.path.abspath(a.board), REPO), generated=date.today().isoformat(),
        view=[round(img["x"], 3), round(img["y"], 3), round(img["w"], 3), round(img["h"], 3)],
        outline=outline, layers=copper,
        photo=dict(href="net_highlight/backlit.jpg", layer=a.image_layer),
        nets=nets_out, signals=sig_out, supply=supply)

    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "nets.js"), "w") as f:
        f.write("/* generated by tools/net_highlight.py from " + board["source"] + " - do not edit */\n")
        f.write("window.UMACORE_BOARD=")
        json.dump(board, f, separators=(",", ":"))
        f.write(";\n")
    ref = Image.open(io.BytesIO(img["png"]))
    web = ref.convert("RGB")
    if web.width > a.photo_px:
        web = web.resize((a.photo_px, round(web.height * a.photo_px / web.width)), Image.LANCZOS)
    with open(os.path.join(a.out, "backlit.jpg"), "wb") as f:
        f.write(jpeg_bytes(web, a.photo_quality))

    named = [n for n in nets_out if n["p"]]
    print(f"{len(named)} nets with pads, {len(nets_out) - len(named)} without; "
          f"photo {img['px'][0]}x{img['px'][1]} px at {img['ppi']:.0f} ppi x {img['scale']}, "
          f"{img['w']:.2f} x {img['h']:.2f} mm at ({img['x']:.2f}, {img['y']:.2f})")
    print(f"wrote {a.out}/nets.js ({os.path.getsize(os.path.join(a.out, 'nets.js')) // 1024} kB), "
          f"backlit.jpg ({os.path.getsize(os.path.join(a.out, 'backlit.jpg')) // 1024} kB), "
          f"{len(sig_out)} model signals")
    for m in missing:
        print("signal pin not on the board:", m)

    if a.stills:
        render_stills(a.out, board["view"])

    if a.poster:
        photo = ref
        if a.hires:
            big = Image.open(a.hires)
            t, c = match_orientation(big, ref)
            if c < 0.9:
                raise SystemExit(f"{a.hires} does not match the board image (best correlation {c:.3f})")
            photo = big if t is None else big.transpose(t)
            print(f"hires photo {big.width}x{big.height}, transform {t.name if t else 'none'}, correlation {c:.4f}")
        b64 = base64.b64encode(jpeg_bytes(photo, 88)).decode()
        title = "Fabri-Tek UMACORE core memory module (1973), driver board"
        svg = poster_svg(board, nets_out, b64, a.poster_width, title)
        with open(a.poster, "w") as f:
            f.write(svg)
        print(f"wrote {a.poster} ({os.path.getsize(a.poster) // 1024} kB)")
        if a.pdf:
            vb = [float(v) for v in svg.split('viewBox="')[1].split('"')[0].split()]
            pdf = os.path.splitext(a.poster)[0] + ".pdf"
            if svg_to_pdf(a.poster, pdf, a.poster_width, a.poster_width * vb[3] / vb[2]):
                print(f"wrote {pdf} ({os.path.getsize(pdf) // 1024} kB)")


if __name__ == "__main__":
    main()
