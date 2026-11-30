#!/usr/bin/env bash
# KiCad -> FreeCAD in one command, for the boards named (default: all of them):
#   1. check each board's datum (grid origin on the outline's bottom-left corner)
#   2. export its STEP from the saved .kicad_pcb          (export_steps.sh)
#   3. import that STEP into boards/<name>.FCStd          (update_boards.py)
#   4. refresh the assemblies' link time stamps           (assembly_links.py)
#   5. report whether every board is in sync              (check_boards.py)
# Any failure stops it. Close the assemblies in FreeCAD first (or File -> Reload
# them afterwards), then commit the .kicad_pcb, .step and .FCStd files together.
#
#   export KICAD_NSL_DIR=/path/to/nanosatlab/kicad-lib   # NanoSat Lab library
#   assembly/freecad/tools/sync_boards.sh [board ...]
#
# PL3 boards (RFI-5G_*) are included when RFI5G_DIR points at a pocat-rfi-5g
# checkout, or when named explicitly; see export_steps.sh.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"

names=("$@")
if [ ${#names[@]} -eq 0 ]; then
  mapfile -t names < <(python3 -c "import sys; sys.path.insert(0, sys.argv[1]); import kicad_board as kb
sys.stdout.write(''.join(n + '\n' for n in kb.BOARDS))
if sys.argv[2]: sys.stdout.write(''.join(n + '\n' for n in kb.EXTERNAL))" "$here" "${RFI5G_DIR:-}")
fi
mapfile -t ours < <(python3 -c "import sys; sys.path.insert(0, sys.argv[1]); import kicad_board as kb
sys.stdout.write(''.join(n + '\n' for n in sys.argv[2:] if n in kb.BOARDS))" "$here" "${names[@]}")

echo "== export STEP"
"$here/export_steps.sh" "${names[@]}"
echo "== import into FreeCAD"
"$here/fc.sh" update_boards.py "${names[@]}"
echo "== refresh assembly links"
python3 "$here/assembly_links.py" --refresh-stamps "${names[@]}"
if [ ${#ours[@]} -gt 0 ]; then
  echo "== check"
  python3 "$here/check_boards.py" "${ours[@]}"
fi
