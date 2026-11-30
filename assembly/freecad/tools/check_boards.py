#!/usr/bin/env python3
"""Check that the FreeCAD boards match their KiCad projects (plain Python, no FreeCAD).

For every board in kicad_board.BOARDS it reports:
  datum    the grid origin sits on the outline's bottom-left corner (the board's 0,0)
  STEP     <project>/<board>.step was exported from the current .kicad_pcb
  FreeCAD  assembly/freecad/boards/<name>.FCStd was imported from that export

"Current" is judged by kicad_board.Board.fingerprint(): routing, zones, silkscreen and
reference designators don't count, so only changes that move geometry make a board
stale. export_steps.sh writes the fingerprint into the STEP header, update_boards.py
copies it into the FreeCAD file.

    check_boards.py [name ...]           report; exit 1 if anything needs attention
    check_boards.py --staged [name ...]  check the versions staged for commit
    check_boards.py --warn ...           print problems only, always exit 0 (git hook)
    check_boards.py --datum name ...     datum check only (used by export_steps.sh)
    check_boards.py --fingerprint name   print the board's fingerprint
    check_boards.py --stamp-step STEP FINGERPRINT
                                         record the fingerprint in a STEP header
"""
import io
import os
import re
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kicad_board as kb  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
FCDIR = os.path.dirname(TOOLS)
REPO = os.path.dirname(os.path.dirname(FCDIR))

STEP_TAG = "pocat-hw kicad fingerprint "
_STEP_DESC = re.compile(r"FILE_DESCRIPTION\(\(('[^']*'(?:,'[^']*')*)\),")


def pcb_path(name):
    return os.path.join(REPO, kb.BOARDS[name])


def step_path(name):
    return os.path.splitext(pcb_path(name))[0] + ".step"


def fcstd_path(name):
    return os.path.join(FCDIR, "boards", f"{name}.FCStd")


def read(path, staged=False):
    """File content from the working tree, or from the git index; None if absent."""
    if not staged:
        if not os.path.exists(path):
            return None
        with open(path, "rb") as f:
            return f.read()
    rel = os.path.relpath(path, REPO)
    r = subprocess.run(["git", "-C", REPO, "show", f":{rel}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def step_fingerprint(path, data=None):
    """Fingerprint recorded in a STEP header, or None."""
    if data is None:
        data = read(path)
    m = re.search(re.escape(STEP_TAG) + r"([0-9a-f]+)", data[:4096].decode("latin-1"))
    return m.group(1) if m else None


def stamp_step(path, fingerprint):
    with open(path, encoding="latin-1") as f:
        text = f.read()
    head_end = text.index("ENDSEC;")
    m = _STEP_DESC.search(text, 0, head_end)
    if not m:
        raise SystemExit(f"{path}: no FILE_DESCRIPTION in the STEP header")
    descs = [d for d in re.findall(r"'([^']*)'", m.group(1)) if not d.startswith(STEP_TAG)]
    descs.append(STEP_TAG + fingerprint)
    new = "FILE_DESCRIPTION((" + ",".join(f"'{d}'" for d in descs) + "),"
    text = text[:m.start()] + new + text[m.end():]
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="latin-1", newline="") as f:
        f.write(text)
    os.replace(tmp, path)
    if step_fingerprint(path) != fingerprint:
        raise SystemExit(f"{path}: failed to record the fingerprint")


def fcstd_fingerprint(data):
    """SourceFingerprint stored on the Board object by update_boards.py, or None."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        xml = z.read("Document.xml").decode("utf-8")
    m = re.search(r'<Property name="SourceFingerprint" type="App::PropertyString"[^>]*>\s*'
                  r'<String value="([^"]*)"', xml)
    return m.group(1) if m else None


def check(name, staged=False):
    """-> list of problems, the datum first."""
    text = read(pcb_path(name), staged)
    if text is None:
        return [f"{kb.BOARDS[name]} not found"]
    board = kb.Board(pcb_path(name), text.decode("utf-8"))
    current = board.fingerprint()
    problems = [board.datum_error()]
    for what, path, get in (("STEP", step_path(name), step_fingerprint),
                            ("FreeCAD board", fcstd_path(name), lambda p, d: fcstd_fingerprint(d))):
        data = read(path, staged)
        if data is None:
            problems.append(f"{what} missing")
        elif get(path, data) is None:
            problems.append(f"{what} has no fingerprint")
        elif get(path, data) != current:
            problems.append(f"{what} out of date")
    return [p for p in problems if p]


def names_from(args):
    names = args or list(kb.BOARDS)
    unknown = [n for n in names if n not in kb.BOARDS]
    if unknown:
        raise SystemExit(f"unknown board(s) {', '.join(unknown)}; known: {', '.join(kb.BOARDS)}")
    return names


def main(argv):
    if argv[:1] == ["--fingerprint"]:
        (name,) = names_from(argv[1:2])
        print(kb.Board(pcb_path(name)).fingerprint())
        return 0
    if argv[:1] == ["--stamp-step"]:
        stamp_step(argv[1], argv[2])
        return 0
    if argv[:1] == ["--datum"]:
        bad = 0
        for name in names_from(argv[1:]):
            err = kb.Board(pcb_path(name)).datum_error()
            if err:
                bad += 1
                print(f"{name}: {err} ({kb.BOARDS[name]})", file=sys.stderr)
        return 1 if bad else 0

    flags = {a for a in argv if a.startswith("--")}
    if flags - {"--warn", "--staged"}:
        print(__doc__, file=sys.stderr)
        return 2
    warn, staged = "--warn" in flags, "--staged" in flags
    names = names_from([a for a in argv if not a.startswith("--")])
    bad, datum_bad = [], False
    for name in names:
        try:
            problems = check(name, staged)
        except kb.BoardError as e:
            problems = [str(e)]
        if problems:
            bad.append(name)
            datum_bad |= any("grid origin" in p for p in problems)
            print(f"{name:12s} NEEDS ATTENTION: " + "; ".join(problems))
        elif not warn:
            print(f"{name:12s} ok")
    if bad:
        first = "Put the grid origin back on the outline's bottom-left corner in KiCad, then run" \
            if datum_bad else "To bring them up to date run"
        print(f"\n{len(bad)} board(s) {'staged for commit ' if staged else ''}need attention. {first}\n"
              f"  assembly/freecad/tools/sync_boards.sh {' '.join(bad)}")
    return 1 if bad and not warn else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
