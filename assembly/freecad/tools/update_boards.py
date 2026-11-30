"""Import the KiCad STEP exports into assembly/freecad/boards/<name>.FCStd.

Each board file holds one App::Part called "Board" containing a single coloured
compound ("Shape"). The assemblies link to "Board", so re-running this after a
KiCad change updates every assembly that uses the board - just reopen them.
Normally run through sync_boards.sh:

    tools/export_steps.sh            # KiCad -> STEP
    tools/fc.sh update_boards.py     # STEP  -> boards/*.FCStd (all, or name ...)

The boards of this repository are exported relative to their datum (the grid
origin, on the outline's bottom-left corner), so a board's 0,0 in FreeCAD is that
corner and its bottom face is at z = 0. The Board object records where it came
from (SourcePCB, Datum, SourceFingerprint) for check_boards.py.

The PL3 boards (kicad_board.EXTERNAL) come from nanosatlab/pocat-rfi-5g in KiCad
page coordinates and are only re-imported when named.
"""
import os

import FreeCAD as App
import Part

import check_boards
import fcutil
import kicad_board

LABELS = {"adcs": "PQ_ADCS (H-bridge)"}  # default: the .kicad_pcb name


def face_colors(obj):
    n = len(obj.Shape.Faces)
    vo = obj.ViewObject
    cols = list(vo.DiffuseColor) if vo is not None else []
    if len(cols) != n:
        cols = [vo.ShapeColor if vo is not None else (0.8, 0.8, 0.8, 0.0)] * n
    return cols


def import_board(name):
    import ImportGui

    if name in kicad_board.BOARDS:
        pcb = kicad_board.BOARDS[name]
        rel = os.path.splitext(pcb)[0] + ".step"
        offset = (0, 0, 0)
        label = LABELS.get(name, os.path.splitext(os.path.basename(pcb))[0])
    else:
        rel = f"assembly/payloads/pl3/{name}.step"
        offset = kicad_board.EXTERNAL[name][1]
        pcb, label = None, name
    step = os.path.join(fcutil.REPO, rel)
    tmp = App.newDocument("tmp_import")
    ImportGui.insert(step, tmp.Name)
    shapes, colors = [], []
    for o in tmp.Objects:
        if o.TypeId != "Part::Feature" or o.Shape.isNull() or not o.Shape.Faces:
            continue
        s = o.Shape.copy()
        s.Placement = o.getGlobalPlacement()
        shapes.append(s)
        colors += face_colors(o)
    App.closeDocument(tmp.Name)

    doc = App.newDocument(name.replace("-", "_"))
    part = doc.addObject("App::Part", "Board")
    part.Label = label
    feat = doc.addObject("Part::Feature", "Shape")
    feat.Label = f"{label} (from KiCad)"
    feat.Shape = Part.makeCompound(shapes)
    feat.Placement = App.Placement(App.Vector(*offset), App.Rotation())
    part.addObject(feat)
    if feat.ViewObject is not None:
        feat.ViewObject.DiffuseColor = colors
    if pcb is not None:
        board = kicad_board.Board(os.path.join(fcutil.REPO, pcb))
        fingerprint = check_boards.step_fingerprint(step)
        if fingerprint is None:
            raise RuntimeError(f"{rel} has no fingerprint: export it with tools/export_steps.sh")
        group = "KiCad source"
        part.addProperty("App::PropertyString", "SourcePCB", group, "KiCad board this was exported from")
        part.addProperty("App::PropertyString", "Datum", group,
                         "Board 0,0 in KiCad page coordinates (grid origin)")
        part.addProperty("App::PropertyString", "SourceFingerprint", group,
                         "kicad_board.py fingerprint of the .kicad_pcb at export time")
        part.SourcePCB = pcb
        part.Datum = "{:g}, {:g}".format(*board.datum)
        part.SourceFingerprint = fingerprint
        for prop in ("SourcePCB", "Datum", "SourceFingerprint"):
            part.setEditorMode(prop, 1)  # read-only in the property editor
    doc.recompute()
    os.makedirs(fcutil.BOARDS_DIR, exist_ok=True)
    out = os.path.join(fcutil.BOARDS_DIR, f"{name}.FCStd")
    doc.saveAs(out)
    print(f"{name:18s} {len(feat.Shape.Solids):4d} solids  <- {rel}")
    App.closeDocument(doc.Name)


def main():
    known = list(kicad_board.BOARDS) + list(kicad_board.EXTERNAL)
    names = fcutil.args() or list(kicad_board.BOARDS)
    for n in names:
        if n not in known:
            raise SystemExit(f"unknown board {n}; known: {', '.join(known)}")
        import_board(n)


fcutil.run(main)
