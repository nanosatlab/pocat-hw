#!/usr/bin/env python3
"""Edit the board links inside the assembly files without opening them in FreeCAD.

FreeCAD stores, for every App::Link, the time stamp of the file it links to and
reports "Time stamp changed on link ..." when that file has been saved since.
After sync_boards.sh regenerates boards/<name>.FCStd this refreshes those stamps,
which is what *File -> Save all* would do. Only Document.xml is rewritten; every
other entry (including GuiDocument.xml with visibility and camera) is copied byte
for byte, and the assembly's own LastModifiedDate is left alone so the
assemblies that link to it don't report a change either.

A rigid sub-assembly (Assembly::AssemblyLink) holds one link per component of the
assembly file it shows, each carrying its own copy of that component's Placement.
FreeCAD only refreshes those copies when the AssemblyLink is recomputed, not when
the file is opened, so after a link is moved in Lateral.FCStd or PL1.FCStd
without FreeCAD, PocketQube.FCStd keeps showing the old position. --sync-mirrors
copies each source Placement into its mirror, which is what that recompute does.

    assembly_links.py --refresh-stamps [board ...]   (default: every board)
    assembly_links.py --sync-mirrors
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


_OBJECT = re.compile(r'(<Object name="([^"]+)"[^>]*>)(.*?)(</Object>)', re.S)
# An App::Link stores its position twice: Placement, and LinkPlacement, which is
# the one FreeCAD draws it with. Both are copied.
_PLACEMENTS = {name: re.compile(r'(<Property name="%s" type="App::PropertyPlacement"[^>]*>\s*)'
                                r'(<PropertyPlacement [^>]*/>)' % name)
               for name in ("Placement", "LinkPlacement")}
_XLINK = re.compile(r'<Property name="LinkedObject" type="App::PropertyXLink"[^>]*>\s*'
                    r'<XLink file="([^"/]+\.FCStd)" stamp="[^"]*" name="([^"]+)"/>')


def objects(xml):
    """name -> body of each object in the ObjectData section."""
    data = xml[xml.index("<ObjectData"):]
    return {m.group(2): m.group(3) for m in _OBJECT.finditer(data)}


def mirrors(xml):
    """Names of the links inside rigid AssemblyLinks, the copies FreeCAD keeps in sync."""
    names = set()
    for body in objects(xml).values():
        if not re.search(r'<Property name="Rigid" type="App::PropertyBool"[^>]*>\s*<Bool value="true"', body):
            continue
        group = re.search(r'<Property name="Group" type="App::PropertyLinkList">(.*?)</Property>', body, re.S)
        names.update(re.findall(r'<Link value="([^"]+)"/>', group.group(1)))
    return names


def sync_mirrors():
    sources = {}

    def source_body(path, name):
        if path not in sources:
            sources[path] = objects(read_xml(path))
        return sources[path][name]

    for asm in assemblies():
        names = mirrors(read_xml(asm))
        moved = []

        def edit_object(m):
            name, body = m.group(2), m.group(3)
            link = _XLINK.search(body) if name in names else None
            if not link:
                return m.group(0)
            src = source_body(os.path.join(FCDIR, link.group(1)), link.group(2))
            body2 = body
            for prop in _PLACEMENTS.values():
                new = prop.search(src).group(2)
                body2 = prop.sub(lambda p: p.group(1) + new, body2, count=1)
            if body2 != body:
                moved.append(f"{name} ({link.group(1)}:{link.group(2)})")
            return m.group(1) + body2 + m.group(4)

        def edit(xml):
            start = xml.index("<ObjectData")
            return xml[:start] + _OBJECT.sub(edit_object, xml[start:])

        if rewrite(asm, edit):
            print(f"{os.path.basename(asm)}: synced {', '.join(moved)}")


def main(argv):
    if argv == ["--sync-mirrors"]:
        sync_mirrors()
        return 0
    if argv[:1] != ["--refresh-stamps"]:
        print(__doc__, file=sys.stderr)
        return 2
    names = argv[1:] or [os.path.splitext(os.path.basename(p))[0]
                         for p in glob.glob(os.path.join(FCDIR, "boards", "*.FCStd"))]
    refresh_stamps(names)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
