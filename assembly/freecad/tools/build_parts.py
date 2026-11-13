"""Create the mechanical (non-PCB) parts as parametric FreeCAD documents.

These replace SolidWorks parts whose geometry could not be carried over (it is
stored as Parasolid, which FreeCAD cannot read). They are rebuilt from Part
primitives + booleans using the bounding boxes recorded in the SolidWorks
assemblies and the part previews, so they are *approximations*: overall size,
mounting holes and local origin match the originals, fine detail does not.
Edit them directly in FreeCAD afterwards (change Length/Radius/Placement of the
primitives in the tree); this script will not overwrite an existing file unless
called with --force.

Each file holds one App::Part called "Part"; the assemblies link to it. Every
part keeps the SolidWorks local frame (most are Y-up), so the recovered
placements apply unchanged.

    tools/fc.sh build_parts.py [--force] [name ...]
"""
import math
import os

import FreeCAD as App
import Part

import fcutil

V = App.Vector
ALU = (190, 194, 200)
STEEL = (90, 92, 96)
BLACK = (30, 30, 30)
FR4 = (40, 90, 50)
GOLD = (212, 175, 55)


class Builder:
    def __init__(self, doc):
        self.doc = doc

    def _rot(self, axis):
        return App.Rotation(V(0, 0, 1), V(*axis))

    def box(self, name, x0, y0, z0, dx, dy, dz):
        o = self.doc.addObject("Part::Box", name)
        o.Length, o.Width, o.Height = dx, dy, dz
        o.Placement.Base = V(x0, y0, z0)
        return o

    def cyl(self, name, r, h, base=(0, 0, 0), axis=(0, 0, 1)):
        o = self.doc.addObject("Part::Cylinder", name)
        o.Radius, o.Height = r, h
        o.Placement = App.Placement(V(*base), self._rot(axis))
        return o

    def prism(self, name, circumradius, h, base=(0, 0, 0), axis=(0, 0, 1)):
        o = self.doc.addObject("Part::Prism", name)
        o.Polygon, o.Circumradius, o.Height = 6, circumradius, h
        o.Placement = App.Placement(V(*base), self._rot(axis))
        return o

    def fuse(self, name, objs):
        if len(objs) == 1:
            return objs[0]
        o = self.doc.addObject("Part::MultiFuse", name)
        o.Shapes = objs
        o.Refine = True
        return o

    def cut(self, name, base, tools):
        o = self.doc.addObject("Part::Cut", name)
        o.Base = base
        o.Tool = self.fuse(name + "_tools", tools)
        o.Refine = True
        return o


# ---------------------------------------------------------------------------
# Part definitions. Comments give the SolidWorks bounding box [mm] that the
# shape reproduces.
# ---------------------------------------------------------------------------

def support_bot(b):
    # bbox x 0..46, y 0..22.7, z -46..0. Battery compartment: 16 mm block,
    # Ø6 bosses up to 22.7 carrying the M3 stack screws at ±16.5 mm.
    c = (23, -23)
    block = b.box("Block", 0, 0, -46, 46, 16, 46)
    bosses = [b.cyl(f"Boss{i}", 3, 6.7, (c[0] + sx * 16.5, 16, c[1] + sz * 16.5), (0, 1, 0))
              for i, (sx, sz) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)])]
    body = b.fuse("Body", [block] + bosses)
    pocket = b.box("BatteryPocket", c[0] - 18.85, 2.5, c[1] - 0.8 - 18.2, 37.7, 10.8, 36.4)
    window = b.box("SideWindow", -1, 5, c[1] - 14, 6, 6, 28)
    holes = [b.cyl(f"M3Hole{i}", 1.6, 24, (c[0] + sx * 16.5, -1, c[1] + sz * 16.5), (0, 1, 0))
             for i, (sx, sz) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)])]
    m2 = [b.cyl(f"M2Hole{i}", 1.1, 18, (x, -1, z), (0, 1, 0))
          for i, (x, z) in enumerate([(13, -2), (33, -2), (2, -16), (2, -30), (44, -16), (44, -30)])]
    return b.cut("Support_Bot", body, [pocket, window] + holes + m2), ALU


