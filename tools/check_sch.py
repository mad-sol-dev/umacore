"""Overlap check: symbol boxes and estimated label boxes must not intersect."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sch_sync import Schematic, find, unq, lib_bbox, inst_geometry
CW, TH = 1.0, 1.27
sch = Schematic(sys.argv[1]); emb = sch.embedded()
boxes = []
for inst in sch.instances():
    ls = emb[unq(find(inst, "lib_id")[1])]
    X, Y, rot, mir, unit, st = inst_geometry(sch, inst, ls)
    x0, y0, x1, y1 = lib_bbox(ls, unit, st)
    boxes.append((sch.ref_of(inst), X + x0, Y - y1, X + x1, Y - y0))
for c in sch.root:
    if isinstance(c, list) and c and c[0] in ("label", "global_label"):
        at = find(c, "at"); x, y, a = float(at[1]), float(at[2]), at[3]
        w = len(unq(c[1])) * CW + (2.5 if c[0] == "global_label" else 0)
        bx = {"0": (x, y - TH, x + w, y), "180": (x - w, y - TH, x, y),
              "90": (x - TH, y - w, x, y), "270": (x - TH, y, x, y + w)}[a]
        boxes.append(("label " + unq(c[1]), *bx))
hits = []
for i in range(len(boxes)):
    a = boxes[i]
    for b in boxes[i + 1:]:
        if a[1] < b[3] - 0.05 and b[1] < a[3] - 0.05 and a[2] < b[4] - 0.05 and b[2] < a[4] - 0.05:
            if a[0].startswith("label") and b[0].startswith("label"):
                # labels on adjacent pins are 2.54 apart: real overlap only if same row
                if (a[3] - a[1]) > (a[4] - a[2]) and (b[3] - b[1]) > (b[4] - b[2]) and abs(a[4] - b[4]) > 0.5:
                    continue
            hits.append((a[0], b[0]))
print(len(hits), "overlaps"); [print(" ", h) for h in hits[:40]]
