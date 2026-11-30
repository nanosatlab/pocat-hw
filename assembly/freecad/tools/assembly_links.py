#!/usr/bin/env python3
"""Edit the board links inside the assembly files without opening them in FreeCAD.

FreeCAD stores, for every App::Link, the time stamp of the file it links to and
reports "Time stamp changed on link ..." when that file has been saved since.
After sync_boards.sh regenerates boards/<name>.FCStd this refreshes those stamps,
which is what *File -> Save all* would do. Only Document.xml is rewritten; every
other entry (including GuiDocument.xml with visibility and camera) is copied byte
for byte, and the assembly's own LastModifiedDate is left alone so the
assemblies that link to it don't report a change either.

    assembly_links.py --refresh-stamps [board ...]   (default: every board)
"""
import glob
import os
import re
import sys
import zipfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
FCDIR = os.path.dirname(TOOLS)

_MODIFIED = re.compile(r'<Property name="LastModifiedDate" type="App::PropertyString"[^>]*>\s*'
                       r'<String value="([^"]*)"')


def assemblies():
    """Every FreeCAD file directly in assembly/freecad (boards/ and parts/ excluded)."""
    return sorted(glob.glob(os.path.join(FCDIR, "*.FCStd")))


def read_xml(path):
    with zipfile.ZipFile(path) as z:
        return z.read("Document.xml").decode("utf-8")


def last_modified(path):
    m = _MODIFIED.search(read_xml(path))
    if not m:
        raise RuntimeError(f"{path}: no LastModifiedDate")
    return m.group(1)


def rewrite(path, edit):
    """Apply edit(xml) -> xml to Document.xml; returns True if the file changed."""
    with zipfile.ZipFile(path) as zin:
        infos = zin.infolist()
        data = {i.filename: zin.read(i.filename) for i in infos}
    old = data["Document.xml"].decode("utf-8")
    new = edit(old)
    if new == old:
        return False
    data["Document.xml"] = new.encode("utf-8")
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w") as zout:
        for i in infos:
            zout.writestr(i, data[i.filename])
    with zipfile.ZipFile(tmp) as z:  # read it back before replacing the original
        if z.testzip() is not None or z.read("Document.xml").decode("utf-8") != new:
            os.remove(tmp)
            raise RuntimeError(f"{path}: rewritten file does not read back")
    os.replace(tmp, path)
    return True


def refresh_stamps(names):
    stamps = {}
    for n in names:
        board = os.path.join(FCDIR, "boards", f"{n}.FCStd")
        stamps[f"boards/{n}.FCStd"] = last_modified(board)
    link = re.compile(r'(<XLink file="(boards/[^"]+)" stamp=")([^"]*)(")')

    def edit(xml):
        return link.sub(lambda m: m.group(1) + stamps.get(m.group(2), m.group(3)) + m.group(4), xml)

    for asm in assemblies():
        if rewrite(asm, edit):
            print(f"refreshed link stamps in {os.path.basename(asm)}")


def main(argv):
    if argv[:1] != ["--refresh-stamps"]:
        print(__doc__, file=sys.stderr)
        return 2
    names = argv[1:] or [os.path.splitext(os.path.basename(p))[0]
                         for p in glob.glob(os.path.join(FCDIR, "boards", "*.FCStd"))]
    refresh_stamps(names)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
