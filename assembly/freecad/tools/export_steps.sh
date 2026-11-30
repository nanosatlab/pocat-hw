#!/usr/bin/env bash
# Export the board STEPs used by the FreeCAD assembly straight from KiCad.
# Normally run through sync_boards.sh, which also refreshes the FreeCAD boards.
#
# Each STEP lands next to its .kicad_pcb (the repo convention) and is placed
# relative to the board's datum: the grid origin, which must sit on the board
# outline's bottom-left corner (checked first, see check_boards.py). The
# fingerprint of the .kicad_pcb goes into the STEP header, so check_boards.py
# can tell when the STEP is out of date.
#
# Usage: assembly/freecad/tools/export_steps.sh [board ...]   (default: all)
#
# 3D models
#   KICAD_NSL_DIR   NanoSat Lab kicad-lib checkout (required for NSL parts).
#   RFI5G_DIR       nanosatlab/pocat-rfi-5g checkout. The PL3 boards live there,
#                   so their STEPs are exported (in KiCad page coordinates) into
#                   assembly/payloads/pl3/ and committed here. Skipped (with a
#                   note) when unset.
#   KICAD_3D_DIR    KiCad stock 3D library (default /usr/share/kicad/3dmodels).
#                   If it is not installed, the models the boards reference are
#                   downloaded once from gitlab.com/kicad/libraries/kicad-packages3D
#                   into $POCAT_3D_CACHE (default ~/.cache/pocat-hw/3dmodels).
#   ALLOW_MISSING_MODELS=1
#                   Don't fail when a board in this repo has components without
#                   a 3D model (it usually means a library path is wrong).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$here/../../.." && pwd)"
CACHE="${POCAT_3D_CACHE:-$HOME/.cache/pocat-hw/3dmodels}"
KICAD_3D_DIR="${KICAD_3D_DIR:-/usr/share/kicad/3dmodels}"
PKG3D_URL="https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master"
check() { python3 "$here/check_boards.py" "$@"; }

# The board lists live in kicad_board.py:
#   BOARDS    name -> KiCad board, relative to the repo root
#   EXTERNAL  name -> PL3 board inside $RFI5G_DIR (output: assembly/payloads/pl3/<name>.step)
declare -A BOARDS=() EXTERNAL=()
while read -r kind n p; do
  if [ "$kind" = repo ]; then BOARDS[$n]=$p; else EXTERNAL[$n]=$p; fi
