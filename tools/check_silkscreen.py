#!/usr/bin/env python3
"""
check_silkscreen.py - checks the lettering of the parts on the silkscreen of a KiCad board.

For every visible text of a part on the silkscreen (reference designators, the K at the cathodes):
  - size and line width at least --height and --line, all texts alike, at most two reading directions
    (the board's own texts counted in)
  - at least --clearance to solder mask openings (pads, contact slots, mounting holes), to all lines and
    texts on the silkscreen and to the other labels; not on a via hole; --edge to the board edge
  - not inside the outline of another part
  - nearer to its own part than to any other part of the same kind (C, CR, IC, R ...); a K nearer to
    pad 1 of its own diode than to a pad of another diode
The lines of the outlines are to be at least --line wide too.
Shapes are KiCad's own polygons, not boxes. Height and line keep to the limits PCBWay gives (0.8 and
0.15 mm, December 2026), the distances are assumed; no manufacturer has been chosen. Not checked:
whether a label is still visible beside the fitted parts, and the outlines of the parts themselves;
--outlines lists where those run over solder mask openings.

Needs KiCad's Python module pcbnew. Reads the file on disk, changes nothing. Exit code 1 on findings.

Usage:  python3 tools/check_silkscreen.py kicad/driver_board/driver_board.kicad_pcb [--outlines]

Written by Claude (Anthropic).
"""
import argparse
import math
import re
import sys
from collections import Counter

import numpy as np
import pcbnew

ERR = pcbnew.FromMM(0.01)
mm = pcbnew.ToMM


class Shape:
    """Edges of a polygon set in mm, with bounding box."""

    def __init__(self, poly):
        seg = []
        for i in range(poly.OutlineCount()):
            for line in [poly.Outline(i)] + [poly.Hole(i, h) for h in range(poly.HoleCount(i))]:
                p = [(mm(line.CPoint(k).x), mm(line.CPoint(k).y)) for k in range(line.PointCount())]
                seg += list(zip(p, p[1:] + p[:1]))
        self.s = np.array(seg, float).reshape(-1, 2, 2)
        q = self.s.reshape(-1, 2)
        self.box = (*q.min(0), *q.max(0))

    def holds(self, p):
        a, b = self.s[:, 0], self.s[:, 1]
        cut = (a[:, 1] > p[1]) != (b[:, 1] > p[1])
        x = a[cut, 0] + (p[1] - a[cut, 1]) * (b[cut, 0] - a[cut, 0]) / (b[cut, 1] - a[cut, 1])
        return np.count_nonzero(x > p[0]) % 2 == 1


def box_gap(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def point_seg(p, s):
    d = s[:, 1] - s[:, 0]
    t = ((p[:, None] - s[None, :, 0]) * d).sum(2) / np.maximum((d * d).sum(1), 1e-12)
    return np.linalg.norm(p[:, None] - (s[None, :, 0] + np.clip(t, 0, 1)[..., None] * d), axis=2).min()


def gap(a, b):
    """Distance of two shapes, 0 when they touch or one holds the other."""
    if box_gap(a.box, b.box) == 0:
        if a.holds(b.s[0, 0]) or b.holds(a.s[0, 0]):
            return 0.0
        p, r = a.s[:, None, 0], (a.s[:, 1] - a.s[:, 0])[:, None]
        q, s = b.s[None, :, 0], (b.s[:, 1] - b.s[:, 0])[None]
        cross = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]     # noqa: E731
        n = cross(r, s)
        with np.errstate(divide="ignore", invalid="ignore"):
            t, u = cross(q - p, s) / n, cross(q - p, r) / n
        if np.any((t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)):
            return 0.0
    return min(point_seg(a.s[:, 0], b.s), point_seg(b.s[:, 0], a.s))


