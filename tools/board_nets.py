#!/usr/bin/env python3
"""
board_nets.py - extract the pad/net list from a KiCad board that has no schematic.

Intended for reverse-engineered boards: copper is traced in the PCB editor first,
the schematic is built afterwards from this list.

Reads the .kicad_pcb file directly (plain Python, no KiCad installation needed,
independent of the pcbnew Python API). Tested with the KiCad 10 file format.

Two views of connectivity are reported side by side:
  net_board  the net name stored on the pad in the board file (may be empty)
  group      a connectivity group computed from the copper geometry
             (track and arc endpoints, vias, pads, filled zones),
             independent of the stored net names

Disagreements between the two are reported - they usually point to tracing
errors (missing segment, accidental short, wrong net assigned).

Usage:
    python3 board_nets.py driver_board.kicad_pcb [-o prefix]

Writes:
    <prefix>_pads.csv   one row per copper pad
    <prefix>_nets.csv   one row per connectivity group
Save the board in pcbnew first - the file on disk is read, not the open editor.

Approximations: rounded-rectangle corners and custom pad shapes are treated
as plain rectangles; arcs are split into short straight pieces; tracks that
cross without an endpoint on each other are not connected (same as KiCad).

Written with Claude (Anthropic).
"""
import argparse
import csv
import math
import re
from collections import defaultdict

CELL = 2.54   # spatial grid cell, mm
TOL = 0.005   # hit tolerance, mm
ZONE_TOL = 0.1   # fill vertex to pad edge distance that still counts as a thermal spoke

TOKEN = re.compile(rb'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')


# ---------------------------------------------------------------- s-expression
def parse_sexpr(data):
    stack = [[]]
    for m in TOKEN.finditer(data):
        t = m.group()
        if t == b"(":
            stack.append([])
        elif t == b")":
            node = stack.pop()
            stack[-1].append(node)
        elif t[:1] == b'"':
            stack[-1].append(t[1:-1].decode("utf-8", "replace").replace('\\"', '"'))
        else:
            stack[-1].append(t.decode("utf-8", "replace"))
    return stack[0][0]


def find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            return c
    return None


