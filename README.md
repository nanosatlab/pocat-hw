# 3CatNXT PocketQube — Hardware

Hardware repository for the IEEE GRSS PocketQube built at the [NanoSat Lab (UPC)](https://nanosatlab.upc.edu/).

It holds the complete electrical and mechanical design of the satellite: KiCad projects for every
PCB in the stack, the SolidWorks/STEP assembly of the full spacecraft, the deployment mechanisms,
and the ground/mechanical support equipment used to integrate and test it.

This repository contains **design data only** — there is nothing to build or run. Flight and
ground software live elsewhere, as does the PL3 payload hardware
([nanosatlab/pocat-rfi-5g](https://github.com/nanosatlab/pocat-rfi-5g)).

---

## Repository layout

| Path | What it is |
|---|---|
| `docs/` | Design review reports. Latest: [December 2026](docs/HW_REVISION_2026-12.md) |
| `3dmodels/` | 3D models of parts that are not in the KiCad library, used by all boards |
| `pq_eps/` | Electrical Power Subsystem |
| `pq_obc_comms/` | On-Board Computer + COMMS transceiver |
| `pq_adcs/` | Attitude Determination and Control System |
| `pq_pl1/` | Payload 1 — camera |
| `pq_pl2/` | Payload 2 — L-band receiver |
| `pq_topboard/` | Top face board (+Y) |
| `pq_topboard_lband/` | Top face board, version with the L-band antenna release |
| `pq_botboard/` | Bottom face board (−Y) |
| `pq_latboard/` | Lateral face board (±X and ±Z) |
| `pq_latboard_deploy/` | Lateral face board, version with the COMMS antenna release |
| `pq_ymag_board/` | +Y magnetorquer board |
| `pq_botnotsobot/` | Deployment-switch / slider board |
| `pq_egse/` | EGSE — electrical ground support equipment breakout |
| `assembly/` | SolidWorks + STEP mechanical assembly of the whole satellite |
| `Vitrina_PQ/` | Display case (acrylic showcase) for the engineering model |

Each KiCad project directory typically contains the `.kicad_sch` / `.kicad_pcb` / `.kicad_pro`
triplet, an exported `.step` for mechanical integration, and a `production/` folder with the IPC
netlist and (where fabricated) Gerbers. Directories suffixed `_old` are superseded revisions kept
for traceability; `pq_pl2/Imports/` holds the original Altium design that PL2 was migrated from.

Axis names follow the nets and the connector labels on the ADCS board: the boards are stacked along Y,
and the four lateral boards face ±X and ±Z.

---

## The boards

The satellite is a stack of 40 × 40 mm boards held between structural face boards that also carry
the solar cells and thermal sensors.

### Stack boards (40 × 40 mm)

**`pq_eps` — Electrical Power Subsystem** · 4-layer, 1.6 mm

Solar energy harvesting through **SPV1040** MPPT boost converters, battery charging and
power-path management by an **LTC4040**, coulomb counting via a **DS2782** fuel gauge, and
regulated rails from an **ISL9120** buck-boost. Carries the kill-switch logic that gates the
main regulator, plus the antenna burn-wire release (`BURNCOMMS`) and per-rail enables for the
ADCS and payloads. Battery is a single Li-ion **LP14430** cell.

**`pq_obc_comms` — On-Board Computer & COMMS** · 4-layer, 1.6 mm

**STM32L476RGT6** microcontroller with a 12 MHz crystal and a 32.768 kHz RTC crystal, paired with a
**SX1262** sub-GHz LoRa transceiver (32 MHz crystal). RF front end uses a **BGS12PL6** antenna switch out to U.FL
and MS-156C test connectors. The STM32CubeMX pin configuration lives alongside the project in
`STM32L476RG_config/STM32L476RG_config.ioc`, and an interactive BOM (May 2026,
export it again before assembling a newer board) is in `pq_obc_comms/bom/ibom.html`.

**`pq_adcs` — Attitude Determination & Control** · 6-layer, 1.6 mm

Sensing from an **IIM-42652** 6-axis IMU and an **MMC5983MA** magnetometer, with sun-sensor
conditioning through **LPV542** op-amps and a **TMUX1108** analog multiplexer.

Two revisions are tracked:
- `PQ_ADCS/` — original design, magnetorquer coils driven by a **BD2606MVV**.
- `PQ_ADCS_HBridge/` — current revision, redesigned around **DRV8214** H-bridge drivers. The
  vendor-supplied symbol, footprint and STEP for the DRV8214 are vendored in
  `PQ_ADCS_HBridge/DRV8214RTER/`.

**`pq_pl2` — L-band receiver payload** · 4-layer, 1.58 mm

Full receive chain: **LEE2-6+** amplifier → **BFCG-162W+** band-pass filter → **MAX2121**
direct-conversion tuner, with an **LT5537** RF power detector for level monitoring. An **LT3048** boost
converter with a low-noise regulator makes the 5 V for the amplifier. Clocked by a 16 MHz
**ECS-TXO-2016MV** TCXO; MS-156C and U.FL connectors provide antenna and test access.

**`pq_pl1` — Payload 1, camera** · 2-layer, 1.6 mm

Adapter that connects a **PTC06** serial camera module to the stack (supply and UART).

### Face and structural boards

**`pq_topboard` / `pq_botboard` / `pq_latboard`** · 2-, 6- and 6-layer respectively

These form the outer faces of the satellite. All of them mount **SLCD-61N8** photodiodes (sun sensors) and a
**TCN75A** digital temperature sensor, and route the harness into the stack. The bottom and lateral boards
also carry a **Lighttricity S3040** solar cell and a magnetorquer coil in their inner layers, and are 2 mm thick
because they are structural. The top boards are 1.6 mm thick. The bottom board holds the battery, the **D2F-L**
kill switches and a **TPS7A7002** regulator to charge the battery through the umbilical, and the lateral
board has the coaxial connector for the COMMS antenna.

Two boards have a second version with burn resistors that release an antenna: `pq_latboard_deploy` (COMMS)
and `pq_topboard_lband` (L-band). Each board has its own temperature sensor address; the table is in every
schematic.

**`pq_ymag_board`** · 6-layer, 2 mm, 45 × 45 mm

+Y magnetorquer — an air-core coil etched into the PCB, driven from the ADCS board.

**`pq_botnotsobot`** · 2-layer, 1.6 mm, 64 × 58 mm

Slider plate that mounts under the bottom board and runs in the rails of the deployer. It has no circuit:
the kill switches are soldered to the bottom board and pass through this plate.

**`pq_egse`** · 6-layer

Electrical Ground Support Equipment. A large breakout fixture that fans every stack connector out
to 0.1" headers so subsystems can be probed, powered and stimulated individually on the bench.
Fabrication Gerbers and drill files are checked in under `pq_egse/manufacturing/`.

---

## Mechanical assembly

`assembly/` is the SolidWorks model of the integrated spacecraft. The top-level assemblies are:

- `ieee_grss_pocketqube.SLDASM` — the full satellite.
- `ieee_grss_pocketqube_beta antena.SLDASM` — variant with the deployed antenna configuration.

Supporting content is organised by subsystem — `eps/`, `adcs/`, `obc&comms/`, `payloads/`,
`structure/`, `lateral/`, `bottom/`, `slider/` — and each PCB folder carries the board as both a
`.step` and a `.SLDPRT`, together with the Edge_Cuts and silkscreen DXF/SVG exports used to keep
the mechanical model in sync with the electrical design.

Of note:

- **`assembly/lateral/antena-deployment/`** — the COMMS tape-spring antenna and its burn-wire
  release: turret, pivot, spring, clip and the resistor that cuts the restraint.
- **`assembly/Lband_Deployment_Mechanism/`** — deployment mechanism for the L-band payload
  antenna (`Lband3d_2res_v7.2.SLDASM`), with its own board and antenna sub-assemblies and a
  `STEP_files/` export set.
- **`assembly/payloads/pl3/`** — RFI-5G payload structure (antenna, supports, SMP interface).
  Mechanical only — the PL3 electrical design lives in its own repository,
  [nanosatlab/pocat-rfi-5g](https://github.com/nanosatlab/pocat-rfi-5g).
- **`assembly/MGSE_Assembly/`** — Mechanical Ground Support Equipment: the jigs and supports used
  to hold the satellite during integration.
- **`assembly/structure/`** — chassis parts plus the screw, nut and spacer library (M2/M3 ISO).

---

## Working with this repository

**Tools.** Use KiCad 10. All boards except the top board, PL1, PL2 and the EGSE have been saved with a
more recent file format (`20260206`) than the rest of the stack, so opening them in an older KiCad
will fail. Mechanical files are SolidWorks, with STEP exports provided for anyone without it.

**Exports are checked in on purpose.** STEP files, Edge_Cuts/silkscreen DXFs and `production/`
netlists are tracked so that mechanical integration and manufacturing can proceed without
re-running KiCad. If you change a board outline or a connector position, re-export the STEP and
DXF and commit them in the same change — otherwise the mechanical assembly silently drifts out of
date.

**What is ignored.** `.gitignore` excludes KiCad backups, autosaves, lock files, netlists, and
generated BOM `.csv`/`.xml`. Note that it also ignores `production/` and `*-backups/` directories
by default; the ones present in the repository were committed before those rules were added and
remain tracked.

**Branching.** Work happens on per-subsystem branches (`eps_updated`, `adcs_hbridge_revision`,
`Lateral_and_bottom_connectors`, …) which are merged into `main` once the revision passes review.
Binary CAD files do not merge — coordinate before two people edit the same board.