def support_top(b):
    # bbox x,z ±23, y 0..7. Frame plate with large opening and corner blocks.
    plate = b.box("Plate", -23, 0, -23, 46, 3, 46)
    blocks = [b.box(f"Corner{i}", sx * 23 - (6 if sx > 0 else 0), 3, sz * 23 - (6 if sz > 0 else 0), 6, 4, 6)
              for i, (sx, sz) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)])]
    body = b.fuse("Body", [plate] + blocks)
    opening = b.cyl("Opening", 19, 9, (0, -1, 0), (0, 1, 0))
    holes = [b.cyl(f"M3Hole{i}", 1.6, 9, (sx * 16.5, -1, sz * 16.5), (0, 1, 0))
             for i, (sx, sz) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)])]
    return b.cut("Support_Top", body, [opening] + holes), ALU


def rfi_support_v2(b):
    # bbox x,z ±23, y -3.75..7. PL3 frame: plate, corner posts, lower lip.
    plate = b.box("Plate", -23, 0, -23, 46, 3, 46)
    posts = [b.box(f"Post{i}", sx * 23 - (7 if sx > 0 else 0), 3, sz * 23 - (7 if sz > 0 else 0), 7, 4, 7)
             for i, (sx, sz) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)])]
    lip = b.cut("Lip", b.box("LipOuter", -20, -3.75, -20, 40, 3.75, 40),
                [b.box("LipInner", -18, -4, -18, 36, 4.5, 36)])
    body = b.fuse("Body", [plate, lip] + posts)
    window = b.box("Window", -17, -1, -17, 34, 5, 34)
    holes = [b.cyl(f"M3Hole{i}", 1.6, 12, (sx * 16.5, -4, sz * 16.5), (0, 1, 0))
             for i, (sx, sz) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)])]
    return b.cut("RFI-5G_Support_v2", body, [window] + holes), ALU


def rfi_rf_antenna(b):
    # bbox x,y 0..40, z 0..0.3. Patch-antenna sheet with the 4 stack holes.
    sheet = b.box("Sheet", 0, 0, 0, 40, 40, 0.3)
    holes = [b.cyl(f"Hole{i}", 1.6, 1, (x, y, -0.5)) for i, (x, y) in
             enumerate([(3.5, 3.5), (36.5, 3.5), (36.5, 36.5), (3.5, 36.5)])]
    return b.cut("RFI-5G_RF_Antenna", sheet, holes), FR4


def battery(b):
    # bbox x ±18.35, y 0..9.8, z ±17.7. LP14430-style pouch, rounded long edges.
    core = b.box("Core", -18.35 + 4.9, 0, -17.7, 36.7 - 9.8, 9.8, 35.4)
    ends = [b.cyl(f"Edge{i}", 4.9, 35.4, (x, 4.9, -17.7)) for i, x in enumerate([-18.35 + 4.9, 18.35 - 4.9])]
    return b.fuse("Battery", [core] + ends), (190, 190, 0)


def screw_iso4762_m3x30(b):
    # bbox x 0..33, y,z ±2.75. Axis +X, head at x 0..3, shank 3..33.
    head = b.cyl("Head", 2.75, 3, (0, 0, 0), (1, 0, 0))
    shank = b.cyl("Shank", 1.5, 30, (3, 0, 0), (1, 0, 0))
    socket = b.prism("Socket", 1.44, 1.6, (-0.1, 0, 0), (1, 0, 0))
    return b.cut("ISO4762_M3x30", b.fuse("Body", [head, shank]), [socket]), STEEL


def spacer(h):
    def build(b):
        # bbox x,z ±3, y 0..h. Round M3 spacer.
        body = b.cyl("Body", 3, h, (0, 0, 0), (0, 1, 0))
        hole = b.cyl("Hole", 1.6, h + 2, (0, -1, 0), (0, 1, 0))
        return b.cut(f"Spacer_M3_{h}", body, [hole]), ALU
    return build


def screw_iso14580(length):
    def build(b):
        # bbox x,z ±1.9, y 0..L+1.55. Axis +Y: tip at y=0, head L..L+1.55.
        shank = b.cyl("Shank", 1.0, length, (0, 0, 0), (0, 1, 0))
        head = b.cyl("Head", 1.9, 1.55, (0, length, 0), (0, 1, 0))
        socket = b.prism("Socket", 0.8, 0.9, (0, length + 0.75, 0), (0, 1, 0))
        return b.cut(f"ISO14580_M2x{length}", b.fuse("Body", [shank, head]), [socket]), STEEL
    return build


