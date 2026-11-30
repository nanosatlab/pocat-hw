# FreeCAD assembly

FreeCAD model of the integrated PocketQube. It replaces the SolidWorks assemblies
`ieee_grss_pocketqube.SLDASM` and `ieee_grss_pocketqube_beta antena.SLDASM`. Those files and the
parts converted from them were removed; get them back from git history if needed, e.g.
`git checkout f2960b7 -- assembly/`.
Every PCB comes from its KiCad project through one command (`tools/sync_boards.sh`),
so the 3D model follows the electrical design, and `tools/check_boards.py` tells you
when a board has fallen behind.

Built and tested with **FreeCAD 1.1** (Assembly workbench) and **KiCad 10**.

## Files

| File | Contents |
|---|---|
| `PocketQube.FCStd` | Full satellite (SolidWorks config `PQ1`): three plain lateral panels and the deployment panel on side 2 |
| `PocketQube_BetaAntenna.FCStd` | Beta-antenna variant (SolidWorks config `PQ3_stowed`): bottom solar cell, no M3 stack screws, antenna stowed on side 2 |
| `Lateral.FCStd` | Lateral panel: board, solar cell, 4 screws (SW config `no_resistor`) |
| `Lateral_Deploy.FCStd` | + COMMS antenna burn-wire release hardware (SW `Default` / `antenna`). Only one panel has it: SolidWorks also left a second side in `Default`, which is a plain `Lateral` here |
| `Lateral_Antenna.FCStd` | + antenna retention clip, screw and nut (SW `antenna_stowed`) |
| `PL1.FCStd`, `PL3.FCStd` | Payload sub-assemblies |
| `boards/*.FCStd` | One per PCB, imported from the KiCad STEP (generated, do not edit) |
| `parts/*.FCStd` | Mechanical parts: structure, screws, spacers, battery, deployment hardware |
| `tools/` | Scripts that produce all of the above |

Everything in an assembly is an `App::Link` to a board or part file (sub-assemblies
are rigid `AssemblyLink`s), so a part file is the single source for every place it
is used. Each component is held by a **Grounded** joint. To mate parts properly,
delete a component's grounded joint and add real joints.

## Boards and KiCad

KiCad is the source of truth for every PCB. Nothing in `tools/` writes to a
`.kicad_pcb`; changes go from KiCad to FreeCAD automatically and from FreeCAD to
KiCad by hand.

**The datum.** Each board's 0,0 is the **bottom-left corner of its outline**,
marked in KiCad by the board's **grid origin**. In `boards/<name>.FCStd` that corner
is at 0,0, the board's bottom face is at z = 0, x points right and y points up as
seen in KiCad. Where the board sits on the KiCad page doesn't matter: moving the
whole layout together with its grid origin changes nothing in FreeCAD.

> **Don't move the grid origin** of a board in this repository. If it is off the
> corner (by more than 0.01 mm), `sync_boards.sh` refuses to export that board and
> `check_boards.py` reports it, so a misplaced origin can't shift the board in the
> assembly unnoticed. To put it back, use KiCad's *Set Grid Origin* tool on that
> corner; the message gives its coordinates.

### KiCad → FreeCAD

Save in KiCad, then:

```sh
export KICAD_NSL_DIR=~/path/to/nanosatlab/kicad-lib      # NanoSat Lab library checkout
assembly/freecad/tools/sync_boards.sh eps                # or no names: every board
```

It checks the datum, exports `pq_eps/PQ_EPS/PQ_EPS.step` from the saved
`.kicad_pcb`, imports it into `boards/eps.FCStd`, refreshes the link time stamps in
the assemblies, and checks the result. Any failure stops it. Close the assemblies
in FreeCAD first, or *File → Reload* them afterwards. Then commit together the
`.kicad_pcb`, the `.step`, `boards/<name>.FCStd` and the assembly files it touched.

- If KiCad's stock 3D library isn't installed (`/usr/share/kicad/3dmodels`), only
  the models the boards use are downloaded, into `~/.cache/pocat-hw/3dmodels`.
- The boards' misspelt `miscelaneous-nsl` path is mapped onto the library's
  `miscellaneous-nsl`.
- A component without a 3D model is an error (it usually means `KICAD_NSL_DIR` is
  wrong); set `ALLOW_MISSING_MODELS=1` to accept it. Models hidden in KiCad are
  not exported: the two D2FLA switches on `pq_botnotsobot` are hidden, which is
  why they don't appear in the assembly.
- Each STEP records the fingerprint of the `.kicad_pcb` it came from in its header
  (`FILE_DESCRIPTION`), and the board file copies it (`SourcePCB`, `Datum`,
  `SourceFingerprint` on the `Board` object).

The underlying steps are `tools/export_steps.sh` (KiCad → STEP, also what to run for
the STEP alone) and `tools/fc.sh update_boards.py` (STEP → `boards/*.FCStd`).

