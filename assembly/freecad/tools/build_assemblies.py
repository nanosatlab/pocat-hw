"""Generate the FreeCAD assemblies from the placements recovered from SolidWorks.

One-shot migration script: it writes the Assembly-workbench files in
assembly/freecad/ and refuses to overwrite them without --force, because from
now on the assemblies are meant to be edited in FreeCAD.

Every component is an App::Link (sub-assemblies: a rigid Assembly::AssemblyLink)
to boards/*.FCStd (KiCad exports, see update_boards.py) or parts/*.FCStd
(parametric mechanical parts, see build_parts.py). Each component is held by a
Grounded joint so nothing moves until you replace it with real joints.

The SolidWorks model is Y-up; the top-level assemblies are rotated to FreeCAD's
Z-up convention (SW +Y -> FC +Z, SW +Z -> FC -Y). Sub-assemblies keep their own
(board) frame.

    tools/fc.sh build_assemblies.py [--force]
"""
import json
import os
import re

import FreeCAD as App

import fcutil

# Built without the GUI: GUI state saved by an offscreen session made the
# top-level assemblies hang on open in FreeCAD 1.1.
FC_CONSOLE = True

# SolidWorks model (+ configuration) -> what the FreeCAD component links to.
# ("board", name) -> boards/<name>.FCStd   ("part", name) -> parts/<name>.FCStd
# ("asm", name)   -> <name>.FCStd (a sub-assembly built here)
SOURCES = {
    ("Support_Bot", None): ("part", "Support_Bot"),
    ("Support_Top", None): ("part", "Support_Top"),
    ("Battery", None): ("part", "Battery"),
    ("socket head cap screw_iso(ISO 4762 M3 x 30 - 18N)", None): ("part", "Screw_ISO4762_M3x30"),
    ("PQ-STRUCTURE-M3_Spacer_Round", "4.6"): ("part", "Spacer_M3_4.6"),
    ("PQ-STRUCTURE-M3_Spacer_Round", "2.1"): ("part", "Spacer_M3_2.1"),
    ("PQ_Screw_ISO-14580", "ISO 14580 - M2 x 20"): ("part", "Screw_ISO14580_M2x20"),
    ("PQ_Screw_ISO-14580", "ISO 14580 - M2 x 6"): ("part", "Screw_ISO14580_M2x6"),
    ("BN 20146 3233654 hexalobular socket head cap screw M2x5", "Predeterminado"): ("part", "Screw_BN20146_M2x5"),
    ("BN 20146 3233654 hexalobular socket head cap screw M2x5", "M2x4mm"): ("part", "Screw_BN20146_M2x4"),
    ("Solar_Cell_Azur", None): ("part", "Solar_Cell_Azur"),
    ("hex thin nut chamfered gradeab_iso", None): ("part", "Nut_ISO4035_M1.6"),
    ("SMT Deployment", None): ("part", "SMT_Deployment"),
    ("Screw M2x5 Deployment", None): ("part", "Screw_M2x5_Deployment"),
    ("Screw Low M2x4 Deployment", None): ("part", "Screw_Low_M2x4_Deployment"),
    ("Shoulder Screw Deployment", None): ("part", "Shoulder_Screw_Deployment"),
    ("Jumper Deployment", None): ("part", "Jumper_Deployment"),
    ("Resistencia Deployment", None): ("part", "Resistor_Deployment"),
    ("JumperTHT Deployment", None): ("part", "JumperTHT_Deployment"),
    ("Muelle Deployment", None): ("part", "Spring_Deployment"),
    ("Turret Deployment", None): ("part", "Turret_Deployment"),
    ("PivoTurret Deployment", None): ("part", "PivoTurret_Deployment"),
    ("Clip Deployment", None): ("part", "Clip_Deployment"),
    ("Antenna_comms", None): ("part", "Antenna_comms"),
    ("RFI-5G_Support_v2", None): ("part", "RFI-5G_Support_v2"),
    ("RFI-5G_RF_Antenna", None): ("part", "RFI-5G_RF_Antenna"),
    ("SMP-FS2A-860", None): ("part", "SMP-FS2A-860"),
    ("screw_iso_7380-m3x8-12_9", None): ("part", "Screw_ISO7380_M3x35"),
    ("pq_eps", None): ("board", "eps"),
    ("pq-adcs", None): ("board", "adcs"),
    ("PQ_MagYBoard", None): ("board", "ymag"),
    ("pq_obc_comms", None): ("board", "obc_comms"),
    ("pq-pl1", None): ("board", "pl1"),
    ("pq-pl1-top", None): ("board", "topboard"),
    ("pq-slider", None): ("board", "botnotsobot"),
    ("pq-bottom", None): ("board", "botboard"),
    ("PQ_Lat_Board", None): ("board", "latboard"),
    ("RFI-5G_Interface", None): ("board", "RFI-5G_Interface"),
    ("RFI-5G_SupportFR4", None): ("board", "RFI-5G_SupportFR4"),
    ("RFI-5G_RF_Top", None): ("board", "RFI-5G_RF_Top"),
    ("RFI-5G_RF_Bottom", None): ("board", "RFI-5G_RF_Bottom"),
    ("pl1", None): ("asm", "PL1"),
    ("pl3", None): ("asm", "PL3"),
    # lateral panel configurations -> three FreeCAD variants
    ("pq-lateral-assembly", "no_resistor"): ("asm", "Lateral"),
    # The satellite has one deployment panel (side 2, "antenna" / "antenna_stowed");
    # the panel left in "Default" (with the burn-wire hardware) is a plain one.
    ("pq-lateral-assembly", "Default"): ("asm", "Lateral"),
    # "antenna" is the deployed state; the deployed tape is not modelled (see README)
    ("pq-lateral-assembly", "antenna"): ("asm", "Lateral_Deploy"),
    ("pq-lateral-assembly", "antenna_stowed"): ("asm", "Lateral_Antenna"),
}