def shape(item, layer):
    poly = pcbnew.SHAPE_POLY_SET()
    if isinstance(item, pcbnew.EDA_TEXT):
        item.TransformTextToPolySet(poly, 0, ERR, pcbnew.ERROR_OUTSIDE)
    else:
        item.TransformShapeToPolygon(poly, layer, 0, ERR, pcbnew.ERROR_OUTSIDE)
    return Shape(poly)


def rectangle(x0, y0, x1, y1):
    s = Shape.__new__(Shape)
    p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    s.s, s.box = np.array(list(zip(p, p[1:] + p[:1])), float), (x0, y0, x1, y1)
    return s


def body(lines):
    """Box around the drawn outline of a part, without the single lines (leads, plus sign, band)."""
    groups = []
    for g in lines:
        ends = [(mm(p.x), mm(p.y)) for p in (g.GetStart(), g.GetEnd())]
        hit = [h for h in groups if any(math.dist(p, q) < 0.15 for p in h for q in ends)]
        groups = [h for h in groups if h not in hit] + [sum(hit, ends)]
    size = lambda g: [max(p[i] for p in g) - min(p[i] for p in g) for i in (0, 1)]     # noqa: E731
    pts = [p for g in groups if min(size(g)) > 0.3 for p in g]
    return rectangle(min(p[0] for p in pts), min(p[1] for p in pts),
                     max(p[0] for p in pts), max(p[1] for p in pts)) if pts else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("board")
    ap.add_argument("--clearance", type=float, default=0.2)
    ap.add_argument("--edge", type=float, default=0.5)
    ap.add_argument("--height", type=float, default=1.0)
    ap.add_argument("--line", type=float, default=0.15)
    ap.add_argument("--outlines", action="store_true", help="also list outlines over mask openings")
    a = ap.parse_args()
    board = pcbnew.LoadBoard(a.board)
    found, note = [], []
    vias = [((mm(t.GetPosition().x), mm(t.GetPosition().y)), mm(t.GetDrillValue()) / 2)
            for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    edges = [shape(d, pcbnew.Edge_Cuts) for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    total, sizes, angles = 0, Counter(), Counter()
    smallest, farthest = {}, (0, "")

    def keep(what, d, where):
        if d < smallest.get(what, (9, ""))[0]:
            smallest[what] = (d, where)

    for silk, mask in ((pcbnew.F_SilkS, pcbnew.F_Mask), (pcbnew.B_SilkS, pcbnew.B_Mask)):
        openings, drawn, labels, parts = [], [], [], {}
        for v in board.GetTracks():
            if v.GetClass() == "PCB_VIA" and v.IsOnLayer(mask):
                openings.append(("open via", shape(v, mask)))
        for d in board.GetDrawings():
            if d.GetLayer() == silk:
                drawn.append((f'board text "{d.GetText()}"' if isinstance(d, pcbnew.PCB_TEXT) else "board line",
                              shape(d, silk)))
                if isinstance(d, pcbnew.PCB_TEXT):
                    angles[round(d.GetTextAngleDegrees()) % 360] += 1
        for f in board.GetFootprints():
            ref = f.GetReference()
            pads = [(p.GetNumber(), shape(p, mask)) for p in f.Pads() if p.IsOnLayer(mask)]
            openings += [(f"pad {ref}.{n or 'hole'}", s) for n, s in pads]
            items = [g for g in f.GraphicalItems() if g.GetLayer() == silk]
            lines = [g for g in items if not isinstance(g, pcbnew.PCB_TEXT)]
            shapes = [shape(g, silk) for g in lines]
            thin = Counter(round(mm(g.GetWidth()), 3) for g in lines if 0 < mm(g.GetWidth()) < a.line - 1e-6)
            found += [f"outline of {ref}: {k} lines only {w} mm wide" for w, k in thin.items()]
            drawn += [(f"outline of {ref}", s) for s in shapes]
            if pads or lines:
                parts[ref] = dict(pads=pads, body=body(lines), kind=re.sub(r"\d.*", "", ref), lines=shapes)
            texts = [t for t in list(f.GetFields()) + [g for g in items if isinstance(g, pcbnew.PCB_TEXT)]
                     if t.GetLayer() == silk and t.IsVisible() and t.GetShownText(False)]
            for t in texts:
                word = t.GetShownText(False)
                labels.append((word if word == ref else f"{word} of {ref}", ref, word, t, shape(t, silk)))
        for i, (name, ref, word, t, s) in enumerate(labels):
            total += 1
            at = f"{name} ({(s.box[0] + s.box[2]) / 2:.1f}, {(s.box[1] + s.box[3]) / 2:.1f})"
            h, w = mm(t.GetTextHeight()), mm(t.GetTextThickness())
            sizes[(h, mm(t.GetTextWidth()), w)] += 1
            angles[round(t.GetDrawRotation().AsDegrees()) % 360] += 1
            if h < a.height - 1e-6 or w < a.line - 1e-6:
                found.append(f"{at}: {h} mm high, line {w} mm")
            for what, others in (("a solder mask opening", openings), ("the drawing", drawn),
                                 ("another label", [(m[0], m[4]) for m in labels[i + 1:]])):
                for other, o in others:
                    if box_gap(s.box, o.box) < 1:
                        d = gap(s, o)
                        keep(what, d, f"{name} / {other}")
                        if d < a.clearance:
                            found.append(f"{at}: {d:.2f} mm to {other}")
            for c, r in vias:
                if s.box[0] - r < c[0] < s.box[2] + r and s.box[1] - r < c[1] < s.box[3] + r:
                    d = 0 if s.holds(c) else max(0, point_seg(np.array([c]), s.s) - r)
                    keep("a via hole", d, name)
                    if d <= 0:
                        found.append(f"{at}: on the via hole at ({c[0]:.1f}, {c[1]:.1f})")
            for e in edges:
                d = gap(s, e)
                keep("the board edge", d, name)
                if d < a.edge:
                    found.append(f"{at}: {d:.2f} mm to the board edge")
            if ref not in parts:
                continue
            me = parts[ref]
            own = min(gap(s, q) for n, q in me["pads"] + [("body", me["body"])]
                      if q and (word != "K" or n == "1"))
            farthest = max(farthest, (own, name))
            for r, p in parts.items():
                b = p["body"]
                if b and box_gap(s.box, b.box) == 0 and gap(s, b) == 0:
                    if r != ref:
                        found.append(f"{at}: inside the outline of {r}")
                    else:
                        note.append(f"{name}: covered once {ref} is fitted")
                if r == ref or p["kind"] != me["kind"]:
                    continue
                near = [gap(s, q) for q in [q for _, q in p["pads"]] + [b] * (word != "K")
                        if q and box_gap(s.box, q.box) < own + a.clearance]
                if near and min(near) < own + a.clearance:
                    found.append(f"{at}: {own:.2f} mm to its own part, {min(near):.2f} mm to {r}")
        if a.outlines:
            over = Counter((n, o) for n, s in drawn if n.startswith("outline") for o, p in openings
                           if box_gap(s.box, p.box) == 0 and gap(s, p) == 0)
            for (n, o), k in sorted(over.items()):
                note.append(f"{n} runs over {o}")
            print(f"{board.GetLayerName(silk)}: {len(over)} places where an outline runs over a mask opening")
    if len(sizes) > 1:
        found.append(f"sizes differ (height, width, line: number): {dict(sizes)}")
    if len(angles) > 2:
        found.append(f"more than two reading directions (degrees: number): {dict(angles)}")
    for n in note:
        print("note:", n)
    for f in found:
        print(f)
    print(f"{total} labels; sizes {dict(sizes)}; directions {dict(angles)}")
    for what, (d, where) in sorted(smallest.items()):
        print(f"  smallest distance to {what}: {d:.2f} mm ({where})")
    print(f"  largest distance to the own part: {farthest[0]:.2f} mm ({farthest[1]})")
    print(f"{len(found)} findings" if found else "all OK")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
