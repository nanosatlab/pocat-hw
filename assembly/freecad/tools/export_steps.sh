#!/usr/bin/env bash
# Re-export every board STEP used by the FreeCAD assembly straight from KiCad.
# Each STEP lands next to its .kicad_pcb (the repo convention); afterwards run
# tools/update_boards.py to refresh assembly/freecad/boards/*.FCStd.
#
# Usage: assembly/freecad/tools/export_steps.sh [board ...]   (default: all)
#
# 3D models
#   KICAD_NSL_DIR   NanoSat Lab kicad-lib checkout (required for NSL parts).
#   RFI5G_DIR       nanosatlab/pocat-rfi-5g checkout. The PL3 boards live there,
#                   so their STEPs are exported into assembly/payloads/pl3/ and
#                   committed here. Skipped (with a note) when unset.
#   KICAD_3D_DIR    KiCad stock 3D library (default /usr/share/kicad/3dmodels).
#                   If it is not installed, the models the boards reference are
#                   downloaded once from gitlab.com/kicad/libraries/kicad-packages3D
#                   into $POCAT_3D_CACHE (default ~/.cache/pocat-hw/3dmodels).
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
CACHE="${POCAT_3D_CACHE:-$HOME/.cache/pocat-hw/3dmodels}"
KICAD_3D_DIR="${KICAD_3D_DIR:-/usr/share/kicad/3dmodels}"
PKG3D_URL="https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master"

# name -> KiCad board (relative to repo root). Keep in sync with update_boards.py.
declare -A BOARDS=(
  [eps]=pq_eps/PQ_EPS/PQ_EPS.kicad_pcb
  [adcs]=pq_adcs/PQ_ADCS_HBridge/PQ_ADCS.kicad_pcb
  [ymag]=pq_ymag_board/PQ_MAGY/PQ_MagYBoard/PQ_MagYBoard.kicad_pcb
  [obc_comms]=pq_obc_comms/pq_obc_comms/pq_obc_comms.kicad_pcb
  [pl1]=pq_pl1/PQ_PL1/PQ_PL1.kicad_pcb
  [topboard]=pq_topboard/PQ1_TopBoard/PQ1_TopBoard.kicad_pcb
  [botnotsobot]=pq_botnotsobot/PQ_Botnotsobot/PQ_Botnotsobot.kicad_pcb
  [botboard]=pq_botboard/PQ_BotBoard/PQ_BotBoard.kicad_pcb
  [latboard]=pq_latboard/PQ_Lat_Board/PQ_Lat_Board.kicad_pcb
)
# PL3 boards: name -> board inside $RFI5G_DIR (output: assembly/payloads/pl3/<name>.step)
declare -A EXTERNAL=(
  [RFI-5G_Interface]=HW/payload/RFI-5G_Interface/low_freq_board.kicad_pcb
  [RFI-5G_SupportFR4]=HW/payload/RFI-5G_SupportFR4/RFI-5G_SupportFR4/RFI-5G_SupportFR4.kicad_pcb
  [RFI-5G_RF_Top]=HW/payload/RFI-5G_RF_Top/RFI-5G_RF_Top_v3.2/RFI-5G_RF_Top.kicad_pcb
  [RFI-5G_RF_Bottom]=HW/payload/RFI-5G_RF_Bottom/RFI-5G_RF_Bottom/RFI-5G_RF_Bottom.kicad_pcb
)

names=("$@")
if [ ${#names[@]} -eq 0 ]; then
  names=("${!BOARDS[@]}")
  if [ -n "${RFI5G_DIR:-}" ]; then names+=("${!EXTERNAL[@]}")
  else echo "note: RFI5G_DIR not set - PL3 boards not re-exported" >&2; fi
fi
pcbs=(); outs=()
for n in "${names[@]}"; do
  if [ -n "${BOARDS[$n]:-}" ]; then
    pcbs+=("$REPO/${BOARDS[$n]}"); outs+=("$REPO/${BOARDS[$n]%.kicad_pcb}.step")
  elif [ -n "${EXTERNAL[$n]:-}" ]; then
    pcbs+=("${RFI5G_DIR:?set RFI5G_DIR for $n}/${EXTERNAL[$n]}"); outs+=("$REPO/assembly/payloads/pl3/$n.step")
  else echo "unknown board $n" >&2; exit 2; fi
done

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

pids=()
for i in "${!names[@]}"; do
  n="${names[$i]}"; pcb="${pcbs[$i]}"; out="${outs[$i]}"; log="${TMPDIR:-/tmp}/export_step_$n.log"
  if compgen -G "$(dirname "$pcb")/*.lck" >/dev/null; then
    echo "WARNING: $n is open in KiCad - exporting the last *saved* file" >&2
  fi
  ( kicad-cli pcb export step --force --subst-models "${defs[@]}" \
      -o "$out" "$pcb" > "$log" 2>&1 || { echo "FAIL $n (see $log)"; exit 1; }
    miss=$(grep -c "Could not add 3D model" "$log" || true)
    [ "$miss" -gt 0 ] && echo "ok   $n ($miss components without 3D model, see $log)" || echo "ok   $n" ) &
  pids+=($!)
done
rc=0; for p in "${pids[@]}"; do wait "$p" || rc=1; done
exit $rc
