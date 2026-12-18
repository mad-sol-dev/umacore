#!/usr/bin/env python3
"""Adapt KiCad THT 3D models to the lead pitch of the traced footprints.

The bodies and the lead ends (bend, vertical part, tip) are taken from the
KiCad library models unchanged and only moved; the straight lead pieces in
between are added. Face colours are carried over.

  uv run --no-project --python 3.12 --with cadquery python tools/fix_tht_models.py

Source models: $KICAD10_3DMODEL_DIR (default below), output to
kicad/driver_board/umacore.3dshapes/<footprint name>.step.
"""
import os, sys
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.TDF import TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.TopAbs import TopAbs_FACE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS_Compound, TopoDS
from OCP.BRep import BRep_Builder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeSphere
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.gp import gp_Pnt, gp_Vec, gp_Trsf, gp_Ax2, gp_Dir
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Torus, GeomAbs_Cylinder

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'kicad', 'driver_board', 'umacore.3dshapes')
LIB3D = os.environ.get('KICAD10_3DMODEL_DIR', os.path.expanduser('~/Dokumente/kicad/lib/kicad-packages3D'))

# (source model, output name = footprint name, old pitch, new pitch, kind)
JOBS = [
    ('Capacitor_THT.3dshapes/CP_Axial_L18.0mm_D6.5mm_P25.00mm_Horizontal.step',
     'CP_Axial_L18.0mm_D6.5mm_P23.30mm_Horizontal', 25.00, 23.30, 'axial'),
    ('Resistor_THT.3dshapes/R_Axial_DIN0207_L6.3mm_D2.5mm_P15.24mm_Horizontal.step',
     'R_Axial_DIN0207_L6.3mm_D2.5mm_P12.70mm_Horizontal', 15.24, 12.70, 'axial'),
    ('Resistor_THT.3dshapes/R_Axial_DIN0516_L15.5mm_D5.0mm_P20.32mm_Horizontal.step',
     'R_Axial_DIN0516_L15.5mm_D5.0mm_P23.50mm_Horizontal', 20.32, 23.50, 'axial'),
    ('Capacitor_THT.3dshapes/C_Disc_D6.0mm_W2.5mm_P5.00mm.step',
     'C_Disc_D6.0mm_W2.5mm_P6.30mm', 5.00, 6.30, 'disc'),
]
BIG = 100.0


def faces(shape):
    out = []; e = TopExp_Explorer(shape, TopAbs_FACE)
    while e.More():
        out.append(TopoDS.Face_s(e.Current())); e.Next()
    return out


def bbox(shape):
    b = Bnd_Box(); BRepBndLib.Add_s(shape, b); return b.Get()


def load(path):
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    r = STEPCAFControl_Reader(); r.SetColorMode(True); r.SetNameMode(True)
    if r.ReadFile(path) != 1:
        sys.exit('cannot read ' + path)
    r.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    labels = TDF_LabelSequence(); st.GetFreeShapes(labels)
    shape = st.GetShape_s(labels.Value(1))
    cols = []
    for f in faces(shape):
        c = Quantity_Color(); col = None
        for t in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
            if ct.GetColor(f, t, c):
                col = (c.Red(), c.Green(), c.Blue()); break
        cols.append((f, col))
    return shape, cols


def box(x0, y0, z0, x1, y1, z1):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()


class Piece:
    """A solid with one colour per face (lists in face exploration order)."""
    def __init__(self, shape, colors):
        self.shape, self.colors = shape, colors

    def moved(self, dx=0.0, dy=0.0, dz=0.0):
        t = gp_Trsf(); t.SetTranslation(gp_Vec(dx, dy, dz))
        return Piece(BRepBuilderAPI_Transform(self.shape, t, True).Shape(), self.colors)


def boolean(src, src_cols, tool, op, default):
    algo = (BRepAlgoAPI_Common if op == 'common' else BRepAlgoAPI_Cut)(src, tool)
    res = algo.Shape()
    pairs = []
    for f, c in src_cols:
        pairs.append((f, c))
        it = algo.Modified(f)
        for m in it:
            pairs.append((m, c))
    out = []
    for rf in faces(res):
        col = default
        for f, c in pairs:
            if c is not None and rf.IsSame(f):
                col = c; break
        out.append(col)
    return Piece(res, out)


def lead(p0, p1, r, color):
    """Straight lead piece from p0 to p1 with spheres at both ends."""
    v = gp_Vec(gp_Pnt(*p0), gp_Pnt(*p1)); h = v.Magnitude()
    parts = [BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*p0), gp_Dir(v)), r, h).Shape(),
             BRepPrimAPI_MakeSphere(gp_Pnt(*p0), r).Shape(),
             BRepPrimAPI_MakeSphere(gp_Pnt(*p1), r).Shape()]
    return [Piece(s, [color] * len(faces(s))) for s in parts]