def screw_bn20146(length):
    def build(b):
        # bbox x -1.27..L, y,z ±2. Low-head cap screw, axis +X, head at x<0.
        head = b.cyl("Head", 2.0, 1.27, (-1.27, 0, 0), (1, 0, 0))
        shank = b.cyl("Shank", 1.0, length, (0, 0, 0), (1, 0, 0))
        socket = b.prism("Socket", 0.8, 0.8, (-1.37, 0, 0), (1, 0, 0))
        return b.cut(f"BN20146_M2x{length}", b.fuse("Body", [head, shank]), [socket]), STEEL
    return build


def solar_cell_azur(b):
    # bbox x 3.785..45.495, y 56.195..89.205, z -0.05..0.57. Cropped-corner cell.
    cell = b.box("Cell", 3.785, 56.195, -0.05, 41.71, 33.01, 0.62)
    crop = 3.0  # leg of the cropped corner triangle
    side = crop * math.sqrt(2)
    corners = []
    for i, (x, y) in enumerate([(3.785, 56.195), (3.785, 89.205)]):
        # square rotated 45 deg, centred on the cell corner
        c = b.box(f"Crop{i}", 0, 0, 0, side, side, 2)
        c.Placement = App.Placement(V(x, y - crop, -1), App.Rotation(V(0, 0, 1), 45))
        corners.append(c)
    return b.cut("Solar_Cell_Azur", cell, corners), (20, 30, 90)


def nut_iso4035_m1_6(b):
    # ISO 4035 M1.6 thin nut: s=3.2, m=1.0. Axis +Z, z 0..1.
    body = b.prism("Hex", 3.2 / math.sqrt(3), 1.0)
    hole = b.cyl("Hole", 0.8, 2, (0, 0, -0.5))
    return b.cut("ISO4035_M1.6", body, [hole]), STEEL


def smt_spacer(b):
    # Würth WA-SMSI 9774010151R SMT spacer (approx.): flange + body, axis +Z.
    flange = b.cyl("Flange", 2.2, 0.3)
    body = b.cyl("Body", 1.6, 0.7, (0, 0, 0.3))
    hole = b.cyl("Hole", 0.8, 2, (0, 0, -0.5))
    return b.cut("SMT_Deployment", b.fuse("Spacer", [flange, body]), [hole]), STEEL


def socket_screw_m2(length, head_h, name):
    def build(b):
        # McMaster socket head screw, axis Z: head z 0..head_h, shank z -L..0.
        head = b.cyl("Head", 1.9, head_h)
        shank = b.cyl("Shank", 1.0, length, (0, 0, -length))
        socket = b.prism("Socket", 0.8, head_h, (0, 0, head_h * 0.4))
        return b.cut(name, b.fuse("Body", [head, shank]), [socket]), STEEL
    return build


def shoulder_screw(b):
    # Shoulder screw at the antenna pivot (approx.), axis Z.
    head = b.cyl("Head", 2.0, 1.0)
    shoulder = b.cyl("Shoulder", 1.25, 2.0, (0, 0, -2.0))
    thread = b.cyl("Thread", 0.8, 2.0, (0, 0, -4.0))
    return b.fuse("Shoulder_Screw_Deployment", [head, shoulder, thread]), STEEL


def jumper(b):
    # Harwin S1731-46R SMT jumper/test clip: bbox x ±3.43, y 0..2.54, z ±1.27.
    # Tinned strap (t=0.25) with two solder feet and a flat pick-up top.
    t, w = 0.25, 2.54
    top = b.box("PickUpTop", -1.6, 1.6, -w / 2, 3.2, 0.94, w)
    walls = [b.box(f"Wall{i}", x, 0, -w / 2, t, 2.54, w) for i, x in enumerate([-1.85, 1.6])]
    feet = [b.box(f"Foot{i}", x, 0, -w / 2, 1.58, t, w) for i, x in enumerate([-3.43, 1.85])]
    return b.fuse("Jumper_Deployment", [top] + walls + feet), (200, 200, 205)


