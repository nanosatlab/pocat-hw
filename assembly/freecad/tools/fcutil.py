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
