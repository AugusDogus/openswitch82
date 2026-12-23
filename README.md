# OpenSwitch 8:2

An open source automatic switch for component video, composite video and stereo audio: 8 inputs, 2 simultaneous outputs. It is an original design that matches the functions of the gcomp 8:2 switch. It is not affiliated with that product and does not use its board or firmware.

![Board](docs/board-iso.png)

**Status: rev A, not built yet.** The checks below are done on the design files only. Nothing has been measured on hardware.

## What it does

- 8 inputs and 2 outputs, each Y, Pb, Pr, composite, audio L and audio R on vertical RCA jacks (60 jacks).
- Follows the newest input that has sync on Y or composite. When it turns off, the switch goes back to the newest input still active.
- SELECT button: short press steps through the inputs (red MAN light), hold for automatic.
- One green light per input: bright for the selected input, dim for other live inputs.
- DC coupled video: 75 ohm terminated, buffered, with a separate 75 ohm driver resistor for each output.
- USB-C 5 V supply with a resettable fuse and a surge clamp. ESD protection on every jack.

## Video bandwidth

Calculated, not measured: about -0.6 dB at 30 MHz (720p, 1080i) and about -2 dB at 60 MHz (1080p60). C1, C8, C15 and C22 (10 pF, not fitted) are places for peaking capacitors if a measurement shows they help.

## Folders

| Path | Contents |
|---|---|
| `boards/openswitch82/` | KiCad 10 project, fab options, `export.sh` |
| `firmware/` | STM32F072 source and host tests |
| `mech/` | Case (`case.sc`, STEP, DXF per plate) and RCA jack model |
| `mfg/` | Gerbers, drill, BOM, placement, schematic PDF, firmware binary |

## Build

1. **Board.** Order `mfg/openswitch82/openswitch82-gerbers.zip` as 4 layers, 1.6 mm, ENIG. **Choose the 7628 stackup with 0.21 mm outer prepreg**: the 75 ohm tracks are sized for it. The stackup stored in the KiCad file is still KiCad's default, so do not order from that.
2. **Assembly.** Use `bom-assembly.csv` and `positions-assembly.csv`, all parts on the top side. Check part rotations in the fab's preview. The video multiplexers (DG4051E, 4 per board) had only about 110 in stock on 2026-12-23.
3. **By hand.** Solder the RCA jacks and the SELECT button (SW2). Per board: 10 RCJ-026 green (Y), 10 RCJ-025 blue (Pb), 20 RCJ-022 red (Pr, R), 10 RCJ-024 yellow (CV), 10 RCJ-023 white (L).
4. **Case.** Cut both DXF files from 2 mm clear acrylic. Add 8 M3x20 screws, 8 nuts, 8 spacers of 5 mm above the board and 8 of 6 mm below it. Spacers must be unthreaded and at most 6 mm in outer diameter.

## First power-up

Before connecting any video equipment, measure against the GND test point: +5VA about 5 V, -4VA about -4.15 V, +3V3 about 3.3 V.

Then load the firmware: hold SELECT (or BOOT on a blank chip) while plugging in USB, and run

    dfu-util -a 0 -s 0x08000000:leave -D mfg/firmware/openswitch82.bin

To build it yourself: `cd firmware && make deps && make`. `make test` runs the host tests.

## EXT header (J2)

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | GND | 2 | A0 |
| 3 | OVR | 4 | A1 |
| 5 | TX | 6 | A2 |
| 7 | +5V out | 8 | RX |

Signals are 3.3 V logic. With OVR open, A0 to A2 output the active input (0 to 7). Hold OVR low and they become inputs that choose it.

TX and RX are a serial port, 115200 8N1: `1` to `8` select an input, `A` returns to automatic, `?` prints the status, for example `IN3 AUTO ACTIVE=05` (ACTIVE is a hex bit mask of live inputs).

## Checks done

- ERC: 0 findings. DRC with the fab's limits: 0 errors, 0 unconnected, 0 schematic mismatches. The remaining warnings are silkscreen only (0.8 mm text, thin outlines, USB outline over the edge).
- Exported Gerbers compared with the schematic netlist: 0 shorts, 0 opens.
- Firmware logic: 7 host tests. Firmware pins compared with the schematic.
- Case: no interference with jacks, headers or button in the CAD model.

## Licence

CERN-OHL-P-2.0 (permissive), see `LICENSE`.