def resistor(b):
    # Ohmite WHA5R0FET burn resistor: bbox x ±3.406, y -1.5..1.27, z ±1.27.
    # Dark cylindrical body along X with leads bent down at both ends.
    body = b.cyl("Body", 1.27, 6.0, (-3.0, 0, 0), (1, 0, 0))
    stubs = [b.cyl(f"Stub{i}", 0.25, 0.41, (x, 0, 0), (1, 0, 0)) for i, x in enumerate([-3.406, 3.0])]
    legs = [b.cyl(f"Leg{i}", 0.25, 1.5, (x, -1.5, 0), (0, 1, 0)) for i, x in enumerate([-3.156, 3.156])]
    return b.fuse("Resistor_Deployment", [body] + stubs + legs), (60, 60, 65)


def jumper_tht(b):
    # bbox x ±2.455, y 0..4.455, z ±0.455. U-shaped wire link.
    r = 0.455
    legs = [b.cyl(f"Leg{i}", r, 4.0, (x, 0, 0), (0, 1, 0)) for i, x in enumerate([-2.0, 2.0])]
    top = b.cyl("Bridge", r, 4.0, (-2.0, 4.0, 0), (1, 0, 0))
    return b.fuse("JumperTHT_Deployment", legs + [top]), (200, 200, 200)


def spring(b):
    # McMaster 5108N98 extension spring: bbox x -6.68..6.75, OD 4.6. Axis X.
    doc = b.doc
    wire_r, coil_r, length = 0.25, 2.05, 13.43
    x0 = -6.68 + wire_r
    to_x = App.Rotation(V(0, 0, 1), V(1, 0, 0))   # helix axis Z -> X
    helix = doc.addObject("Part::Helix", "Helix")
    helix.Pitch, helix.Height, helix.Radius = 2 * wire_r + 0.05, length - 2 * wire_r, coil_r
    helix.Placement = App.Placement(V(x0, 0, 0), to_x)
    profile = doc.addObject("Part::Circle", "Wire")
    profile.Radius = wire_r
    # wire cross-section at the helix start, normal to the (nearly circumferential) tangent
    profile.Placement = App.Placement(V(x0, 0, 0), to_x).multiply(
        App.Placement(V(coil_r, 0, 0), App.Rotation(V(0, 0, 1), V(0, 1, 0))))
    sweep = doc.addObject("Part::Sweep", "Spring_Deployment")
    sweep.Sections = [profile]
    sweep.Spine = (helix, [])
    sweep.Solid, sweep.Frenet = True, True
    return sweep, (180, 180, 185)


def turret(b):
    # bbox x,z ±2, y 0..5.085. Pivot turret: stem + three discs (from preview).
    stem = b.cyl("Stem", 1.0, 5.085, (0, 0, 0), (0, 1, 0))
    discs = [b.cyl(f"Disc{i}", 2.0, h, (0, y, 0), (0, 1, 0))
             for i, (y, h) in enumerate([(1.6, 0.8), (2.8, 0.8), (4.0, 1.085)])]
    return b.fuse("Turret_Deployment", [stem] + discs), ALU


def pivot_turret(b):
    # bbox x,z ±1.19, y 0..5.33.
    return b.cyl("PivoTurret_Deployment", 1.19, 5.33, (0, 0, 0), (0, 1, 0)), ALU


def clip(b):
    # Antenna retention clip (approx.): U-bent strip 6 x 2.6 mm, Ø1.8 hole.
    # Width chosen so the stowed panel matches the SolidWorks envelope.
    t, w = 0.3, 2.6
    upper = b.box("Upper", 0, 0, 1.7, 6, w, t)
    lower = b.box("Lower", 0, 0, 0, 6, w, t)
    bend = b.cut("Bend", b.cyl("BendOuter", 1.0, w, (6, 0, 1.0), (0, 1, 0)),
                 [b.cyl("BendInner", 0.7, w + 2, (6, -1, 1.0), (0, 1, 0)),
                  b.box("BendHalf", 3, -1, -1, 3, w + 2, 4)])
    hole = b.cyl("Hole", 0.9, 4, (2.5, w / 2, -1))
    return b.cut("Clip_Deployment", b.fuse("Body", [upper, lower, bend]), [hole]), STEEL