# Lateral panel variants, by SolidWorks instance in pq-lateral-assembly.
LAT_BASE = ["PQ_Lat_Board-1", "Solar_Cell_Azur-1"] + [
    f"BN 20146 3233654 hexalobular socket head cap screw M2x5-{i}" for i in (1, 6, 7, 8)]
LAT_DEPLOY = LAT_BASE + [
    f"BN 20146 3233654 hexalobular socket head cap screw M2x5-{i}" for i in (9, 10, 11)] + [
    "SMT Deployment-1", "SMT Deployment-2", "Screw M2x5 Deployment-1", "Jumper Deployment-1",
    "Jumper Deployment-2", "Resistencia Deployment-2", "Resistencia Deployment-3",
    "Muelle Deployment-1", "Shoulder Screw Deployment-1", "Turret Deployment-2",
    "JumperTHT Deployment-2"]
# The folded (stowed) shape of the tape antenna could not be recovered, so
# Antenna_comms-3 is left out; parts/Antenna_comms.FCStd holds its flat blank.
LAT_ANTENNA = LAT_DEPLOY + [
    "Clip Deployment-1", "Screw Low M2x4 Deployment-1", "hex thin nut chamfered gradeab_iso-1"]

# name: (placements.json key, label, instance filter or None, Z-up?)
ASSEMBLIES = [
    ("Lateral", "lateral", "Lateral panel", LAT_BASE, False),
    ("Lateral_Deploy", "lateral", "Lateral panel + antenna deployment", LAT_DEPLOY, False),
    ("Lateral_Antenna", "lateral", "Lateral panel + deployment + antenna retention", LAT_ANTENNA, False),
    ("PL1", "pl1", "PL1 payload", None, False),
    ("PL3", "pl3", "PL3 RFI-5G payload", None, False),
    ("PocketQube", "main", "IEEE GRSS PocketQube", None, True),
    ("PocketQube_BetaAntenna", "beta", "IEEE GRSS PocketQube - beta antenna", None, True),
]

