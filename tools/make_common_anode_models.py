#!/usr/bin/env python3
"""Derive the 3D models of the common-anode diode arrays from the common-cathode ones.

The models D_Array_8_CommonK_P*_Standing.step are assemblies of three parts:
leads, bodies and the cathode bands. In the common-cathode array the band sits at the
top of each standing body, at the end that goes to the bus wire. For the common-anode
array the band belongs at the bottom, at the free end. This script moves the band part
as a whole, mirrored about the middle of the bodies; leads, bodies, names and colours
are kept unchanged.

  uv run --no-project --python 3.12 --with cadquery python tools/make_common_anode_models.py

Input and output: kicad/driver_board/umacore.3dshapes/. Written by Claude.
"""
import os
import sys
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf, gp_Vec
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, '..', 'kicad', 'driver_board', 'umacore.3dshapes')
PITCHES = ('P2.54mm', 'P5.08mm')


def name_of(label):
    n = TDataStd_Name()
    return n.Get().ToExtString() if label.FindAttribute(TDataStd_Name.GetID_s(), n) else ''


def zrange(shape):
    b = Bnd_Box(); BRepBndLib.Add_s(shape, b)
    return b.Get()[2], b.Get()[5]


def convert(src, dst, new_name):
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    r = STEPCAFControl_Reader(); r.SetColorMode(True); r.SetNameMode(True)
    if r.ReadFile(src) != 1:
        sys.exit('cannot read ' + src)
    r.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    free = TDF_LabelSequence(); st.GetFreeShapes(free)
    root = free.Value(1)
    comps = TDF_LabelSequence(); st.GetComponents_s(root, comps)
    parts = {}
    for i in range(1, comps.Length() + 1):
        comp = comps.Value(i); ref = TDF_Label(); st.GetReferredShape_s(comp, ref)
        parts[name_of(ref)] = (comp, ref)
    if set(parts) != {'leads', 'bodies', 'bands'}:
        sys.exit(f'{src}: expected parts leads, bodies, bands, found {sorted(parts)}')
    b0, b1 = zrange(st.GetShape_s(parts['bodies'][0]))    # placed shapes, as in the assembly
    k0, k1 = zrange(st.GetShape_s(parts['bands'][0]))
    dz = (b0 + b1) - (k0 + k1)          # mirror the band about the middle of the body
    comp, ref = parts['bands']
    old_loc = st.GetLocation_s(comp)    # keep the band placement, add the shift on top
    st.RemoveComponent(comp)
    t = gp_Trsf(); t.SetTranslation(gp_Vec(0, 0, dz))
    st.AddComponent(root, ref, TopLoc_Location(t).Multiplied(old_loc))
    st.UpdateAssemblies()
    TDataStd_Name.Set_s(root, TCollection_ExtendedString(new_name))
    w = STEPCAFControl_Writer(); w.SetColorMode(True); w.SetNameMode(True)
    w.Transfer(doc, STEPControl_AsIs)
    w.Write(dst)
    print(f'{os.path.basename(dst)}: bodies z {b0:.2f}..{b1:.2f}, band z {k0:.2f}..{k1:.2f} -> '
          f'{k0 + dz:.2f}..{k1 + dz:.2f}')


def main():
    for p in PITCHES:
        src = os.path.join(DIR, f'D_Array_8_CommonK_{p}_Standing.step')
        name = f'D_Array_8_CommonA_{p}_Standing'
        convert(src, os.path.join(DIR, name + '.step'), name)


if __name__ == '__main__':
    main()