def lead_params(shape):
    """Lead radius and axis height from the horizontal lead cylinders."""
    best = None
    for f in faces(shape):
        s = BRepAdaptor_Surface(f)
        if s.GetType() == GeomAbs_Cylinder:
            cyl = s.Cylinder(); d = cyl.Axis().Direction()
            if abs(d.X()) > 0.99:
                r = cyl.Radius(); z = cyl.Axis().Location().Z()
                if best is None or r < best[0]:
                    best = (r, z)
    return best


def axial(shape, cols, p_old, p_new, lead_col):
    r, zc = lead_params(shape)
    # scan thin slices along x: straight lead = only the lead circle around zc,
    # bend = reaches further down, body = wider than the lead
    step = 0.05
    straight, wide = [], []
    x = 0.0
    while x < p_old:
        sec = BRepAlgoAPI_Common(shape, box(x, -BIG, -BIG, x + step, BIG, BIG)).Shape()
        if faces(sec):
            b = bbox(sec)
            if b[4] - b[1] > 3 * r:
                wide.append(x)
            elif b[2] > zc - r - 0.02:
                straight.append(x)
        x += step
    bend_l = min(s for s in straight if s < p_old / 2)
    bend_r = max(s for s in straight if s > p_old / 2) + step
    b0, b1 = wide[0] - step, wide[-1] + 2 * step
    d = p_new - p_old
    cutl, cutr = bend_l + 0.05, bend_r - 0.05
    left = boolean(shape, cols, box(-BIG, -BIG, -BIG, cutl, BIG, BIG), 'common', lead_col)
    right = boolean(shape, cols, box(cutr, -BIG, -BIG, BIG, BIG, BIG), 'common', lead_col).moved(d)
    body = boolean(shape, cols, box(b0, -BIG, -BIG, b1, BIG, BIG), 'common', lead_col).moved(d / 2)
    nb0, nb1 = b0 + d / 2, b1 + d / 2
    if not (cutl < nb0 and nb1 < cutr + d):
        sys.exit('new pitch too short for these leads')
    pieces = [left, right, body]
    pieces += lead((cutl - 0.02, 0, zc), (nb0 + 0.3, 0, zc), r, lead_col)
    pieces += lead((nb1 - 0.3, 0, zc), (cutr + d + 0.02, 0, zc), r, lead_col)
    print(f'   lead r={r:.2f} z={zc:.2f}, body x {b0:.2f}..{b1:.2f} -> {nb0:.2f}..{nb1:.2f}, '
          f'bends end {bend_l:.2f} / start {bend_r:.2f}')
    return pieces


def disc(shape, cols, p_old, p_new, lead_col, r=0.25, z_up=1.0, z_low=0.25):
    d = p_new - p_old
    w = r + 0.02
    cols_l = [box(x - w, -w, -BIG, x + w, w, z_up) for x in (0.0, p_old)]
    upper = boolean(shape, cols, cols_l[0], 'cut', lead_col)
    upper = boolean(upper.shape, list(zip(faces(upper.shape), upper.colors)), cols_l[1], 'cut', lead_col)
    lows = [boolean(shape, cols, box(x - w, -w, -BIG, x + w, w, z_low), 'common', lead_col) for x in (0.0, p_old)]
    pieces = [upper.moved(d / 2), lows[0], lows[1].moved(d)]
    for x_top, x_bot in ((d / 2, 0.0), (p_old + d / 2, p_new)):
        pieces += lead((x_top, 0, z_up + 0.02), (x_bot, 0, z_low - 0.02), r, lead_col)
    print(f'   body centre {p_old/2:.2f} -> {p_new/2:.2f}, leads bent between z {z_low} and {z_up}')
    return pieces


def save(pieces, path, name):
    comp = TopoDS_Compound(); bld = BRep_Builder(); bld.MakeCompound(comp)
    for p in pieces:
        bld.Add(comp, p.shape)
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    main = st.AddShape(comp, False)
    TDataStd_Name.Set_s(main, TCollection_ExtendedString(name))
    for p in pieces:
        for f, c in zip(faces(p.shape), p.colors):
            if c is None:
                continue
            sub = st.AddSubShape(main, f)
            if sub.IsNull():
                continue
            ct.SetColor(sub, Quantity_Color(c[0], c[1], c[2], Quantity_TOC_RGB),
                        XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    w = STEPCAFControl_Writer(); w.SetColorMode(True); w.SetNameMode(True)
    w.Transfer(doc, STEPControl_AsIs)
    w.Write(path)


def main():
    os.makedirs(OUT, exist_ok=True)
    for src, name, p_old, p_new, kind in JOBS:
        print(name)
        shape, cols = load(os.path.join(LIB3D, src))
        # lead colour: colour of the face with the lowest point (a lead tip)
        lead_col = min(cols, key=lambda fc: bbox(fc[0])[2])[1]
        pieces = (axial if kind == 'axial' else disc)(shape, cols, p_old, p_new, lead_col)
        path = os.path.join(OUT, name + '.step')
        save(pieces, path, name)
        print('   ->', os.path.normpath(path))


if __name__ == '__main__':
    main()