# SolidWorks Y-up -> FreeCAD Z-up (column vectors): (x, y, z) -> (x, -z, y)
ZUP = App.Matrix(1, 0, 0, 0,
                 0, 0, -1, 0,
                 0, 1, 0, 0,
                 0, 0, 0, 1)


def source(model, config):
    return SOURCES.get((model, config)) or SOURCES[(model, None)]


def placement(R, t, zup):
    # SolidWorks: p_asm = p @ R + t  ->  column form: p_asm = R^T p + t
    m = App.Matrix(R[0][0], R[1][0], R[2][0], t[0],
                   R[0][1], R[1][1], R[2][1], t[1],
                   R[0][2], R[1][2], R[2][2], t[2],
                   0, 0, 0, 1)
    if zup:
        m = ZUP.multiply(m)
    return App.Placement(m)


def target(kind, name, opened):
    path = {"board": os.path.join(fcutil.BOARDS_DIR, f"{name}.FCStd"),
            "part": os.path.join(fcutil.PARTS_DIR, f"{name}.FCStd"),
            "asm": os.path.join(fcutil.FCDIR, f"{name}.FCStd")}[kind]
    if path not in opened:
        opened[path] = App.openDocument(path, hidden=True) if not App.listDocuments().get(
            os.path.splitext(os.path.basename(path))[0]) else App.getDocument(
            os.path.splitext(os.path.basename(path))[0])
    doc = opened[path]
    return doc.getObject({"board": "Board", "part": "Part", "asm": "Assembly"}[kind])


def build(name, key, label, only, zup, data, opened):
    import sys
    sys.path.append(os.path.join(App.getHomePath(), "Mod", "Assembly"))
    import JointObject

    out = os.path.join(fcutil.FCDIR, f"{name}.FCStd")
    doc = App.newDocument(name)
    doc.saveAs(out)  # external links need a saved owner document
    asm = doc.addObject("Assembly::AssemblyObject", "Assembly")
    asm.Type = "Assembly"
    asm.Label = label
    joints = asm.newObject("Assembly::JointGroup", "Joints")
    comps = data["assemblies"][key]["components"]
    if only is not None:
        comps = [c for c in comps if c["instance"] in only]
        missing = set(only) - {c["instance"] for c in comps}
        if missing:
            raise RuntimeError(f"{name}: instances not found: {missing}")
    for c in comps:
        kind, src = source(c["model"], c["config"])
        obj = target(kind, src, opened)
        idx = c["instance"].rpartition("-")[2]
        ident = re.sub(r"\W", "_", f"{src}_{idx}")
        if kind == "asm":
            link = asm.newObject("Assembly::AssemblyLink", ident)
            link.LinkedObject = obj
        else:
            link = asm.newObject("App::Link", ident)
            link.setLink(obj)
        link.Label = f"{src}-{idx}"
        link.Placement = placement(c["R"], c["t_mm"], zup)
        if kind == "asm":
            link.Rigid = True
        ground = joints.newObject("App::FeaturePython", "GroundedJoint")
        JointObject.GroundedJoint(ground, link)
    doc.recompute()
    doc.save()
    opened[out] = doc
    bb = asm.Shape.BoundBox
    hidden = ("App::Origin", "App::Line", "App::Plane", "App::Point")
    vis = {o.Name: o.TypeId not in hidden and not o.Name.startswith("GroundedJoint")
           for o in doc.Objects}
    fcutil.write_gui_document(out, vis, bb)
    print(f"{name:24s} {len(comps):3d} components  bbox {bb}")


def main():
    force = "--force" in fcutil.args()
    for name, *_ in ASSEMBLIES:
        p = os.path.join(fcutil.FCDIR, f"{name}.FCStd")
        if os.path.exists(p) and not force:
            raise SystemExit(f"{p} exists; rerun with --force to regenerate (this discards edits)")
    data = json.load(open(os.path.join(fcutil.TOOLS, "placements.json")))
    opened = {}
    for spec in ASSEMBLIES:
        build(*spec, data, opened)


fcutil.run(main)
