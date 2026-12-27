# Hardware revision, December 2026

Review of every schematic and PCB in this repository, done on 23 December 2026 on `main` at commit
`f2960b7` (7 October 2026), the newest version on GitHub that day.

- **18 serious problems were found: nine critical and nine high-priority. All 18 are corrected in the designs on this branch.**
  Two of them (H5 and H7) also need the flight software. `main` still has them all, including in boards marked "production ready"
  in October, so do not order boards from it yet.
- **The medium and low findings are corrected too,** except for the few marked "open" in [section 3](#3-medium-and-low).
  Working through them brought up [ten more points](#31-found-while-working-through-the-list), and one of those still needs the team.
- **The 3D view is fixed.** 160 parts had a missing or broken 3D model, on all 14 boards in use ([section 4](#4-3d-view-fixed)).
- **Every current board now carries its name and "Rev 2026-12",** so that boards made from this version can be told apart from older ones.

**Before ordering boards**

1. **Measure the distance between the ADCS and the Y magnetorquer** ([N1](#31-found-while-working-through-the-list)). The new connector J12
   needs 4.4 to 5.5 mm. The assembly model has 4.7 mm.
2. **Measure the spacers between the stack boards** ([N2](#31-found-while-working-through-the-list)). The assembly model has 4.6 mm, but the
   stack sockets are 5.08 mm tall.
3. **Check that the battery allows 4.10 V** ([H4](#h4-eps-charger-configuration-resistors-all-fitted)).
4. **Review the new burn switch on the L-band top board** ([C9](#c9-l-band-top-board-burn-resistors-on-a-microcontroller-pin)).
   It adds parts to a flight board and has not been built or tested.
5. **Test the antenna release with one burn resistor** and the real EPS ([H2](#h2-burn-current-at-the-limit-of-the-supply)).
6. **Compare the PL1 camera footprint with the real module** ([H8](#h8-pl1-camera-connection)).
7. **Use straight cables between the ADCS and the panels,** pin 1 to pin 1. The coil fix ([C5](#c5-adcs-the-coil-pairs-worked-against-each-other))
   depends on it.
8. **Open every changed board once in KiCad 10,** refill the zones (key B) and run DRC. The work was checked in KiCad 9.

**What the flight software must change**

| Topic | Change |
|---|---|
| Battery temperature | Read `BATT_NTC` and set `CHRGOFF` high to stop charging when the battery is too cold or too hot. Do it right after start-up, because the charger is on until then. **The charger no longer does this by itself** ([H5](#h5-eps-battery-thermistor-fed-from-the-wrong-supply)) |
| Coil drivers | Write `IMODE` = 00b, or `INT_VREF` = 1b, at start-up ([H7](#h7-adcs-coil-driver-reference-and-current-sense)) |
| X coil driver (U5) | I2C address 0x31 instead of 0x30 ([C4](#c4-adcs-two-chips-with-the-same-i2c-address)) |
| Coil direction | OUT1 high now points the field along the negative axis on X, Y and Z ([C5](#c5-adcs-the-coil-pairs-worked-against-each-other)) |
| Temperature sensors | Six TCN75A, at 0x48 to 0x4D ([H9](#h9-face-boards-temperature-sensor-address-resistors)) |
| Camera on PL1 | Normal UART pins, without the RX/TX swap ([H8](#h8-pl1-camera-connection)) |
| Burn resistors | Short pulses, with the coils and the radio transmitter off ([H2](#h2-burn-current-at-the-limit-of-the-supply)) |
| PL2 tuner | The reference clock is 16 MHz ([N5](#31-found-while-working-through-the-list)) |

**The 18 serious problems**

| # | Board | Problem | What was changed |
|---|---|---|---|
| [C1](#c1-bottom-board-the-coil-was-bypassed) | Bottom | Front copper bypassed the magnetorquer coil | Took in the fix from branch `fix/bottom-coil` |
| [C2](#c2-every-coil-was-in-series-with-an-led) | Bottom, lateral, lateral deploy, Y magnetorquer | The coil circuit closed only through a part called "LED" | Replaced by a net tie |
| [C3](#c3-pl1-pl2-and-egse-used-the-old-stack-pinout) | PL1, PL2, EGSE | Old stack pinout: plugging them in shorted `SOLAR_Z` to ground | Moved to the current pinout |
| [C4](#c4-adcs-two-chips-with-the-same-i2c-address) | ADCS H-bridge | U5 and U7 both answered at I2C address 0x30 | U5 is now 0x31 |
| [C5](#c5-adcs-the-coil-pairs-worked-against-each-other) | ADCS H-bridge | The two coils of every axis worked against each other | Second coil of each pair reversed |
| [C6](#c6-lateral-board-the-temperature-sensor-had-no-ground) | Lateral | Temperature sensor IC1 had no ground | Copied the layout of the deploy version |
| [C7](#c7-pl2-ph_pl-was-shorted-to-a-leftover-circuit) | PL2 | `PH_PL` touched a leftover circuit | Leftover circuit removed |
| [C8](#c8-eps-r5-would-have-shorted-the-battery) | EPS | R5 is 10 MΩ, but its part number was a 75 mΩ resistor across the battery | Correct part number |
| [C9](#c9-l-band-top-board-burn-resistors-on-a-microcontroller-pin) | L-band top | Burn resistors wired directly to a microcontroller pin | Load switch added |
| [H1](#h1-bottom-board-kill-switches-rated-for-01-a) | Bottom | Kill switches rated for 0.1 A carry the battery current | Same switch in its 2 A version |
| [H2](#h2-burn-current-at-the-limit-of-the-supply) | Lateral deploy, L-band top | Two burn resistors overload the 3.3 V supply | Only one is fitted |
| [H3](#h3-bottom-board-and-pl2-photodiode-reversed) | Bottom, PL2 | Photodiode reversed | Turned around |
| [H4](#h4-eps-charger-configuration-resistors-all-fitted) | EPS, EGSE | Charge voltage undefined | Set to 4.10 V |
| [H5](#h5-eps-battery-thermistor-fed-from-the-wrong-supply) | EPS | Charging would stop at 28 °C and never because of cold | Charger's own check switched off, left to the software |
| [H6](#h6-adcs-battery-current-through-030-mm-tracks) | ADCS H-bridge | Battery current through 0.30 mm tracks | Widened to 0.8 mm and more |
| [H7](#h7-adcs-coil-driver-reference-and-current-sense) | ADCS H-bridge | Wrong sense resistors, reference too high | Correct part number; reference set by software |
| [H8](#h8-pl1-camera-connection) | PL1 | Camera RX wired to the OBC's RX, and TX to TX | Lines crossed |
| [H9](#h9-face-boards-temperature-sensor-address-resistors) | All five face boards | Address resistors shorted the supply | One address per board, unused positions not fitted |

Contents: [1 Critical](#1-critical-fixed) · [2 High](#2-high-fixed) · [3 Medium and low](#3-medium-and-low) ·
[4 3D view](#4-3d-view-fixed) · [5 Repository](#5-repository) · [6 Checked and correct](#6-checked-and-correct) ·
[7 Not verified](#7-not-verified) · [8 How it was checked](#8-how-it-was-checked) · [Sources](#sources)

Coordinates are in millimetres, as shown at the bottom of the KiCad window.

---

## 1. Critical (fixed)

### C1. Bottom board: the coil was bypassed

![Front copper joining the start and the end of the bottom board's coil](img/botboard_coil_bypass.png)

*Before the fix.*

Tracks on the front copper joined J1 pin 3 (coil start) directly to D2 pin 2 (coil end). The current took that 63 mm path
instead of the 9.7 m coil, so the coil made no field and its driver saw almost a short circuit. DRC cannot see it, because
all that copper has the same net name.

- **Changed:** the content of branch `fix/bottom-coil` (`11586ac`, by Benito) is included here. Measured: all four spirals in
  series, 9.8 m, 107 turns.
- **Which boards are affected:** only those made from commit `cc003e8` (7 October 2026) or later. The coil is good in the five
  versions before it, back to June 2024.

### C2. Every coil was in series with an LED

The only link between each coil and its return pin was a 0402 footprint with value "LED": D2 on the bottom, lateral and
lateral deploy boards, D1 on the Y magnetorquer. The note next to it in the schematic says "magnetorquer netie", so a net tie
was intended. Assembled as drawn, no coil would work: each H-bridge drives two boards in series, and two LEDs need more than
the 3.3 V supply. With nothing fitted, the coil is open.

- **Changed:** a KiCad net tie (NT1) on all four boards. It is plain copper, so there is nothing to order or solder.
- **Boards that already exist:** bridge the two LED pads with solder or a 0 Ω resistor.

### C3. PL1, PL2 and EGSE used the old stack pinout

EPS, OBC and ADCS changed five stack pins on 22 and 23 October 2024. The other boards did not follow, or only partly.
The connectors are in the same position on all of them, so they do mate, and that shorted `SOLAR_Z` to ground.

| Stack pin | EPS, OBC, ADCS H-bridge | PL2 before | PL1 before | EGSE before |
|---|---|---|---|---|
| J2.10 | `SOLAR_Z` | **`GND`** | **`GND`** | **`GND`** |
| J3.1 | `GND` | **`SOLAR_Z`** | **`SOLAR_Z`** | **`SOLAR_Z`** |
| J1.7 | `SCL3` | `SCL3` | `NC` | `NC` |
| J4.10 | `PH_PL` | `PH_PL` | `SCL3` | `SCL3` |
| J3.4 | `STM32_PA9` | `RST_DRIVERS` | `RST_DRIVERS` | `RST_DRIVERS` |

- **Changed:** all three boards now follow the first column. The names `BAT-` (PL1) and `CHGOFF` (PL2) became `BATT-` and
  `CHRGOFF`. On the EGSE, the `SOLAR_Z` track was routed again to its eight connector positions.
- **Boards that already exist** still have the old pinout. Do not plug an old PL1, PL2 or EGSE into the current EPS, OBC or ADCS.

### C4. ADCS: two chips with the same I2C address

Motor driver U5 and magnetometer U7 share the bus `SDA3`/`SCL3`, and both answered at 7-bit address 0x30. Neither could be used
reliably.

- **Changed:** U5 pin 10 (A0) is now unconnected, which its datasheet lists as 0x31. Pin 9 (A1), which got its ground through
  pin 10, has its own track.
- **Address notes** in the schematic now match the wiring: U5 0x31, U8 0x33 (it said `0001b`), U9 0x34.
- **For the software:** the X driver moves from 0x30 to 0x31.

### C5. ADCS: the coil pairs worked against each other

Each H-bridge drives the coils of two opposite boards in series. How the boards are mounted decides whether the two fields add
up. The positions were taken from the FreeCAD assembly on branch `kicad-sync`: the lateral boards face inwards, towards each
other, while the bottom board and the Y magnetorquer both face up.

| Axis | Boards | Combined coil area before | Now |
|---|---|---|---|
| X | J7 and J6, driver U5 | about 0 | 1058 cm² |
| Z | J9 and J8, driver U9 | about 0 | 1058 cm² |
| Y | J12 and J11, driver U8 | 242 cm² | 804 cm² |

- **Changed:** the second coil of each pair is connected in reverse. In the schematic, the three links in the "Breakout
  Connectors" box and the OUT2 labels of U5, U8 and U9 changed. On the PCB, pins 2 and 3 of J6, J8 and J11 swapped places.
- **For the software:** driving OUT1 high now points the field along the negative axis on X, Y and Z (towards the boards on J6,
  J11 and J8).
- **To confirm:** the cables must be straight. If an existing cable crosses pins 2 and 3, replace it. A compass next to the boards
  while a coil pair is on is enough to check.

### C6. Lateral board: the temperature sensor had no ground

![Isolated ground copper around IC1 on the lateral board](img/latboard_ic1_ground.png)

*Before the fix.*

A 51.5 mm² piece of ground copper on the front of `pq_latboard` was cut off from the rest by the `VCC` track and the signals of
J1. It held the ground pins of IC1, C1, GA0, GA1 and GA2, so the sensor could not work. It had been like that since at least
October 2024.

- **Changed:** C1 and the `VCC` track now follow the layout of `pq_latboard_deploy`, which had already solved it.

### C7. PL2: `PH_PL` was shorted to a leftover circuit

The `PH_PL` via at (103.25, 64.80) touched a track of an op-amp circuit that was still on the PCB, although it was removed from
the schematic in August 2025 (`14d393e`).

- **Changed:** U5, C35, R8 and R9 and their 30 tracks and vias are gone. PCB and schematic match again.

### C8. EPS: R5 would have shorted the battery

R5 connects `KILLSWITCH+` (the battery, after the kill switches) to ground. Its value is 10 MΩ, but its part number had been
copied from R4, a 75 mΩ resistor.

- **Changed:** R5 is now Vishay `CRCW080510M0FKEA` (10 MΩ, 1 %, 0805). The supplier code is left empty for whoever orders it.

### C9. L-band top board: burn resistors on a microcontroller pin

![The new switch U1 with R3 and C2 next to the two burn resistors](img/lband_burn_switch.jpg)

R1 and R2 (2.5 Ω in parallel) went from `STM32_PA15` straight to ground. They need about 1.3 A; a microcontroller pin gives about
20 mA. The antenna would not deploy, and the pin could be damaged.

- **Changed:** U1, a BD2232G load switch like the ones on the OBC, now feeds the burn resistor from `3V3_PERM`. `STM32_PA15` only
  switches it on, so the software does not change. C2 (1 µF) is its input capacitor. The copper for the burn current is at least
  1 mm wide, except for the last millimetre to pin 1 of U1.
- **R3 (4.7 kΩ) must stay.** The STM32 pulls PA15 up at every reset, because it is also a debug pin. Without R3 the switch would
  turn on and release the antenna at power-up. With it, the pin stays below
  0.55 V during reset, and the switch is certain to be off below 0.8 V.
- **Ground contact added:** the burn current returned only through the mounting holes, because the board had no ground pin in the
  stack. It now has one, J1.9 (ground on every stack board), next to J1.10, which brings in the 3.3 V.
- **To confirm:** the burn test of [H2](#h2-burn-current-at-the-limit-of-the-supply).

---

## 2. High (fixed)

These would have worked only partly, or outside the ratings of a part.

### H1. Bottom board: kill switches rated for 0.1 A

KS1 and KS2 were Omron D2F-01L parts. The "01" versions are for signals, up to 0.1 A at 30 V DC, but they carry the whole
battery current.

- **Changed:** KS1 is now `D2F-L-A1` and KS2 is `D2F-L-A`, both for 2 A at 30 V DC. Body and pins are the same, so the PCB does
  not change. The supplier codes are left empty for whoever orders them.
- **Boards that already exist:** check which switches they have.

### H2. Burn current at the limit of the supply

The lateral deploy board and the L-band top board have two 5 Ω burn resistors in parallel, about 1.3 A from 3.3 V. The BD2232G
switch starts to limit between 1.15 and 1.40 A, then drops to about 0.5 A, and the 3.3 V regulator (ISL9120) is rated for
800 mA. The antenna might not burn free, or the 3.3 V rail could dip and reset the satellite.

- **Changed:** only R1 is fitted, which draws 0.65 A. R2 is marked "do not populate" and stays as a spare position.
- **To confirm:** that one resistor cuts the wire, on the bench with the real EPS. R1 is a 0.5 W part and dissipates about
  2 W, so keep the pulses short.
- **For the software:** only about 150 mA of the regulator's rating is left for everything else. Switch off the coils and
  the radio transmitter before burning.

### H3. Bottom board and PL2: photodiode reversed

The amplifiers on the ADCS need the cathode of each SLCD-61N8 on the `PH` signal. The cathode is the back of the
diode, pad 2. On these two boards pad 2 went to ground, so their channels would stay at 0 V.

- **Changed:** on both boards, pad 2 of D1 is now on the signal and pad 1 on ground. On PL2, pad 2 also has the 2.0 x 2.0 mm of
  the current footprint (it was 1.2 x 1.2 mm), so D1 and a ground via moved by up to 1 mm.
- **Cause:** the library symbol exists in two versions with the pins swapped. The other face boards are wired correctly, but their
  schematics still use the old symbol, which draws the diode the wrong way round.
- **To confirm:** light an existing bottom board and a lateral board with a lamp. Only the lateral one should give a signal.

### H4. EPS: charger configuration resistors all fitted

RFV0 to RFV2 pull the LTC4040 pins F0 to F2 up, and RFG0 to RFG2 pull them down. All six were to be fitted, so each pin sat at
half the supply and the charge voltage was undefined.

- **Changed:** RFG0 to RFG2 are marked "do not populate". All three pins are high, which selects Li-ion at 4.10 V. The part number is
  now a 1 kΩ in 0603, like the footprint. The EGSE has the same circuit and got the same change (RFG1 to RFG3).
- **For another voltage,** move the resistor of that pin from RFV to RFG: 4.05 V with F0 low, 4.00 V with F1 low, 3.95 V with both low.
- **To confirm:** that the battery allows 4.10 V.

### H5. EPS: battery thermistor fed from the wrong supply

The LTC4040 compares its NTC pin with its own input voltage (4.41 V), but RBIAS1 feeds the thermistor from `3V3_PERM`. Charging
would have stopped at about 28 °C, and the protection against cold would never have acted.

- **Changed:** the NTC pin of U4 is connected to ground, which switches this function off. RBIAS1 stays, because the OBC reads the
  thermistor through `BATT_NTC`. A note in the schematic explains it.
- **For the software:** the battery now depends on it. Stop charging through `CHRGOFF` outside the temperatures that the
  battery datasheet allows for charging.
- **Decided on 24 December: the battery keeps charging while the OBC is off,** so that a flat battery can recover. The new resistor
  R10 on the EPS (10 kΩ, `CRCW060310K0FKEA`, the same part as RBIAS1) holds `CHRGOFF` at ground, which means charging. The OBC still
  stops the charger by setting the line high. Before, no board set this line while the OBC was off, although the LTC4040 datasheet
  says that this pin must not be left open.
- **Remaining risk:** while the OBC is off, nothing checks the battery temperature.

### H6. ADCS: battery current through 0.30 mm tracks

`KILLSWITCH+` and `BATT-` carry the whole battery current across the ADCS H-bridge board, from J11 to J1, and were 0.30 mm wide.

| Net | Resistance before | Now |
|---|---|---|
| `KILLSWITCH+`, J11.11 to J1.4 | 57 mΩ | 21 mΩ |
| `BATT-`, J11.10 to J1.6 | 54 mΩ | 19 mΩ |

- **Changed:** both are now 0.8 mm wide, the most that fits between connectors J5 and J10. `BATT-` ends on inner layer 3, up to
  1.5 mm wide. To make room, short pieces of `SCL3` and `ADC_PH` were routed again and one ground via moved by 0.3 mm.
- **Not changed:** `BURNCOMMS` stays at 0.30 mm. With one burn resistor (H2) it loses only 0.06 V.

### H7. ADCS: coil driver reference and current sense

- **Current sense, changed:** R13 to R15 are 22 kΩ, but their part number was 100 Ω, which would have removed the current limit. It is
  now `AC0603FR-0722KL` (22 kΩ).
- **Reference, for the software:** VREF of the three DRV8214 is tied to 3.3 V, the same as VM. The datasheet asks for at least 1.25 V
  less than VM, so the current limit and the stall detection are not reliable. The outputs do work. Set one of these at start-up:
  - `IMODE` = 00b switches the current limit off. The resistance of the coils keeps the current at about 75 to 100 mA.
  - `INT_VREF` = 1b with `CS_GAIN_SEL` = 000b uses the internal 0.5 V reference, for a limit of 101 mA.

### H8. PL1: camera connection

The camera's RX went to the OBC's RX (PC11), and its TX to the OBC's TX (PC10).

- **Changed:** the two lines are crossed on PL1, in the schematic and on the PCB.
- **For the software:** use the normal UART pins. Only PL1 boards that already exist need the STM32's RX/TX swap.
- **Mechanical fit:** the board has holes for the four screws of the camera. The fifth pin of the camera model had no hole, so there is
  one now (1 mm, not connected). Compare the footprint with the real module before ordering. An earlier version of this report said
  that the screw holes were missing too. That was wrong.

### H9. Face boards: temperature sensor address resistors

Three 0 Ω resistors set the address of each TCN75A: for A0, A1 and A2, either VA (to the supply) or GA (to ground). On all five face
boards all six were to be fitted, which shorts the supply to ground three times. Their part number was also 5 kΩ, not 0 Ω.

- **Changed:** each board has its own address, the unused positions are marked "do not populate", and this table is in every
  schematic. The part number is now `CRCW08050000Z0EA` (0 Ω).

| Address | Board | Fit |
|---|---|---|
| 0x48 | Lateral 1 | GA0, GA1, GA2 |
| 0x49 | Lateral 2 | VA0, GA1, GA2 |
| 0x4A | Lateral 3 | GA0, VA1, GA2 |
| 0x4B | Lateral deploy | VA0, VA1, GA2 |
| 0x4C | Top, either version | GA0, GA1, VA2 |
| 0x4D | Bottom | VA0, GA1, VA2 |

- **When ordering assembled boards:** the lateral design is drawn as number 1. Order numbers 2 and 3 as variants, with their row of
  the table, and mark the address on the board: the three options are printed on it. Also decide which number goes on which face, so that the software knows where each reading comes from.

---

## 3. Medium and low

Everything here is corrected unless it says **open** or "left as it is". Where a part was changed, the new part number is in the schematic
and on the PCB. The supplier code is empty when it could not be confirmed.

### 3.1 Found while working through the list

| # | Board | Problem | State |
|---|---|---|---|
| N1 | ADCS and Y magnetorquer | J12 of the ADCS and J1 of the Y magnetorquer were both sockets, so they could not connect. J12 was also drawn on the lower side, with its 4 mm tails pointing up at the solar converters of the EPS | J12 is now a pin header fitted from above: `MTLW-102-05-G-S-230` (Samtec). See below |
| N2 | Stack | The assembly model has 4.6 mm spacers, but the bodies of the stack sockets (CES) are 5.08 mm tall. With them, each board sits about 0.5 mm higher than drawn | **Open.** The pins connect well with a gap of 5.1 to 6.5 mm |
| N3 | OBC | Stack sockets with short tails (`CES-110-01`, 3.25 mm). They only reach through the board, so they would not connect to the EPS, which is below the OBC in the assembly model | Same part as on EPS and ADCS: `CES-110-02-L-S`, tails of 5.66 mm |
| N4 | PL2 | L10, the coil of the 5 V converter, was a signal inductor for 30 mA. The converter needs peaks of about 150 mA | `MBKK1608T4R7M`, 370 mA, same size and value |
| N5 | PL2 | The part number of oscillator Y1 had no frequency. Its supplier code is the 16 MHz version, but its footprint is named after the 32 MHz one, and the tuner accepts 12 to 30 MHz | `ECS-TXO-2016MV-160-TR`, 16 MHz |
| N6 | PL2 | All capacitors and coils had a second part number that was wrong: 10 pF for 32 capacitors, 10 µF for C28 and C29, and 100 nH for the 10 coils. Their LCSC codes were also copies | One part number per part, in every field |
| N7 | ADCS, EGSE | The harness connector parts were for vertical headers (Molex 504449 and 203556), but the footprints are for the right-angle series | `202396-0307`, `-0907`, `-1007` and `-1507`. They mate with housing 501330: check that your cables have it |
| N8 | Ten boards | Ground copper ran right up to the board edge (0.1 mm from it on the OBC), where cutting the board out can expose or tear it | Pulled back to 0.2 mm, and the rule is now in every project |
| N9 | EGSE | R2, which sets the charge current, is 2 kΩ, but its part number was 14 kΩ | `RC0603FR-132KL`, 2 kΩ |
| N10 | EGSE | The fabrication files in `pq_egse/manufacturing/` were from April 2023, with the old stack pinout of [C3](#c3-pl1-pl2-and-egse-used-the-old-stack-pinout) | Exported again from the corrected board |

**N1 in detail.** The coil of the Y magnetorquer is driven through this connection, so it has to work. The plastic of the new header sits on the
upper side of the ADCS, and its long pins go down through the board into the socket J1.

- **Fit:** with the 4.7 mm of the assembly model between the two boards, the pins go 3.3 mm into the 3.75 mm high socket. Each one meets the right
  contact, 0.02 mm off centre. A distance of 4.4 to 5.5 mm should work.
- **Space under the EPS:** the header stands 2.67 mm above the ADCS. At least 0.9 mm stays free under the parts of the EPS.
- **Assembly:** solder it from below and keep the solder off the pins, because they are the contacts. The board says LONG PINS DOWN next to it.
- **Other part:** `HTSW-102-07-G-S` has the same long pins, but its upper ends must be cut flush with the plastic. Uncut, they would touch the EPS.
- **ADCS boards that already exist** have the same holes, so their socket can be replaced by this header. Their two Y coils still work against
  each other, though ([C5](#c5-adcs-the-coil-pairs-worked-against-each-other)).
- **On the EGSE** nothing changes. The pins stay 0.8 mm above it when the ADCS is plugged in.

**If you already have boards or parts,** check N3 to N7 and N9 against them.

### 3.2 All boards

- **C1 on the five face boards** is now a 1 µF part (`GRM188R61A105KA61D`). The old part number was 100 nF.
- **Name, revision and title block** are filled in on all current boards. The lateral boards also have a field to mark their address.
- **DRC rules that had been switched off are on again:** distance from copper to the board edge (0.2 mm), overlapping parts on ADCS and
  OBC, board outline on OBC, and thermal connections on ADCS, OBC and bottom. The last one now accepts a single copper bridge (also on PL1),
  because the pads it reported carry little current or are joined to ground on other layers too.
- **Open: file formats are mixed.** The top board, PL1, PL2 and the EGSE are in KiCad 7 or 8 format, the other current boards in KiCad 10 format.
  Saving those four in KiCad 10 solves it.
- **Check availability when ordering:** Murata is ending the production of part of its GRM capacitor series, which many boards use. Where this
  revision needed a part that no board had yet, it is not from that series.

### 3.3 ADCS H-bridge (`pq_adcs/PQ_ADCS_HBridge`)

| Item | Change |
|---|---|
| U7 magnetometer | New capacitor C21 (1 µF), 2.6 to 3.1 mm from its supply pins. The closest one was 10 mm away |
| C15, C8, C10 | C15 is now 10 µF instead of 100 nF. C8 and C10 are now 0603 parts, like their footprints (they were 0201) |
| J12 | Pin header fitted from above instead of a socket on the lower side ([N1](#31-found-while-working-through-the-list)). Its footprint is in the project (`ADCS.pretty`) |
| C11 to C14, C16 to C20, U5, U8, U9 | Part numbers added |
| Texts | "subsystem" spelled correctly; `-X` and `+X` readable from the back; `Y-` is now `-Y` |

- **Left as it is:** the capacitors of the amplifiers U1 to U3 are 6 to 12 mm away. These amplifiers work below 8 kHz, and each one has a via
  straight to the 3.3 V plane.
- **Left as it is:** five pairs of parts are closer than KiCad's margins (U4 with C9, C10 and J12, J5 with J10, R10 with C6). The parts themselves do not touch.
- **Good to know:** `ADCS_POWER` only wakes the coil drivers. Their supply is always on `3V3_PERM`.

### 3.4 EPS (`pq_eps/PQ_EPS`)

| Item | Change |
|---|---|
| 22 parts smaller than their footprint | Now parts of the right size with the same value: C1, C3, CF1 to CF3, CIN1 to CIN3, CINSNS1 to CINSNS3, COUTSNS1 to COUTSNS3, RF1 to RF6, RFB1, RPF2 |
| No part number | Added for J5, R1 to R3, R6 to R9 and RBIAS1 |
| D1 to D3 | 5 V protection diodes `PTVS5V0S1UR` (Nexperia, SOD-123W) instead of the 18 V `SMM4F18A`. New footprint in the same place, tracks adapted |
| DNC1, DNC2 | Marked "do not populate". They pulled I2C bus 1 up to the battery, and the OBC already has pull-ups to 3.3 V |
| RS1 to RS3 | The supplier code was for 510 mΩ instead of 300 mΩ. Removed |
| Names | `CHOUT` and `VSYS` were the same net. It is now `VSYS` everywhere. Old dates and version numbers removed |
| Symbol library table | Two links to `/home/rogeraj/Downloads/...` removed. Nothing used them |

- **Why D1 to D3 changed:** the 18 V parts only start to conduct at about 21 V, and the outputs of the solar converters allow 5.5 V. ST fits the
  5 V type (`SMM4F5.0`) in this place on both of its own boards with this converter. That one is obsolete, so D1 to D3 are now the equivalent from
  Nexperia: 400 W, and at most 9.2 V during a strong surge.
- **Good to know:** a 5 V diode of this kind starts to conduct at 6.4 to 7 V, so a spike can still go above 5.5 V for a moment. ST's own choice
  behaves the same. As a second source, `SMF5V0A` from Vishay fits the same pads, with half the surge power.

### 3.5 OBC and COMMS (`pq_obc_comms`)

| Item | Change |
|---|---|
| R6, R9 to R12 | Now a 10 kΩ part (`CRCW040210K0FKED`). The old part number was 20 kΩ |
| D1, D2 | Readable value: `RBS1LAM40ATR`. Same on the EGSE |
| U5 | One of its two part numbers was another chip. Both are now `BGS12PL6E6327XTSA1` |
| Ground plane, inner layer 1 | Six ground vias join the three strips beside J1, J2 and J3 to the ground on the other layers |
| Pin setup file | `STM32L476RG_config.ioc` was from November 2022. It now matches the schematic, pin by pin |

- **The pin file had a dangerous setting:** PA10 was an output, although the radio drives that line (`DIO1`). It is an interrupt input now. The file
  also has I2C bus 3, both thermistor and photodiode inputs, the four switch outputs, the names of the lines and the 12 MHz crystal. It was edited as
  text, so **open it once in STM32CubeMX** and check it.
- **Left as it is: crystal X1.** It is made for 18 pF and sees about 14 pF, so the clock runs roughly 20 ppm fast. That does not matter for the
  microcontroller. Larger capacitors would bring this crystal (100 Ω) close to the limit of what the STM32 can start.
- **Left as it is: no capacitors at the outputs of the load switches.** The datasheet leaves them to the application, and the loads are resistors, logic
  inputs, or PL2, which has its own.

### 3.6 Bottom board (`pq_botboard`)

| Item | Change |
|---|---|
| Battery pads | Now in the schematic as BT1 to BT4, so KiCad no longer deletes them, and marked + and − on the board. Their footprint is in the project (`BotBoard.pretty`) |
| Regulator U1 | R1 = 205 kΩ and R2 = 30.1 kΩ, still 3.9 V. The old values were outside the datasheet's range, and the voltage could be off by up to 0.34 V (now 0.2 V) |
| C2, C3, D3, R1, R2, U1 | Part numbers added |
| J1, J2 | Value and part number are now the 15-pin and 8-pin connectors that match the footprints |
| Leftovers | Track stub removed; labels and logos moved away from pads. PCB and schematic now match completely |

- **Good to know:** U1 limits the voltage when charging through the umbilical, but not the current. Set a current limit on the external supply.

### 3.7 Lateral boards and Y magnetorquer

- **Coil vias moved.** They were 0.10 mm (lateral boards) and 0.07 mm (Y magnetorquer) away from other turns of the same coil, which DRC cannot
  see. The distance is now 0.30 and 0.27 mm.
- **J1 on the lateral boards** is now `53261-1071`; the old part number was incomplete. J2 has a part number.
- **Libraries:** the lateral board with antenna no longer points to `C:/Users/barbe/Desktop/...`. Its burn resistor footprint is in the
  project (`Custom.pretty`).
- **Left as it is:** the label `BURNCOMMS` on the lateral board documents a connector pin that this version does not use. A few logos are cut by holes.

### 3.8 Top boards

- **IC1** has the value of the part that is really used, `TCN75AVOA713`.
- **L-band, ground contact:** J1.9 added ([C9](#c9-l-band-top-board-burn-resistors-on-a-microcontroller-pin)).
- **L-band, names:** the stack contacts are now called after their connector and pin: J1.7, J1.9, J1.10, J2.1, J4.4 and J4.10. The old names were
  misleading: `J1.1` was pin 7.
- **L-band, layout:** the ground via next to the hole at (77.5, 58.0) moved from 0.07 to 0.61 mm. The logo that was cut by that hole moved too.
- **L-band, libraries:** 30 links to `C:/Users/barbe/Desktop/...` removed. The two special footprints are in the project (`Custom.pretty`), and
  PCB and schematic now match.
- **Left as it is:** labels such as `SOLAR_Y` and `BURNCOMMS` on the top board document connector pins that it does not use.

### 3.9 PL1 and PL2

| Item | Change |
|---|---|
| PL1 connectors | Part number added: `BBL-110-G-F`, as on PL2 |
| PL2 R10, R11 | 360 kΩ and 120 kΩ parts. Both part numbers were 2 kΩ, which would have set the 5 V supply wrong |
| PL2 C28 to C31, C33 | Parts of the right size with the same value |
| PL2 U2, U3 | Seven new capacitors, C35 to C41, on the free front side. Each is 1.1 to 3.3 mm from its supply pin and has its own ground via, as the datasheets ask. The closest ones were 9 to 14 mm away |
| PL2 part numbers | Complete, orderable numbers for J1 to J4, U2, U3, U4 and Y1 |
| PL2 texts | "add stowing & deployment mechanism" removed; three logos moved to make room |

- **Left as it is:** the 34 unconnected labels on PL1 document the pins of the stack.
- **Open: clock level at the tuner.** Y1 gives the full 3.3 V, and the datasheet allows 0.5 to 2.0 V at the `XTAL` input of the MAX2121. Measure it on an existing
  board, and add a divider if it is too high.

### 3.10 EGSE and slider plate

- **EGSE, connectors:** J13 to J23 and J26 have the value of the part that is used, `HTSW-110-07-G-S`. J39 and J51 are the 15-pin version, like the footprint.
- **EGSE, part numbers:** 102 parts now have them in the same fields as the other boards. Before, they were in three different fields,
  and 17 parts had none. Only J72, a test pin, is still without one.
- **EGSE, `MAG+Y`:** the missing track to pin 2 of J66 is there.
- **EGSE, reading its DRC:** 89 "unconnected" items are normal. The links between the ADCS position and the panels share net names
  with the stack bus, but they are joined only through the plugged-in ADCS. A real missing track is easy to overlook among them.
- **Slider plate** (`pq_botnotsobot`)**:** the title no longer crosses the cut-outs, two logos that existed only in the schematic are gone, and the
  switches are excluded from the parts list, because they are soldered on the bottom board.

---

## 4. 3D view (fixed)

![Four boards before and after the fix](img/3d_before_after.jpg)

*Top: `main` as KiCad 10 shows it, without `.wrl` files (simulated in KiCad 9). Bottom: after this revision.*

### Causes

| Cause | Where |
|---|---|
| Links use `${KICAD_NSL_DIR}`, the NanoSat Lab library, which is not in the repository. One of its folders was also renamed, so some links fail even with it | Most boards |
| Links to one person's computer (`C:/Users/barbe/...`, `C:\Users\lidia\...`) | L-band top, EGSE |
| Only a file name, without folder | Lateral deploy R1 and R2, L-band top J1 |
| No model assigned at all | ADCS U5, U8, U9; solar cells; PL2 J5, J8; EGSE J42, J54, J55 |
| A KiCad model that does not exist in KiCad 9 or 10 | L-band top TP1 |
| `.wrl` links. KiCad 10 ships its library only as `.step`, so these standard parts (resistors, capacitors, chips) vanish there | 315 links |

### What was done

The missing models are now in [`3dmodels/`](../3dmodels/README.md) (40 files, 8.5 MB), linked with paths inside the
repository. No library or variable is needed. The 315 `.wrl` links now point to the `.step` file of the same part. (Seven of those
parts, three LEDs and four parts of PL2, were then removed by the fixes in section 1.)

| Board | Parts fixed | `.wrl` links updated |
|---|---|---|
| ADCS H-bridge | 21 | 23 |
| ADCS (old, `PQ_ADCS`) | 18 | 27 |
| EPS | 14 | 67 |
| OBC and COMMS | 11 | 53 |
| Bottom | 6 | 1 |
| Lateral | 3 | 10 |
| Lateral deploy | 5 | 9 |
| Top | 2 | 8 |
| L-band top | 13 | 0 |
| Y magnetorquer | 1 | 1 |
| PL1 | 5 | 0 |
| PL2 | 14 | 58 |
| EGSE | 45 | 58 |
| Botnotsobot | 2 (still hidden) | 0 |
| **Total** | **160** | **315** |

Two models that were misplaced are also corrected: ADCS J5 (0.47 mm off) and the photodiodes D1, D3 and D4 of the L-band
top board (turned 180°).

- **The stack sockets now show the real part.** The old model was another series, 0.5 mm lower and with short tails, which hid N1 and N2.
- **The two switches on Botnotsobot stay hidden.** Their links work now, but the file has kept them switched off since February
  2023: that plate has no copper, and the switches are wired and shown on the bottom board. To see them here too, tick "Show"
  in the 3D model list of the footprint.
- **The solar cell, burn resistors, stack sockets, test point and banana jacks are simplified shapes.** The solar cell's 0.3 mm thickness is
  assumed, so check it before using it for clearances.
- **Not touched:** the `_old` boards and `pq_pl2/Imports`, which are superseded.
- **To keep it working:** put new models in `3dmodels/` and avoid restoring 3D models with "Update Footprints from
  Library". The steps are in [`3dmodels/README.md`](../3dmodels/README.md).

---

## 5. Repository

### Branches not merged

| Branch | State | Suggestion |
|---|---|---|
| `fix/bottom-coil` | 1 commit, conflicts with this branch in `PQ_BotBoard.kicad_pcb` | Its content is already included here (C1). Close it, or merge it so that its author keeps the credit and take this branch's version of that file |
| `kicad-sync` | 12 commits, merges cleanly | Review and merge. It renews most STEP exports. Its script needs `KICAD_NSL_DIR`; after this 3D fix the boards no longer do |
| `IEEE`, `bottom_holes_raise`, `modification_lateral_GNDs` | 44 to 53 commits behind, with conflicts | Decide whether anything is still needed, then delete |
| `fix(adcs)-coils-and-footprints` | No commits of its own | If someone is working on the ADCS coils, tell them that C5 is solved here |
| `ADCS_HBridge`, `adcs_hbridge_revision`, `eps_updated`, `Lateral_and_bottom_connectors` | Already in `main` | Can be deleted |

**Solar cell in the assembly.** The `kicad-sync` assembly places a separate solar cell of 41.71 x 33.01 mm, the size of the cells used
before October 2023. The boards now use the Lighttricity S3040, 40.64 x 30.73 mm, and their 3D models include it. After merging
both, the cell would appear twice: remove the separate one.

### Exports

| Files | State |
|---|---|
| STEP of the lateral deploy and L-band top boards | Exported again. Both were copies of another board |
| STEP of PL2 | Exported again. It was from 2023 |
| Test files `production/netlist.ipc` of six boards | Exported again. They were from 2023. KiCad 9.0.2 writes a random number at the end of every via line; here it is corrected to `S3` (via covered on both sides), as in the old files |
| Fabrication files of the EGSE | Exported again ([N10](#31-found-while-working-through-the-list)) |
| Other STEP files | **Old.** Merge `kicad-sync` and run its script. It exports the other nine boards again and updates the assembly |
| Interactive BOMs of OBC and PL2 | **Old.** Export them again with the KiCad plugin before assembling boards, or delete them |
| DXF outlines and silkscreens | From 2023. The outlines did not change, the silkscreens did |

### README and leftover files

- **README corrected:** what BFCG-162W, SLCD-61N8 and the crystals are, thickness of the face boards, axis names, the two boards that
  were not listed, and the KiCad version.
- **Eleven leftover files removed** from the current projects: KiCad caches and window settings, one backup copy, a plot log, a web link and three empty
  placeholders. They are still in the Git history.

---

## 6. Checked and correct

- **Stack pinout:** all 40 pins now agree on EPS, OBC, ADCS, PL1, PL2 and EGSE. The six contacts of the L-band top board match
  too, also in position.
  The EGSE calls `SWO` `STM32_PB3`, which is the same pin.
- **Panel connectors:** J6 to J12 of the ADCS match the connectors of the panels, pin by pin.
- **Coils:** all four coil boards have every turn in series and no shorted turns. Both boards of each pair now push in the same
  direction, checked twice with separate calculations.
- **EPS:** solar converters set to 4.41 V, below their 4.8 V limit and the 5 V of D1 to D3. One solar cell gives about 2.7 V, so it cannot push
  the output any higher. `BYPS` of the ISL9120 and `OVSNS` of the LTC4040 are wired
  correctly. CLPROG of the LTC4040 needs no resistor, because it is an output that reports the input current. R4 (75 mΩ) limits
  that current to 333 mA.
- **PCB and schematic match** on every board. The only differences left are the "do not populate" marks of the top board and the EGSE
  ([section 8](#8-how-it-was-checked)), and logos and library links on the EGSE.
- **Part numbers:** size and value agree with the schematic and the footprint on all current boards.

## 7. Not verified

- **LTC4040:** only extracts of the datasheet could be read (H5).
- **LT3048:** the inductor (N4) was chosen from a calculation of the peak current, because the datasheet could not be opened.
- **`PTVS5V0S1UR` (EPS D1 to D3):** the values come from Nexperia's product page and from distributors, as quoted by a web search. The datasheet
  could not be opened.
- **Connectors:** Pico-Clasp and PicoBlade contacts are rated for 1 A. The whole battery current goes through one contact of each, so keep it below that.
- **New parts and values** of section 3, and R10 on the EPS (H5), have not been built or tested.
- **The pin setup file** of the OBC has not been opened in STM32CubeMX.
- **ISL9120:** the current it can give at higher input voltages (H2).
- **The burn switch (C9) and burning with one resistor (H2)** have not been tested.
- **The camera module of PL1 (H8)** and the spacers of the stack (N2) were compared only with their 3D models.
- **J12 of the ADCS (N1):** the distance to the Y magnetorquer comes from the assembly model. Harwin's page does not say how deep the contacts sit in
  the socket, so the upper limit of 5.5 mm is an estimate.
- **Harness wiring** between ADCS and panels: it is not documented here, and C5 depends on it.
- **Coil resistance** is an estimate from the copper thickness in the board files (35 µm): about 22 Ω per lateral or bottom coil
  and 12 Ω for the Y magnetorquer, so about 75 mA on X and Z and 100 mA on Y. Thinner inner copper means less current.
- **KiCad 10 itself was not used.** Boards in the newer format were converted to temporary KiCad 9 copies for the checks.
  Open each board once in KiCad 10, look at the 3D view and run DRC.

## 8. How it was checked

- **KiCad's own checks** (ERC and DRC, version 9.0.2) on 17 projects with their own rules. DRC was repeated with the
  switched-off rules turned back on for 12 boards: all in use except the EGSE and the old ADCS.
- **Connections:** nets of every stack and harness connector compared between boards.
- **Coils:** traced track by track to measure length, turns, direction and shortest path. Board positions come from the FreeCAD
  assembly on `kicad-sync`.
- **Part numbers:** every part number and supplier code of every part read; resistors, capacitors and inductors decoded and compared with value
  and footprint.
- **Datasheets** for the main chips, listed below.
- **3D fix:** all 14 boards compared with the previous version: only 3D model entries differed, and DRC gave the same results.
  Every link was resolved, and all boards were rendered and inspected.
- **Fixes of sections 1 and 2:** the connections of every changed board were compared before and after, and only the intended ones differ.
  DRC finds no new problem on any of the 14 boards, also with all rules switched on and all zones refilled. Ground copper was
  recomputed with KiCad's own filler. The parts list of each face board was exported to check that it fits the three resistors of
  its address. A trial merge with `kicad-sync` has no conflicts; for `fix/bottom-coil` see [section 5](#5-repository).
- **Changes of section 3:** the same comparisons, board by board. The pin setup file was compared with the netlist, and the new exports with the old ones.

DRC results with each project's rules, on `main` and on this branch:

| Board | Rule violations | Unconnected | Differences with schematic |
|---|---|---|---|
| ADCS H-bridge | 22 → 26, with more rules on | 0 | 0 |
| ADCS (old) | 22 → 22 | 0 | 0 |
| EPS | 25 → 22 | 0 | 0 |
| OBC and COMMS | 0 → 0, with more rules on | 0 | 0 |
| Bottom | **29 → 1** | 0 | **8 → 0** |
| Lateral | 21 → 20 | **1 → 0** (C6) | 0 |
| Lateral deploy | 29 → 26, with more rules on | 0 | 0 |
| Top | 8 → 8 | 0 | 0 → 3 (see below) |
| L-band top | **37 → 24** | 0 | **7 → 0** |
| Y magnetorquer | 9 → 9 | 0 | 0 |
| PL1 | 5 → 5 | 0 | 0 |
| PL2 | **27 → 22** (the short of C7 is gone) | 0 | **4 → 0** |
| EGSE | 176 → 176 | 90 → 89 (by design) | **263 → 67** |
| Slider plate | 11 → 10 | 0 | **5 → 0** |

On the EGSE, one misplaced `BATT_NTC` label on a ground wire of the schematic caused 199 of the differences. It was removed.
Of the remaining 67, 64 are logos, unnamed parts and library links.

The three new differences on the top board, and three on the EGSE, only say that the "do not populate" mark is missing on the PCB. Both PCBs are
in KiCad 7 format, which cannot store it. After saving them in a newer format, "Update PCB from Schematic" adds it.

What remains is library links that do not resolve without the NanoSat Lab library, silkscreen, and parts close together on the ADCS and the EGSE.

## Sources

- DRV8214: <https://www.ti.com/lit/ds/symlink/drv8214.pdf>
- MMC5983MA: <https://mpython-docs-en.readthedocs.io/en/latest/_downloads/904b626be755c6b67b1cbb23966aeee9/MMC5983MA.pdf>
- BD2232G: <https://fscdn.rohm.com/en/products/databook/datasheet/ic/power/power_switch/bd2232g-e.pdf>
- ISL9120: <https://www.renesas.com/en/products/isl9120>
- LTC4040 (extracts only): <https://www.analog.com/media/en/technical-documentation/data-sheets/4040fb.pdf>
- LTC4040 demo board: [DC2118A manual](https://dtsheet.com/doc/1998574/dc2118a---demo-manual). Its "charger on" position connects `CHGOFF` to ground
- SPV1040: <https://www.st.com/resource/en/datasheet/spv1040.pdf>
- TPS7A7002: <https://www.ti.com/lit/ds/symlink/tps7a7002.pdf>
- TCN75A: <https://ww1.microchip.com/downloads/en/DeviceDoc/21935D.pdf>
- SLCD-61N8: <https://static.datasheets.com/doc/8572830-silonex-slcd-61n8-ds.pdf>
- PA15 pulled up at reset: [ST community answer](https://community.st.com/t5/stm32-mcus-products/keeping-pa15-low-during-the-init/m-p/201244)
- Resistors: [CRCW080510M0FKEA](https://www.digikey.com/en/products/detail/vishay-dale/CRCW080510M0FKEA/1176130) (EPS R5),
  [CRCW06034K70FKEA](https://www.digikey.ca/en/products/detail/vishay-dale/CRCW06034K70FKEA/1179885) (L-band R3),
  [CRCW06031K00FKEA](https://www.digikey.co.uk/en/products/detail/vishay-dale/CRCW06031K00FKEA/1179809) (charger settings),
  [AC0603FR-0722KL](https://www.digikey.com/en/products/detail/yageo/AC0603FR-0722KL/2827821) (ADCS R13 to R15),
  [CRCW08050000Z0EA](https://www.digikey.ca/en/products/detail/vishay-dale/CRCW08050000Z0EA/1175125) (sensor addresses)
- Stack sockets, Samtec SLW and CES: <https://docs.rs-online.com/4ac2/0900766b8169aa48.pdf>
- Stack pins, Samtec BBL: <https://media.onlinecomponents.com/productfiles/mf-smc/bbl.pdf>
- Pico-Clasp: [202396, right angle](https://docs.rs-online.com/d97c/A700000015397703.pdf), [504449, vertical](https://www.molex.com/en-us/products/part-detail/5044491007), [203556, vertical](https://uk.rs-online.com/web/p/pcb-headers/0406629P)
- Y magnetorquer socket: [M20-7810245 at Harwin](https://www.harwin.com/products/M20-7810245), [at DigiKey](https://www.digikey.co.uk/en/products/detail/harwin-inc/M20-7810245/6564943)
- ADCS J12: [Samtec TLW and MTLW catalogue page](https://suddendocs.samtec.com/catalog_english/tlw_th.pdf), [MTLW-102-05-G-S-230](https://www.samtec.com/products/mtlw-102-05-g-s-230), [TSW and HTSW catalogue page](https://suddendocs.samtec.com/catalog_english/tsw_th.pdf)
- MAX2121: [crystal range and input level](https://www.omo-ic.com/pdf/407819/MAX2121ETI-/P4-P6.html), [capacitor at every supply pin](https://dtsheet.com/model/2473084)
- LT5537, capacitors at the supply pin: <https://zh.datasheetq.com/pdf-html/453822/Linear/7page/LT5537.html>
- LT3048: <https://www.analog.com/en/products/lt3048.html>
- PL2 parts: [MBKK1608T4R7M](https://www.digikey.co.uk/en/products/detail/taiyo-yuden/MBKK1608T4R7M/5035131), [ECS-TXO-2016MV-160-TR](https://www.digikey.co.uk/en/products/detail/ecs-inc/ECS-TXO-2016MV-160-TR/16892943), [06035C333KAT2A](https://octopart.com/part/kyocera-avx/06035C333KAT2A), [GCM1885C2A270JA16D](https://www.digikey.co.uk/en/products/detail/murata-electronics/GCM1885C2A270JA16D/2591717)
- EPS and ADCS parts: [CL10A225KO8NNNC](https://www.digikey.co.uk/en/products/detail/samsung-electro-mechanics/CL10A225KO8NNNC/3889126), [CL31A107MQHNNNE](https://www.digikey.nl/en/products/detail/samsung-electro-mechanics/CL31A107MQHNNNE/3887440), [CL21A106KAYNNNE](https://www.digikey.co.uk/en/products/detail/samsung-electro-mechanics/CL21A106KAYNNNE/3890977), [C1608X7S1C155K080AC](https://uk.farnell.com/tdk/c1608x7s1c155k080ac/cap-1-5uf-16v-mlcc-0603/dp/3416133RL), [06035C103KAT2A](https://octopart.com/part/kyocera-avx/06035C103KAT2A), [CRCW060368K0FKEA](https://www.digikey.co.uk/en/products/detail/vishay-dale/CRCW060368K0FKEA/1174877), [CRCW0603510RFKEA](https://www.digikey.ie/en/products/detail/vishay-dale/CRCW0603510RFKEA/1174634), [CRCW060310K0FKEA](https://octopart.com/part/vishay/CRCW060310K0FKEA), [WSL0603R0150FEA18](https://www.digikey.com.mx/en/products/detail/vishay-dale/WSL0603R0150FEA18/1882595)
- OBC and bottom board parts: [CRCW040210K0FKED](https://www.digikey.nl/en/products/detail/vishay-dale/CRCW040210K0FKED/1183237), [CRCW0603205KFKEA](https://www.lcsc.com/product-detail/C4141412.html), [CRCW060330K1FKEA](https://www.digipart.com/part/CRCW060330K1FKEA)
- Crystal X1: [100 Ω](https://www.lcsc.com/product-detail/C6844022.html), [limit of the STM32](https://community.st.com/t5/stm32-mcus-products/to-wich-parameter-refers-hse-oscillator-characteristic-gm-in/m-p/370437)
- EPS protection diodes: [SMM4F datasheet](https://www.st.com/resource/en/datasheet/smm4f5.0a.pdf), [SMM4F5.0A obsolete](https://www.st.com/en/protections-and-emi-filters/smm4f5-0a.html), ST's boards [STEVAL-ISV006V2](https://dtsheet.com/doc/1816887/steval-isv006v2-bom) and [STEVAL-ISV012V1](https://www.st.com/resource/en/application_note/dm00048561-steval-isv012v1-lithium-ion-solar-battery-charger-stmicroelectronics.pdf), [PTVS5V0S1UR](https://www.nexperia.com/products/esd-protection-tvs-filtering-and-signal-conditioning/automotive-esd-protection-and-tvs/automotive-transient-voltage-suppressors-tvs/PTVS5V0S1UR.html), [its availability](https://www.futureelectronics.com/p/electromechanical--circuit-protection--tvs-diodes/ptvs5v0s1ur-115-nexperia-3933256), [SMF5V0A](https://www.vishay.com/docs/85881/smf5v0atosmf58a.pdf)
- Voltage of the solar cell S3040, 2.74 V: [NanoSat Lab wiki](https://wiki.nanosatlab.space/books/cat-structure-subsystems-dmc/page/hardware-design-hEI)
- End of production of part of the Murata GRM series: <https://www.tti.com/content/dam/ttiinc/products/PCN/Murata/MURATA-OBSL-D10149-A-A3560.pdf>
- Omron D2F: <https://components.omron.com/eu-en/products/switches/D2F>
- Ohmite WH: <https://www.farnell.com/datasheets/3693950.pdf>, <https://octopart.com/part/ohmite/WHA5R0FET>
- Keystone 5015: <https://www.digikey.com/en/products/detail/keystone-electronics/5015/278886>
- Pomona 73099: <https://www.digikey.ca/en/products/detail/pomona-electronics/73099-2/10483465>
- Thickness of a typical solar cell assembly: <https://satnow.com/products/solar-cells/cavu-aerospace-uk/104-1643-sc-3g-3>
- KiCad 10: [release notes](https://www.kicad.org/blog/2026/03/Version-10.0.0-Released/),
  [3D library](https://gitlab.com/kicad/libraries/kicad-packages3D),
  [how it finds 3D files](https://gitlab.com/kicad/code/kicad/-/raw/10.0/3d-viewer/3d_cache/3d_cache.cpp)
