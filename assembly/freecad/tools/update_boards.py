"""Import the KiCad STEP exports into assembly/freecad/boards/<name>.FCStd.

Each board file holds one App::Part called "Board" containing a single coloured
compound ("Shape"). The assemblies link to "Board", so re-running this after a
KiCad change updates every assembly that uses the board - just reopen them.

    tools/export_steps.sh            # KiCad -> STEP
    tools/fc.sh update_boards.py     # STEP  -> boards/*.FCStd (all, or name ...)

Board geometry stays in KiCad page coordinates, which is how the SolidWorks
model positioned them. `offset` compensates boards whose old STEP was exported
with a different origin, so that the placements recovered from SolidWorks hold.
"""
import os

import FreeCAD as App
import Part

import fcutil

# name: (STEP relative to repo root, origin offset [mm], label)
BOARDS = {
    "eps": ("pq_eps/PQ_EPS/PQ_EPS.step", (0, 0, 0), "PQ_EPS"),
    "adcs": ("pq_adcs/PQ_ADCS_HBridge/PQ_ADCS.step", (0, 0, 0), "PQ_ADCS (H-bridge)"),
    "ymag": ("pq_ymag_board/PQ_MAGY/PQ_MagYBoard/PQ_MagYBoard.step", (0, 0, 0), "PQ_MagYBoard"),
    "obc_comms": ("pq_obc_comms/pq_obc_comms/pq_obc_comms.step", (0, 0, 0), "pq_obc_comms"),
    "pl1": ("pq_pl1/PQ_PL1/PQ_PL1.step", (0, 0, 0), "PQ_PL1"),
    "topboard": ("pq_topboard/PQ1_TopBoard/PQ1_TopBoard.step", (-77.756, 83.274, 0), "PQ1_TopBoard"),
    "botnotsobot": ("pq_botnotsobot/PQ_Botnotsobot/PQ_Botnotsobot.step", (0, 0, 0), "PQ_Botnotsobot"),
    "botboard": ("pq_botboard/PQ_BotBoard/PQ_BotBoard.step", (0, 0, 0), "PQ_BotBoard"),
    "latboard": ("pq_latboard/PQ_Lat_Board/PQ_Lat_Board.step", (0, 0, 0), "PQ_Lat_Board"),
    # PL3 lives in nanosatlab/pocat-rfi-5g; its STEPs are committed here
    "RFI-5G_Interface": ("assembly/payloads/pl3/RFI-5G_Interface.step", (-83, 92, 0), "RFI-5G_Interface"),
    "RFI-5G_SupportFR4": ("assembly/payloads/pl3/RFI-5G_SupportFR4.step", (-123.3, 108.4, 0), "RFI-5G_SupportFR4"),
    "RFI-5G_RF_Top": ("assembly/payloads/pl3/RFI-5G_RF_Top.step", (-120, 120, 0), "RFI-5G_RF_Top"),
    "RFI-5G_RF_Bottom": ("assembly/payloads/pl3/RFI-5G_RF_Bottom.step", (-118, 113, 0), "RFI-5G_RF_Bottom"),
}


def face_colors(obj):
    n = len(obj.Shape.Faces)
    vo = obj.ViewObject
    cols = list(vo.DiffuseColor) if vo is not None else []
    if len(cols) != n:
        cols = [vo.ShapeColor if vo is not None else (0.8, 0.8, 0.8, 0.0)] * n
    return cols


def import_board(name):
    import ImportGui

    rel, offset, label = BOARDS[name]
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
    doc.recompute()
    os.makedirs(fcutil.BOARDS_DIR, exist_ok=True)
    out = os.path.join(fcutil.BOARDS_DIR, f"{name}.FCStd")
    doc.saveAs(out)
    print(f"{name:18s} {len(feat.Shape.Solids):4d} solids  <- {rel}")
    App.closeDocument(doc.Name)


def main():
    names = fcutil.args() or list(BOARDS)
    for n in names:
        if n not in BOARDS:
            raise SystemExit(f"unknown board {n}; known: {', '.join(BOARDS)}")
        import_board(n)


fcutil.run(main)
