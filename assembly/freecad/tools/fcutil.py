"""Shared helpers for the FreeCAD build scripts (run them through fc.sh)."""
import os
import sys
import traceback

import FreeCAD as App

TOOLS = os.path.dirname(os.path.abspath(__file__))
FCDIR = os.path.dirname(TOOLS)                      # assembly/freecad
REPO = os.path.dirname(os.path.dirname(FCDIR))      # repo root
BOARDS_DIR = os.path.join(FCDIR, "boards")
PARTS_DIR = os.path.join(FCDIR, "parts")


def args():
    return os.environ.get("FC_ARGS", "").split()


def run(main):
    """Run main() with output going to $FC_LOG, then quit FreeCAD."""
    log = open(os.environ.get("FC_LOG", "/dev/stderr"), "w", buffering=1)
    sys.stdout = sys.stderr = log
    try:
        main()
        print("DONE")
    except Exception:
        traceback.print_exc()
    finally:
        log.flush()
        os._exit(0)


def set_color(obj, rgb, transparency=0):
    """rgb in 0..255."""
    vo = obj.ViewObject
    if vo is not None:
        vo.ShapeColor = tuple(float(c) / 255 for c in rgb)
        vo.Transparency = transparency


def write_gui_document(path, visibility, bbox):
    """Add a minimal GuiDocument.xml to an FCStd saved without the GUI.

    Without it FreeCAD opens every object hidden and with a camera zoomed onto
    the origin. `visibility` maps object name -> bool; `bbox` frames an
    isometric camera.
    """
    import math
    import zipfile
    from xml.sax.saxutils import quoteattr

    vps = "".join(
        f'<ViewProvider name={quoteattr(n)} expanded="0"><Properties Count="1" TransientCount="0">'
        f'<Property name="Visibility" type="App::PropertyBool"><Bool value="{"true" if v else "false"}"/>'
        f"</Property></Properties></ViewProvider>\n"
        for n, v in visibility.items())

    # isometric view from (+1, -1, +1), world Z up on screen
    def norm(v):
        n = math.sqrt(sum(c * c for c in v))
        return [c / n for c in v]

    z = norm([1, -1, 1])
    up = norm([-z[2] * z[0], -z[2] * z[1], 1 - z[2] * z[2]])
    x = [up[1] * z[2] - up[2] * z[1], up[2] * z[0] - up[0] * z[2], up[0] * z[1] - up[1] * z[0]]
    rot = App.Matrix(x[0], up[0], z[0], 0, x[1], up[1], z[1], 0, x[2], up[2], z[2], 0, 0, 0, 0, 1)
    r = App.Rotation(rot)
    axis, angle = r.Axis, r.Angle
    c = bbox.Center
    dist = bbox.DiagonalLength * 2
    pos = [c.x + z[0] * dist, c.y + z[1] * dist, c.z + z[2] * dist]
    cam = ("OrthographicCamera {&#10;  viewportMapping ADJUST_CAMERA&#10;"
           f"  position {pos[0]:.4f} {pos[1]:.4f} {pos[2]:.4f}&#10;"
           f"  orientation {axis.x:.6f} {axis.y:.6f} {axis.z:.6f}  {angle:.6f}&#10;"
           f"  aspectRatio 1&#10;  focalDistance {dist:.4f}&#10;"
           f"  height {bbox.DiagonalLength * 1.1:.4f}&#10;&#10;}}&#10;")
    xml = ("<?xml version='1.0' encoding='utf-8'?>\n<Document SchemaVersion=\"1\" HasExpansion=\"1\">\n<Expand />\n"
           f'<ViewProviderData Count="{len(visibility)}">\n{vps}</ViewProviderData>\n'
           f'<Camera settings="{cam}"/>\n</Document>\n')

    tmp = path + ".tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename != "GuiDocument.xml":
                zout.writestr(item, zin.read(item.filename))
        zout.writestr("GuiDocument.xml", xml)
    os.replace(tmp, path)