def antenna_comms(b):
    # Ti-6Al-4V tape, flat blank from the SolidWorks cut list: 94.397 x 4 x 0.2,
    # two Ø2 holes, two R1 bends (stowed shape not recoverable - see README).
    tape = b.box("Tape", 0, -2, 0, 94.397, 4, 0.2)
    holes = [b.cyl(f"Hole{i}", 1.0, 1, (x, 0, -0.5)) for i, x in enumerate([2.0, 94.397 - 2.0])]
    return b.cut("Antenna_comms", tape, holes), (150, 150, 155)


def smp_connector(b):
    # SMP-FS2A-860: bbox x 0..6.45, y,z ±1.615. Axis +X.
    return b.cyl("SMP-FS2A-860", 1.615, 6.45, (0, 0, 0), (1, 0, 0)), GOLD


def screw_iso7380_m3(b):
    # bbox x,y ±2.85, z -35..1.65 (as modelled in SolidWorks). Button head.
    head = b.doc.addObject("Part::Sphere", "Head")
    head.Radius, head.Angle1 = 2.85, 0
    head.Placement.Base = V(0, 0, -1.2)
    cap = b.cut("HeadCap", head, [b.box("HeadClip", -3, -3, -5, 6, 6, 5)])
    shank = b.cyl("Shank", 1.5, 35, (0, 0, -35))
    return b.fuse("ISO7380_M3x35", [cap, shank]), STEEL


PARTS = {
    "Support_Bot": support_bot,
    "Support_Top": support_top,
    "RFI-5G_Support_v2": rfi_support_v2,
    "RFI-5G_RF_Antenna": rfi_rf_antenna,
    "Battery": battery,
    "Screw_ISO4762_M3x30": screw_iso4762_m3x30,
    "Spacer_M3_4.6": spacer(4.6),
    "Spacer_M3_2.1": spacer(2.1),
    "Screw_ISO14580_M2x20": screw_iso14580(20),
    "Screw_ISO14580_M2x6": screw_iso14580(6),
    "Screw_BN20146_M2x5": screw_bn20146(5),
    "Screw_BN20146_M2x4": screw_bn20146(4),
    "Solar_Cell_Azur": solar_cell_azur,
    "Nut_ISO4035_M1.6": nut_iso4035_m1_6,
    "SMT_Deployment": smt_spacer,
    "Screw_M2x5_Deployment": socket_screw_m2(5, 2.0, "Screw_M2x5_Deployment"),
    "Screw_Low_M2x4_Deployment": socket_screw_m2(4, 1.3, "Screw_Low_M2x4_Deployment"),
    "Shoulder_Screw_Deployment": shoulder_screw,
    "Jumper_Deployment": jumper,
    "Resistor_Deployment": resistor,
    "JumperTHT_Deployment": jumper_tht,
    "Spring_Deployment": spring,
    "Turret_Deployment": turret,
    "PivoTurret_Deployment": pivot_turret,
    "Clip_Deployment": clip,
    "Antenna_comms": antenna_comms,
    "SMP-FS2A-860": smp_connector,
    "Screw_ISO7380_M3x35": screw_iso7380_m3,
}


def build(name, fn):
    doc = App.newDocument(name.replace("-", "_").replace(".", "_"))
    final, color = fn(Builder(doc))
    final.Label = name
    part = doc.addObject("App::Part", "Part")
    part.Label = name
    part.addObject(final)
    doc.recompute()
    bad = [o.Label for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    if bad or final.Shape.isNull():
        raise RuntimeError(f"{name}: recompute failed for {bad}")
    fcutil.set_color(final, color)
    out = os.path.join(fcutil.PARTS_DIR, f"{name}.FCStd")
    doc.saveAs(out)
    bb = final.Shape.BoundBox
    App.closeDocument(doc.Name)
    print(f"{name:28s} x[{bb.XMin:7.2f},{bb.XMax:7.2f}] y[{bb.YMin:7.2f},{bb.YMax:7.2f}] z[{bb.ZMin:7.2f},{bb.ZMax:7.2f}]")


def main():
    a = fcutil.args()
    force = "--force" in a
    names = [x for x in a if x != "--force"] or list(PARTS)
    os.makedirs(fcutil.PARTS_DIR, exist_ok=True)
    for n in names:
        if os.path.exists(os.path.join(fcutil.PARTS_DIR, f"{n}.FCStd")) and not force:
            print(f"{n:28s} exists, skipped (use --force to rebuild)")
            continue
        build(n, PARTS[n])


fcutil.run(main)
