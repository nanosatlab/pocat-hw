# FreeCAD assembly

FreeCAD model of the integrated PocketQube. It replaces the SolidWorks assemblies
`ieee_grss_pocketqube.SLDASM` and `ieee_grss_pocketqube_beta antena.SLDASM`. Those files and the
parts converted from them were removed; get them back from git history if needed, e.g.
`git checkout f2960b7 -- assembly/`.
Every PCB comes from its KiCad STEP export, so the 3D model follows the electrical
design: re-export, re-import, reopen.

Built and tested with **FreeCAD 1.1** (Assembly workbench) and **KiCad 10**.

## Files

| File | Contents |
|---|---|
| `PocketQube.FCStd` | Full satellite (SolidWorks config `PQ1`) |
| `PocketQube_BetaAntenna.FCStd` | Beta-antenna variant (SolidWorks config `PQ3_stowed`): bottom solar cell, no M3 stack screws |
| `Lateral.FCStd` | Lateral panel: board, solar cell, 4 screws (SW config `no_resistor`) |
| `Lateral_Deploy.FCStd` | + COMMS antenna burn-wire release hardware (SW `Default` / `antenna`) |
| `Lateral_Antenna.FCStd` | + antenna retention clip, screw and nut (SW `antenna_stowed`) |
| `PL1.FCStd`, `PL3.FCStd` | Payload sub-assemblies |
| `boards/*.FCStd` | One per PCB, imported from the KiCad STEP (generated, do not edit) |
| `parts/*.FCStd` | Mechanical parts: structure, screws, spacers, battery, deployment hardware |
| `tools/` | Scripts that produce all of the above |

Everything in an assembly is an `App::Link` to a board or part file (sub-assemblies
are rigid `AssemblyLink`s), so a part file is the single source for every place it
is used. Each component is held by a **Grounded** joint. To mate parts properly,
delete a component's grounded joint and add real joints.

## Updating a board after a KiCad change

```sh
export KICAD_NSL_DIR=~/path/to/nanosatlab/kicad-lib      # NanoSat Lab library checkout
export RFI5G_DIR=~/path/to/nanosatlab/pocat-rfi-5g       # only needed for PL3 boards

assembly/freecad/tools/export_steps.sh eps               # KiCad -> pq_eps/PQ_EPS/PQ_EPS.step
assembly/freecad/tools/fc.sh update_boards.py eps        # STEP  -> boards/eps.FCStd
```

Leave the names off to do every board. Then reopen the assembly (or use
*File → Reload*); the links pick up the new board. The Report view will then show
`Time stamp changed on link ...` for each link to a changed file. That's
informational: FreeCAD has already loaded the new version. Save the assemblies
(*File → Save all*) to clear it. Commit the regenerated `.step`
next to the KiCad project together with `boards/<name>.FCStd`.

- `export_steps.sh` exports the last *saved* `.kicad_pcb`, so save in KiCad first.
- If KiCad's stock 3D library isn't installed (`/usr/share/kicad/3dmodels`), the
  script downloads only the models the boards use into
  `~/.cache/pocat-hw/3dmodels`.
- It also maps the boards' misspelt `miscelaneous-nsl` path onto the library's
  `miscellaneous-nsl`.
- It prints a count of components left without a 3D model.

Boards stay in KiCad page coordinates, which is how the SolidWorks model placed
them. If you **move a board on the KiCad page** (or change its origin), its
position in the assembly shifts by the same amount. Correct it either with the
`offset` in `tools/update_boards.py` or by moving the link in FreeCAD.

Adding a new board: add it to `BOARDS` in both `export_steps.sh` and
`update_boards.py`, run both, then use *Assembly → Insert component* on
`boards/<name>.FCStd` → `Board`.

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
in FreeCAD, running it with `--force` would discard those edits.
