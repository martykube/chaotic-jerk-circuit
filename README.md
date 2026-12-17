# Chaotic Jerk Circuit

<img src="circuit/art/badge.png" align="right" width="150" alt="The Chaotic Jerk badge from the back of the board">

An open-hardware chaotic circuit with a **known answer**: its unstable fixed point and eigenvalues follow from its component values, with a stated uncertainty. It's a physical ground truth for testing methods that estimate stability from data.

It implements the piecewise-linear jerk system

    x''' = -A x'' - x' + |x| - 1        (time in units of RC = 100 kΩ × 47 nF = 4.7 ms)

and the attractor winds around the saddle focus at x* = −1. How the fixed points and eigenvalues follow from the equation, step by step: [MATH.md](MATH.md). A Raspberry Pi Pico 2 streams X, YM and Z over USB. Software switches select A (8 values, 0.571–0.833), calibrate the integrator time constants against a 2.5 V reference, and reset the integrators for repeatable starts.

| Path | What |
|---|---|
| `circuit/DESIGN.md` | Design notes and decisions |
| `circuit/kicad/` | KiCad 9 project, generated from `gen_sch.py` / `gen_pcb.py`; JLCPCB fabrication + assembly files in `jlcpcb/` |
| `circuit/spice/`, `circuit/doc/` | ngspice checks, sensitivity and Monte Carlo truth analysis, design-review site |
| `circuit/doc/bench/` | Bench guide: bring-up, calibration and capture sequence |
| `circuit/art/` | Board artwork |
| `firmware/` | Pico 2 firmware (C, Pico SDK 2.2): `PROTOCOL.md`, `README.md` |
| `bench/capture.py` | Laptop capture script (`--fake` simulates a board) |

Status: board v1.1, 5 assembled boards ordered 2026-12-14; firmware written but not yet run on hardware.

Used by the stability-from-data benchmark (a paper in preparation).

## Licences
- Hardware (everything under `circuit/`): **CERN-OHL-S-2.0**
- Firmware and software (`firmware/`, `bench/`, scripts): **MIT**

See `LICENSE.md`.

## Live view

No oscilloscope needed: `python3 bench/live.py`, then open http://localhost:8765. It shows the attractor as it is drawn, can replay the last two seconds 10 or 50 times slower, and has a full-screen view for filming. Add `--fake` to try it without a board. Needs numpy and pyserial. The S0 to S7 buttons change the circuit's setting. It saves nothing, and only one program can use the board at a time, so stop it before running `capture.py`.