def findall(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def xy(node):
    return float(node[1]), float(node[2])


def net_of(node):
    n = find(node, "net")
    if not n or len(n) < 2:
        return ""
    return n[-1] if not n[-1].lstrip("-").isdigit() else ""   # old format: (net 5 "name")


# ---------------------------------------------------------------- geometry
def rotate(x, y, deg):
    """KiCad RotatePoint: angle in degrees, counter-clockwise on screen (y down)."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return x * c + y * s, -x * s + y * c


def dist_point_seg(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def arc_points(s, m, e, n=8):
    """Polyline through an arc given by start/mid/end."""
    (x1, y1), (x2, y2), (x3, y3) = s, m, e
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return [s, e]
    ux = ((x1**2 + y1**2) * (y2 - y3) + (x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x1**2 + y1**2) * (x3 - x2) + (x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    r = math.hypot(x1 - ux, y1 - uy)
    a1 = math.atan2(y1 - uy, x1 - ux)
    a2 = math.atan2(y2 - uy, x2 - ux)
    a3 = math.atan2(y3 - uy, x3 - ux)

    def ccw(a, b):
        return (b - a) % (2 * math.pi)
    span = ccw(a1, a3)
    if ccw(a1, a2) > span:          # mid not on the ccw path -> go clockwise
        span -= 2 * math.pi
    pts = [(ux + r * math.cos(a1 + span * i / n), uy + r * math.sin(a1 + span * i / n)) for i in range(n + 1)]
    pts[0], pts[-1] = s, e
    return pts


def point_in_poly(p, poly):
    x, y = p
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


# ---------------------------------------------------------------- copper items
class Pad:
    kind = "pad"

    def __init__(self, ref, value, fpid, num, shape, cx, cy, ang, w, h, layers, net):
        self.ref, self.value, self.fpid, self.num = ref, value, fpid, num
        self.shape, self.c, self.ang, self.w, self.h = shape, (cx, cy), ang, w, h
        self.layers, self.net = layers, net
        r = math.hypot(w, h) / 2
        self.bbox = (cx - r, cy - r, cx + r, cy + r)
        self.radius = r

    def on(self, layer):
        return layer in self.layers

    def hit(self, p, tol=TOL):
        lx, ly = rotate(p[0] - self.c[0], p[1] - self.c[1], -self.ang)
        hw, hh = self.w / 2, self.h / 2
        if self.shape == "circle":
            return math.hypot(lx, ly) <= hw + tol
        if self.shape == "oval":
            if hw >= hh:
                d = dist_point_seg((lx, ly), (-(hw - hh), 0), (hw - hh, 0))
                return d <= hh + tol
            d = dist_point_seg((lx, ly), (0, -(hh - hw)), (0, hh - hw))
            return d <= hw + tol
        return abs(lx) <= hw + tol and abs(ly) <= hh + tol

    def dist(self, p):
        """Distance from p to the pad outline (0 inside)."""
        lx, ly = rotate(p[0] - self.c[0], p[1] - self.c[1], -self.ang)
        hw, hh = self.w / 2, self.h / 2
        if self.shape == "circle":
            return max(0.0, math.hypot(lx, ly) - hw)
        if self.shape == "oval":
            r = min(hw, hh)
            a, b = ((-(hw - r), 0), (hw - r, 0)) if hw >= hh else ((0, -(hh - r)), (0, hh - r))
            return max(0.0, dist_point_seg((lx, ly), a, b) - r)
        return math.hypot(max(abs(lx) - hw, 0.0), max(abs(ly) - hh, 0.0))


class Track:
    kind = "track"

    def __init__(self, pts, width, layer, net):
        self.pts, self.w, self.layer, self.net = pts, width, layer, net
        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        h = width / 2
        self.bbox = (min(xs) - h, min(ys) - h, max(xs) + h, max(ys) + h)

    def on(self, layer):
        return layer == self.layer

    def ends(self):
        return (self.pts[0], self.pts[-1])

    def hit(self, p, tol=TOL):
        h = self.w / 2 + tol
        return any(dist_point_seg(p, self.pts[i - 1], self.pts[i]) <= h for i in range(1, len(self.pts)))

    def dist(self, p):
        d = min(dist_point_seg(p, self.pts[i - 1], self.pts[i]) for i in range(1, len(self.pts)))
        return max(0.0, d - self.w / 2)


class Via:
    kind = "via"

    def __init__(self, c, size, layers, net):
        self.c, self.size, self.layers, self.net = c, size, layers, net
        r = size / 2
        self.bbox = (c[0] - r, c[1] - r, c[0] + r, c[1] + r)

    def on(self, layer):
        return layer in self.layers

    def hit(self, p, tol=TOL):
        return math.hypot(p[0] - self.c[0], p[1] - self.c[1]) <= self.size / 2 + tol

    def dist(self, p):
        return max(0.0, math.hypot(p[0] - self.c[0], p[1] - self.c[1]) - self.size / 2)


class ZoneFill:
    kind = "zone"

    def __init__(self, poly, layer, net):
        self.poly, self.layer, self.net = poly, layer, net
        xs = [q[0] for q in poly]
        ys = [q[1] for q in poly]
        self.bbox = (min(xs), min(ys), max(xs), max(ys))

    def on(self, layer):
        return layer == self.layer

    def hit(self, p, tol=TOL):
        return point_in_poly(p, self.poly)

    def dist(self, p):
        if point_in_poly(p, self.poly):
            return 0.0
        return min(dist_point_seg(p, self.poly[i - 1], self.poly[i]) for i in range(len(self.poly)))


# ---------------------------------------------------------------- board reading
def expand_layers(names, copper):
    out = set()
    for n in names:
        if n == "*.Cu":
            out.update(copper)
        elif n == "F&B.Cu":
            out.update({"F.Cu", "B.Cu"})
        elif n in copper:
            out.add(n)
    return out


def via_layers(names, copper):
    """Through/blind via: every copper layer between the two named ones."""
    idx = [copper.index(n) for n in names if n in copper]
    if len(idx) < 2:
        return set(copper)
    return set(copper[min(idx):max(idx) + 1])


def load_board(path, root=None):       # root: the parsed file, if the caller has it already
    if root is None:
        with open(path, "rb") as f:
            root = parse_sexpr(f.read())

    copper = []
    for lay in find(root, "layers")[1:]:
        if isinstance(lay, list) and len(lay) >= 3 and lay[1].endswith(".Cu"):
            copper.append(lay[1])
    # physical order: F.Cu, inner layers, B.Cu
    copper.sort(key=lambda n: (0 if n == "F.Cu" else 2 if n == "B.Cu" else 1, n))

    pads, items, footprints = [], [], []
    for fp in findall(root, "footprint"):
        fpid = fp[1]
        fx, fy, *frot = [float(v) for v in find(fp, "at")[1:]]
        frot = frot[0] if frot else 0.0
        props = {p[1]: p[2] for p in findall(fp, "property") if len(p) >= 3}
        ref, value = props.get("Reference", "?"), props.get("Value", "")
        footprints.append((ref, value, fx, fy))
        for pd in findall(fp, "pad"):
            num, ptype, shape = pd[1], pd[2], pd[3]
            if ptype == "np_thru_hole":
                continue                                # bare hole, joins nothing (drilled-out jumpers)
            at = [float(v) for v in find(pd, "at")[1:]]
            px, py = at[0], at[1]
            pang = at[2] if len(at) > 2 else 0.0      # board-absolute in the file
            layers = expand_layers(find(pd, "layers")[1:], copper)
            if not layers:
                continue                                # e.g. NPTH without copper
            w, h = xy(find(pd, "size"))
            ox, oy = rotate(px, py, frot)
            pad = Pad(ref, value, fpid, num, shape, fx + ox, fy + oy, pang, w, h, layers, net_of(pd))
            pads.append(pad)
            items.append(pad)

    for s in findall(root, "segment"):
        items.append(Track([xy(find(s, "start")), xy(find(s, "end"))],
                           float(find(s, "width")[1]), find(s, "layer")[1], net_of(s)))
    for a in findall(root, "arc"):
        items.append(Track(arc_points(xy(find(a, "start")), xy(find(a, "mid")), xy(find(a, "end"))),
                           float(find(a, "width")[1]), find(a, "layer")[1], net_of(a)))
    for v in findall(root, "via"):
        items.append(Via(xy(find(v, "at")), float(find(v, "size")[1]),
                         via_layers(find(v, "layers")[1:], copper), net_of(v)))
    for z in findall(root, "zone"):
        net = net_of(z)
        for fpoly in findall(z, "filled_polygon"):
            layer = find(fpoly, "layer")[1]
            poly = [xy(p) for p in find(fpoly, "pts")[1:] if isinstance(p, list) and p[0] == "xy"]
            if len(poly) >= 3:
                items.append(ZoneFill(poly, layer, net))
    return pads, items, footprints


# ---------------------------------------------------------------- connectivity
class DSU:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, a):
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def cell(p):
    return (math.floor(p[0] / CELL), math.floor(p[1] / CELL))


def build_groups(items):
    grid = defaultdict(list)
    for i, it in enumerate(items):
        x0, y0, x1, y1 = it.bbox
        for cx in range(math.floor(x0 / CELL), math.floor(x1 / CELL) + 1):
            for cy in range(math.floor(y0 / CELL), math.floor(y1 / CELL) + 1):
                grid[(cx, cy)].append(i)

    dsu = DSU(len(items))

    def connect_point(i, p, layer):
        for j in grid.get(cell(p), ()):
            if j != i and items[j].on(layer) and items[j].hit(p):
                dsu.union(i, j)

    for i, it in enumerate(items):
        if it.kind == "track":
            for p in it.ends():
                connect_point(i, p, it.layer)
        elif it.kind == "via":
            for layer in it.layers:
                connect_point(i, it.c, layer)
                # a via can also sit on the edge of a pad, off its centre
                for j in grid.get(cell(it.c), ()):
                    if items[j].kind == "pad" and items[j].on(layer) and items[j].dist(it.c) < it.size / 2:
                        dsu.union(i, j)

    # solder pads placed on top of another pad (wire ends of the core plane)
    for i, it in enumerate(items):
        if it.kind != "pad":
            continue
        for j in grid.get(cell(it.c), ()):
            o = items[j]
            if o.kind == "pad" and o.ref != it.ref and it.layers & o.layers and o.dist(it.c) < min(it.w, it.h) / 2:
                dsu.union(i, j)

    # pads touching a zone fill: pad centre inside the fill (solid connection)
    # or a fill vertex on the pad (thermal spoke ends) or a fill edge that reaches
    # into the pad; other-net pads keep the zone clearance and do not match
    zones = [i for i, it in enumerate(items) if it.kind == "zone"]
    for i, it in enumerate(items):
        if it.kind != "pad":
            continue
        x0, y0, x1, y1 = it.bbox
        for zi in zones:
            z = items[zi]
            if not it.on(z.layer):
                continue
            if point_in_poly(it.c, z.poly) or any(
                    x0 <= v[0] <= x1 and y0 <= v[1] <= y1 and it.hit(v, ZONE_TOL) for v in z.poly) or (
                    z.bbox[0] <= x1 and x0 <= z.bbox[2] and z.bbox[1] <= y1 and y0 <= z.bbox[3]
                    and z.dist(it.c) < min(it.w, it.h) / 2):
                dsu.union(i, zi)
    return dsu, grid


def dangling_ends(items, grid):
    """Track ends that touch nothing; with the nearest copper item on that layer."""
    out = []
    for i, it in enumerate(items):
        if it.kind != "track":
            continue
        for p in it.ends():
            near = [j for j in grid.get(cell(p), ()) if j != i and items[j].on(it.layer)]
            if any(items[j].hit(p) for j in near):
                continue
            cx, cy = cell(p)
            cand = {j for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    for j in grid.get((cx + dx, cy + dy), ()) if j != i and items[j].on(it.layer)}
            best = min(cand, key=lambda j: items[j].dist(p), default=None)
            out.append((it, p, items[best] if best is not None else None,
                        items[best].dist(p) if best is not None else None))
    return out


# ---------------------------------------------------------------- report
def natural_key(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", str(s))]


def is_auto_name(net):
    return (not net) or net.startswith("Net-(") or net.startswith("unconnected-(")


def main():
    ap = argparse.ArgumentParser(description="Pad/net list from a KiCad board without schematic.")
    ap.add_argument("board", help=".kicad_pcb file")
    ap.add_argument("-o", "--prefix", default=None, help="output prefix (default: board name)")
    args = ap.parse_args()
    prefix = args.prefix or re.sub(r"\.kicad_pcb$", "", args.board)

    pads, items, footprints = load_board(args.board)
    dsu, grid = build_groups(items)

    groups = defaultdict(lambda: {"pads": [], "nets": set()})
    for i, it in enumerate(items):
        g = groups[dsu.find(i)]
        if it.net:
            g["nets"].add(it.net)
        if it.kind == "pad":
            g["pads"].append(it)

    pad_groups = [g for g in groups.values() if g["pads"]]
    pad_groups.sort(key=lambda g: min(natural_key(f"{p.ref}.{p.num}") for p in g["pads"]))
    for n, g in enumerate(pad_groups, 1):
        g["id"] = f"G{n:04d}"
    pad_group = {id(p): g for g in pad_groups for p in g["pads"]}

    def label(p):
        """Schematic label: the stored net name wins (names may join pads that
        have no copper between them yet); otherwise the copper group decides."""
        if p.net:
            return p.net
        g = pad_group[id(p)]
        if len(g["nets"]) == 1:
            return next(iter(g["nets"]))
        return g["id"] if len(g["pads"]) > 1 else ""

    with open(f"{prefix}_pads.csv", "w", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["ref", "value", "footprint", "pad", "net_board", "group", "label", "group_pad_count"])
        for p in sorted(pads, key=lambda p: (natural_key(p.ref), natural_key(p.num), p.c)):
            g = pad_group[id(p)]
            w.writerow([p.ref, p.value, p.fpid, p.num, p.net, g["id"], label(p), len(g["pads"])])

    with open(f"{prefix}_nets.csv", "w", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["group", "net_board", "pad_count", "pads"])
        for g in pad_groups:
            names = sorted((f"{p.ref}.{p.num}" for p in g["pads"]), key=natural_key)
            w.writerow([g["id"], "|".join(sorted(g["nets"])), len(names), " ".join(names)])

    # ---- console summary
    def short(g):
        names = sorted((f"{p.ref}.{p.num}" for p in g["pads"]), key=natural_key)
        return " ".join(names[:6]) + (" ..." if len(names) > 6 else "")

    def pt(p):
        return f"({p[0]:.2f}, {p[1]:.2f})"

    counts = defaultdict(int)
    for it in items:
        counts[it.kind] += 1
    print(f"footprints: {len(footprints)}, pads: {counts['pad']}, tracks/arcs: {counts['track']}, "
          f"vias: {counts['via']}, zone fills: {counts['zone']}")
    print(f"copper groups with >=2 pads: {sum(len(g['pads']) > 1 for g in pad_groups)}, "
          f"pads without any connection: {sum(len(g['pads']) == 1 and not g['nets'] for g in pad_groups)}")

    refs = defaultdict(list)
    for ref, value, x, y in footprints:
        refs[ref].append(f"{value} at {pt((x, y))}")
    dups = {r: v for r, v in refs.items() if len(v) > 1}
    if dups:
        print(f"\nDUPLICATE REFERENCE - must be fixed before syncing with a schematic ({len(dups)}):")
        for r in sorted(dups, key=natural_key):
            print(f"  {r}: " + " | ".join(dups[r]))

    conflicts = [g for g in pad_groups if len(g["nets"]) > 1]
    if conflicts:
        print(f"\nSHORT - copper connects different net names ({len(conflicts)}):")
        for g in conflicts:
            print(f"  {g['id']} [{short(g)}]: {', '.join(sorted(g['nets']))}")

    missing = [p for p in pads if not p.net and len(pad_group[id(p)]["nets"]) == 1]
    if missing:
        print(f"\nPAD WITHOUT NET - connected by copper to a named net ({len(missing)}):")
        for p in sorted(missing, key=lambda p: (natural_key(p.ref), natural_key(p.num))):
            print(f"  {p.ref}.{p.num} -> {next(iter(pad_group[id(p)]['nets']))}")

    dang = dangling_ends(items, grid)
    if dang:
        print(f"\nDANGLING TRACK END - touches nothing ({len(dang)}):")
        for t, p, near, d in sorted(dang, key=lambda x: (x[0].layer, x[1])):
            where = ""
            if near is not None:
                what = f"{near.ref}.{near.num}" if near.kind == "pad" else near.kind
                where = f", nearest: {what} {d:.2f} mm" + ("" if near.net == t.net else f" (net {near.net or '-'})")
            print(f"  {t.layer} {pt(p)} net {t.net or '-'}{where}")

    net_to_groups = defaultdict(list)
    for g in pad_groups:
        for net in g["nets"]:
            net_to_groups[net].append(g)
    splits = {n: gs for n, gs in net_to_groups.items() if len(gs) > 1}
    if splits:
        print(f"\nJOINED BY NAME ONLY - one net, several copper groups ({len(splits)}):")
        print("  (fine where the name was copied on purpose; otherwise copper is missing)")
        for n, gs in sorted(splits.items(), key=lambda kv: natural_key(kv[0])):
            print(f"  {n}: " + " | ".join(f"[{short(g)}]" for g in gs))

    print(f"\nwritten: {prefix}_pads.csv, {prefix}_nets.csv")


if __name__ == "__main__":
    main()
