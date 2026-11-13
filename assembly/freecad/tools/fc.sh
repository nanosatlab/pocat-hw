#!/usr/bin/env bash
# Run one of the FreeCAD build scripts headless. Scripts that set colours need
# the GUI (run offscreen, nothing is shown); scripts marked FC_CONSOLE = True
# run in freecadcmd so that no GUI state is saved into their documents.
#   assembly/freecad/tools/fc.sh update_boards.py [board ...]
#   assembly/freecad/tools/fc.sh build_parts.py [--force]
#   assembly/freecad/tools/fc.sh build_assemblies.py [--force]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
script="$here/${1:?script name}"; shift
log="$(mktemp)"
if grep -q '^FC_CONSOLE = True' "$script"; then
  FC_ARGS="$*" FC_LOG="$log" freecadcmd -c "import sys; sys.path.insert(0, '$here'); __file__ = '$script'; exec(open(__file__).read())" </dev/null >/dev/null 2>&1 || true
else
  FC_ARGS="$*" FC_LOG="$log" QT_QPA_PLATFORM=offscreen freecad "$script" >/dev/null 2>&1 || true
fi
cat "$log"
grep -q '^DONE$' "$log"