done < <(python3 -c "import sys; sys.path.insert(0, sys.argv[1]); import kicad_board as kb
for n, p in kb.BOARDS.items(): print('repo', n, p)
for n, (p, _) in kb.EXTERNAL.items(): print('external', n, p)" "$here")

names=("$@")
if [ ${#names[@]} -eq 0 ]; then
  names=("${!BOARDS[@]}")
  if [ -n "${RFI5G_DIR:-}" ]; then names+=("${!EXTERNAL[@]}")
  else echo "note: RFI5G_DIR not set - PL3 boards not re-exported" >&2; fi
fi
pcbs=(); outs=(); ours=()
for n in "${names[@]}"; do
  if [ -n "${BOARDS[$n]:-}" ]; then
    pcbs+=("$REPO/${BOARDS[$n]}"); outs+=("$REPO/${BOARDS[$n]%.kicad_pcb}.step"); ours+=("$n")
  elif [ -n "${EXTERNAL[$n]:-}" ]; then
    pcbs+=("${RFI5G_DIR:?set RFI5G_DIR for $n}/${EXTERNAL[$n]}"); outs+=("$REPO/assembly/payloads/pl3/$n.step")
  else echo "unknown board $n" >&2; exit 2; fi
done

# --- the datum must be right before anything is exported ---
if [ ${#ours[@]} -gt 0 ] && ! check --datum "${ours[@]}"; then
  echo "Set the grid origin on the outline's bottom-left corner in KiCad, save, and rerun." >&2
  exit 1
fi
declare -A FP=()
for n in "${ours[@]}"; do FP[$n]=$(check --fingerprint "$n"); done

# --- stock KiCad models: use the installed library, else fetch what is used ---
if [ -d "$KICAD_3D_DIR" ]; then
  stock="$KICAD_3D_DIR"
else
  stock="$CACHE/kicad"
  grep -ho '(model "${KICAD[0-9]*_3DMODEL_DIR}/[^"]*"' "${pcbs[@]}" \
    | sed -E 's#.*_3DMODEL_DIR\}/##; s#"$##; s#\.(wrl|stp|step)$##I' | sort -u \
    | while read -r m; do
        out="$stock/$m.step"
        [ -s "$out" ] && continue
        mkdir -p "$(dirname "$out")"
        curl -sfL --retry 2 -o "$out" "$PKG3D_URL/$(printf %s "$m" | sed 's/ /%20/g').step" \
          && echo "fetched $m.step" || { rm -f "$out"; echo "WARNING: no stock model $m" >&2; }
      done
  # --subst-models only swaps a .wrl for its .step when the .wrl exists
  find "$stock" -name '*.step' | while read -r f; do [ -e "${f%.step}.wrl" ] || : > "${f%.step}.wrl"; done
fi

# --- NSL library: the boards spell one folder "miscelaneous-nsl", the library
#     "miscellaneous-nsl"; resolve both through a small symlink overlay ---
: "${KICAD_NSL_DIR:?set KICAD_NSL_DIR to your NanoSat Lab kicad-lib checkout}"
nsl="$CACHE/nsl"; mkdir -p "$nsl"
for d in "$KICAD_NSL_DIR"/*/; do ln -sfn "${d%/}" "$nsl/$(basename "$d")"; done
[ -e "$nsl/miscelaneous-nsl/StepFiles" ] || ln -sfn "$KICAD_NSL_DIR/miscellaneous-nsl" "$nsl/miscelaneous-nsl"

defs=(-D "KICAD_NSL_DIR=$nsl")
for v in 6 7 8 9 10; do defs+=(-D "KICAD${v}_3DMODEL_DIR=$stock"); done

# kicad-cli writes through a fixed temporary name in the output folder, so two
# exports into one folder can swap their results: give each its own folder.
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
pids=()
for i in "${!names[@]}"; do
  n="${names[$i]}"; pcb="${pcbs[$i]}"; out="${outs[$i]}"; log="${TMPDIR:-/tmp}/export_step_$n.log"
  if compgen -G "$(dirname "$pcb")/*.lck" >/dev/null; then
    echo "WARNING: $n is open in KiCad - exporting the last *saved* file" >&2
  fi
  ( d="$work/$n"; mkdir -p "$d"; step="$d/$(basename "$out")"
    origin=(); [ -n "${FP[$n]:-}" ] && origin=(--grid-origin)
    kicad-cli pcb export step --force --subst-models "${origin[@]}" "${defs[@]}" \
      -o "$step" "$pcb" > "$log" 2>&1 || { echo "FAIL $n: kicad-cli failed (see $log)"; exit 1; }
    stem="$(basename "${pcb%.kicad_pcb}")"
    grep -qF "PRODUCT('${stem}_PCB'" "$step" \
      || { echo "FAIL $n: the exported STEP does not contain the board ${stem}_PCB"; exit 1; }
    miss=$(grep -c "Could not add 3D model" "$log" || true)
    if [ -n "${FP[$n]:-}" ]; then
      if [ "$miss" -gt 0 ] && [ "${ALLOW_MISSING_MODELS:-0}" != 1 ]; then
        echo "FAIL $n: $miss components without 3D model (see $log; ALLOW_MISSING_MODELS=1 to accept):"
        grep "Could not add 3D model" "$log" | sed 's/^/       /' | head -20
        exit 1
      fi
      check --stamp-step "$step" "${FP[$n]}"
    fi
    mv -f "$step" "$out.tmp" && mv -f "$out.tmp" "$out"
    [ "$miss" -gt 0 ] && echo "ok   $n ($miss components without 3D model, see $log)" || echo "ok   $n" ) &
  pids+=($!)
done
rc=0; for p in "${pids[@]}"; do wait "$p" || rc=1; done
exit $rc
