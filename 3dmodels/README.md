# 3D models used by the boards

STEP models for every part that KiCad's own library does not include. The boards link to them with a
path relative to the project, so the 3D view works on any computer after cloning the repository. No
environment variable or extra library is needed.

| Board location | Path to use in the footprint |
|---|---|
| `pq_xxx/PROJECT/board.kicad_pcb` | `${KIPRJMOD}/../../3dmodels/part.step` |
| `pq_xxx/board.kicad_pcb` (`pq_egse`, `pq_latboard_deploy`, `pq_topboard_lband`) | `${KIPRJMOD}/../3dmodels/part.step` |
| `pq_ymag_board/PQ_MAGY/PQ_MagYBoard/` | `${KIPRJMOD}/../../../3dmodels/part.step` |

## Adding a part

1. If KiCad already has a model for the package (0603, SOIC-8, pin header...), use that one. Choose the
   `.step` file, not `.wrl`: KiCad 10 no longer ships `.wrl` files.
2. Otherwise save the manufacturer's STEP file here, named after the part number, and link it with the
   path from the table above. Never link to a file on your own computer (`C:/Users/...`).
3. Open the 3D view and check position and rotation.

**Take care with "Update Footprints from Library".** If its 3D model option is ticked, KiCad copies the
old links back from the NanoSat Lab library and the parts disappear again. Leave that option off, or
correct the links in the library first.

## Where the files come from

**Taken from the board STEP exports on the `kicad-sync` branch** (originally in the NanoSat Lab KiCad
library), with the shape as KiCad exported it.

| File | Part | Used by |
|---|---|---|
| `ABS09.step` | 32.768 kHz crystal | OBC |
| `BBL-110-G-E.step` | Stack header, 10 pins | PL1, PL2 |
| `D2F-L_Left_Angled.step`, `D2F-L_Right_Angled.step` | Kill switches | Bottom, Botnotsobot |
| `DO-221AC-SlimSMA.step` | Schottky diode | Bottom, EPS, OBC, EGSE |
| `ECX-32.step` | 12 MHz crystal | OBC |
| `FA-128.step` | 32 MHz crystal of the radio | OBC |
| `IIM-42652.step` | Inertial sensor | ADCS |
| `ISL9120IRTNZ.step` | Buck-boost regulator | EPS, EGSE |
| `M20-7810245.step` | Socket, 2 x 2 pins | Y magnetorquer |
| `MMC5983MA.step` | Magnetometer | ADCS |
| `MS-156C3.step` | RF test connector | OBC, PL2 |
| `PG-TSLP-6-4.step` | Antenna switch | OBC |
| `Pico-Clasp_202396-0307.step`, `-0907`, `-1007`, `-1507` | Harness connectors | ADCS, EGSE |
| `PowerPAK-SO-8DC.step` | Power MOSFET | EPS, EGSE |
| `PTC06_camera.step` | Camera module | PL1 |
| `SLCD-61N8.step` | Photodiode | All face boards, PL2 |
| `SLW-110-01-G-S.step` | Stack socket, 10 pins | Old ADCS (`PQ_ADCS`) only |
| `TCN75AVOA713.step` | Temperature sensor | All face boards |
| `TI_X1SON-8.step` | LPV542 op-amp | ADCS |
| `TMUX1108RSVR.step` | Analog multiplexer | ADCS |
| `XAL5030-222MEC.step` | Power inductor | EPS, EGSE |

**Taken from other STEP files on `main`.**

| File | Part | Used by | Source |
|---|---|---|---|
| `BFCG-162W.step` | L-band filter | PL2 | `pq_pl2/PQ_PL2/PQ_PL2.step` |
| `ECS-TXO-2016.step` | Reference oscillator | PL2 | same |
| `LT3048EDC.step` | Low-noise regulator | PL2 | same |
| `LT5537EDDB.step` | RF power detector | PL2 | same |
| `MAX2121BETI.step` | L-band tuner | PL2 | same |
| `BBL-101-G-E.step` | Single contact | L-band top | `assembly/Lband_Deployment_Mechanism/STEP_files/Lband3d_2res_v7.2.STEP`, colours added |

**Simplified shapes made in December 2026**, because no usable model was available. The outline is right
for checking the layout. Replace them if a manufacturer model turns up.

| File | Part | Used by | Basis |
|---|---|---|---|
| `CES-110-02.step`, `CES-102-02.step` | Stack sockets with long tails, 10 and 2 pins | 10 pins: ADCS, EPS, OBC. 2 pins: EPS, EGSE, old ADCS | Samtec catalogue page F-226: body 3.05 x 5.08 mm, tails 5.66 mm |
| `MTLW-102-05-G-S-230.step` | Low-profile pin header fitted from above, 2 pins | ADCS (J12) | Samtec TLW/MTLW catalogue page: plastic 1.52 mm high, pins 5.84 mm below and 1.15 mm above it |
| `WHA5R0FET_P6.28mm.step`, `WHA5R0FET_P7.08mm.step` | Burn resistor, two lead spacings | Lateral deploy, L-band top | Ohmite WH datasheet: body 5.08 x 2.54 mm |
| `S3040_CIC_simplified.step` | Solar cell | Bottom, lateral, lateral deploy | Outline of the footprint, 40.64 x 30.73 mm. **The 0.3 mm thickness is assumed**: check it before using it for mechanical clearances |
| `Keystone_5015.step` | Test point | L-band top | Keystone dimensions: 2.67 x 1.02 x 1.52 mm |
| `Pomona_73099_red.step`, `Pomona_73099_black.step` | Banana jacks | EGSE | Pomona 73099 outline: 33 x 12 x 11.5 mm |