### Is everything in sync?

```sh
assembly/freecad/tools/check_boards.py
```

lists every board as `ok` or says what needs attention: a misplaced grid origin, or a
STEP / FreeCAD board that is out of date with its `.kicad_pcb`. Only changes that
alter the 3D model count: the outline, the stackup, footprint positions and sides,
3D models and drilled pads. Routing, zones, silkscreen, net names and reference
designators don't. It doesn't see changes inside the 3D model library files.

Optionally, install the git hook once, from the repository root:

```sh
ln -s ../../assembly/freecad/tools/pre-commit .git/hooks/pre-commit
```

It runs the same check on what is staged and prints a warning when a commit would
leave a board out of date. It never blocks the commit.

### FreeCAD → KiCad (by hand)

Set KiCad up once: *Preferences → PCB Editor → Origins & Axes*: **Display origin:
Grid origin** and **Y axis: Increases up**. KiCad's coordinates are then exactly the
ones in `boards/<name>.FCStd`.

To move a part or change the outline after a fit check in FreeCAD, measure the
position in the board's own file (`boards/<name>.FCStd`, not the assembly, whose
coordinates are the satellite's), type it into the footprint properties or the
outline in KiCad, save, and run `sync_boards.sh`.

### Adding a new board

Add it to `BOARDS` in `tools/kicad_board.py`, put its grid origin on the outline's
bottom-left corner, run `tools/sync_boards.sh <name>`, then use
*Assembly → Insert component* on `boards/<name>.FCStd` → `Board`.

### PL3 boards

The PL3 boards are designed in `nanosatlab/pocat-rfi-5g`. They are exported (with
`RFI5G_DIR` pointing at a checkout, or by naming them) in KiCad page coordinates to
`assembly/payloads/pl3/`, and moved into place by the offsets in `EXTERNAL` in
`tools/kicad_board.py`. `check_boards.py` doesn't cover them.

### "Time stamp changed on link" in the Report view

FreeCAD prints this when a linked file was saved after the assembly that links to it.
It is informational: the new version is already loaded. `sync_boards.sh` refreshes
the stamps for boards; otherwise *File → Save all* clears it.

### Sub-assemblies show old positions

A sub-assembly (`Lateral_3`, `PL1_1`, … in `PocketQube.FCStd`) keeps its own copy
of each component's position in `Lateral.FCStd`, `PL1.FCStd`, …, and FreeCAD only
refreshes those copies when it recomputes the sub-assembly. Edits made in FreeCAD
take care of this. If a script moves a component in a sub-assembly file, run

```sh
assembly/freecad/tools/assembly_links.py --sync-mirrors
```

which copies the positions across without opening FreeCAD.

## Mechanical parts

The SolidWorks part geometry could not be converted: it is stored as Parasolid,
which FreeCAD can't read. The parts in `parts/` were rebuilt as parametric
primitives + booleans to match each original's **bounding box, local origin and
mounting holes**. Overall size and screw positions are right; fillets, pockets
and other fine detail are approximate. Edit them in FreeCAD directly: change the
dimensions of the primitives in the tree. `tools/build_parts.py` only creates
missing files and won't overwrite an edited part without `--force`.

Known gaps:

- **COMMS tape antenna** (`Antenna_comms`): only the flat blank is exact
  (94.4 × 4 × 0.2 mm Ti-6Al-4V, two Ø2 holes, from the SolidWorks sheet-metal
  cut list). Its folded stowed/deployed shape could not be recovered, so it is not
  placed in any assembly. `assembly/lateral/antena-deployment/Antenna_comms.SLDPRT`
  is kept as the reference.
- The deployment hardware vendor parts (Würth SMT spacer, McMaster screws and
  spring, clip, shoulder screw) are approximations. Replace them with vendor STEPs
  when available.
- PL3 boards: 28 components have no 3D model. Their footprints in
  `pocat-rfi-5g` point at absolute Windows paths.

## How the SolidWorks positions were recovered

`tools/sldasm_placements.py` decodes the component transforms stored inside the
`.SLDASM` files (see its docstring for the format). The results are in
`tools/placements.json`, and `tools/build_assemblies.py` turned them into these
FreeCAD files. The SolidWorks model is Y-up; the top-level FreeCAD assemblies
are rotated to Z-up. As a check, each generated (sub-)assembly's bounding box
matches the one SolidWorks recorded to within about 0.5 mm.

`build_assemblies.py` was a one-shot migration. Now that the assemblies are edited
in FreeCAD, running it with `--force` would discard those edits. It would also
misplace the boards: `placements.json` places them in the KiCad page-coordinate frame
they had then, and on 2026-11-30 the board links were shifted by each board's grid
origin when the boards moved to their datum frame.
