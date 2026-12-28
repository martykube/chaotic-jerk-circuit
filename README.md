# Chaotic Jerk Circuit

**A circuit board that does chaos with a known answer.** Op-amps solve a chaotic equation in real time, a Raspberry Pi Pico 2 records the result over USB, and the math on this page says exactly what a good analysis of that recording should find. Here is the board:

<p align="center"><img src="circuit/render/jerk-angle.png" width="54%" alt="3D render of the assembled board"> <img src="circuit/render/jerk-top.png" width="40%" alt="3D render, top view"></p>
<p align="center"><sub>KiCad 3D renders of board v1.1.</sub></p>

An open-hardware chaotic circuit with a **known answer**: the board's unstable fixed point and eigenvalues follow from the component values, with a stated uncertainty. The board is a physical ground truth for testing methods that estimate stability from data.

We know the answer because we know the equations. Every part on the board obeys a known constitutive law: Ohm's law for the resistors, i = C dv/dt for the capacitors, the op-amp integrators and the diode's absolute-value stage. Together they give the circuit's ODEs, with coefficients known to within the component tolerances (and narrowed further by the board's calibration), and those ODEs can be written down and solved for the fixed point and its eigenvalues. Few experimental chaotic systems offer that: a real, noisy, physical system whose governing equations come from first principles, not from fitting the data.

The board implements the piecewise-linear jerk system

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

Status: board v1.1, fabricated and assembled by JLCPCB.

## Build one

Everything needed to have this board made, and to run it, is in this repository.

1. **Order:** upload `circuit/kicad/jlcpcb/jerk-gerbers-JLCPCB.zip` to JLCPCB, choose SMT assembly, and add `jerk-BOM-JLCPCB.csv` and `jerk-CPL-JLCPCB.csv` from the same folder. Check part orientation in JLC's preview.

   **Why JLCPCB:** it is the easy choice because of parts. It builds the board and assembles it from its own LCSC parts stock in one order, and the BOM here already lists LCSC part numbers, so nothing has to be sourced separately. Any PCB fab can make the bare board from the Gerbers, though (4 layers). US shops include [OSH Park](https://oshpark.com) (Oregon, bare boards), [Advanced Circuits](https://www.4pcb.com) (Colorado, fabrication and assembly), [Sierra Circuits](https://www.protoexpress.com) (California, fabrication and assembly) and [MacroFab](https://www.macrofab.com) (Texas, assembly). For assembly elsewhere you need manufacturer part numbers rather than LCSC numbers. Each LCSC number's page on lcsc.com gives the manufacturer part; a cross-referenced BOM is on the to-do list.
2. **Solder:** JLC places the surface-mount parts only. Hand-solder the Pico 2 socket strips (parts list in `circuit/DESIGN.md`). That is the only hand work. Goal for the next revision: none, with JLC through-hole assembly for the sockets or a Pico mounted by its castellated edge as an SMT part.
3. **Flash:** plug in a Raspberry Pi Pico 2 with headers; build and flash `firmware/` (`firmware/README.md`).
4. **Run:** `python3 bench/live.py` to watch the attractor; `python3 bench/capture.py` to record. The bench guide in `circuit/doc/bench/` covers bring-up and calibration.
5. **The answer:** [MATH.md](MATH.md) derives the fixed point and eigenvalues; `circuit/spice/mc.py` and `circuit/doc/` give their uncertainty from component tolerances.

## Part of a larger project

These repositories are parts of one larger project: testing how well the stability of a system can be estimated from its data. Each is useful on its own.

**Who might want this:**
- **Researchers** working on data-driven dynamics (system identification, fixed-point and eigenvalue estimation, pretrained dynamics models) who want real, noisy data with a known answer.
- **Teachers** of nonlinear dynamics, control or circuits who want a bench demo of chaos where every equation follows from the parts.
- **Students and hobbyists** who want to build a chaotic circuit and follow it from schematic to eigenvalues.

| Repository | What it gives you |
|---|---|
| [stability-from-data](https://github.com/martykube/stability-from-data) | The benchmark: test systems with exact answers, estimators (classical, fitted-modern, pretrained zero-shot), scoring and calibration checks, and the paper draft |
| [chaotic-jerk-circuit](https://github.com/martykube/chaotic-jerk-circuit) | A chaotic circuit whose saddle focus and eigenvalues follow from its component values |
| [chaotic-lorenz-circuit](https://github.com/martykube/chaotic-lorenz-circuit) | An analog Lorenz system that measures its own equations |
| [backprop-1993](https://github.com/martykube/backprop-1993) | The 1993 neural-network modelling of copper electrodissolution, rebuilt with today's tools |

The circuit repositories make a board, record the board, and give the board's true answer with an uncertainty. The estimators that try to recover that answer from the recording, and the scoring, live in stability-from-data.

**Three answers for one board.** Each board's stability is worked out three ways, from most to least knowledge:

1. **The circuit equations:** derived from the schematic and the parts' laws, with nominal component values ([MATH.md](MATH.md) sections 1-3). This is the design.
2. **The circuit equations fitted to the board:** the same equations, with their coefficients measured on each physical board from its three recorded state variables ([MATH.md](MATH.md) section 4). This is the answer key the benchmark scores against. It is computed in the raw ADC volts the recording uses, so channel offsets and the ADC's scale drop out of the comparison.
3. **An estimate from the recording alone:** a method that does not know the equations recovers the fixed points and eigenvalues from the time series: from the full state, or from a single signal by delay embedding. This is what [stability-from-data](https://github.com/martykube/stability-from-data) tests: how close level 3 gets to level 2.

Level 1 vs level 2 shows how well the board matches its design; level 2 vs level 3 is the benchmark.

## The artwork

<p align="center">
  <img src="circuit/art/badge.png" width="180" alt="The Chaotic Jerk badge">
  <img src="circuit/render/jerk-bottom.png" width="45%" alt="3D render of the back of the board">
</p>

The back of the board carries the house badge: the designer's headshot with a halo, ringed by the jerk equation. It's printed under a firm warning: NOT TO BE USED FOR NAVIGATION (or weather forecasting). There is also an easter egg under the Pico. Art sources and generator: `circuit/art/`.

## Licences
- Hardware (everything under `circuit/`): **CERN-OHL-S-2.0**
- Firmware and software (`firmware/`, `bench/`, scripts): **MIT**

See `LICENSE.md`.

## Live view

No oscilloscope needed: `python3 bench/live.py`, then open http://localhost:8765. It shows the attractor as it is drawn, can replay the last two seconds 10 or 50 times slower, and has a full-screen view for filming. Add `--fake` to try it without a board. Needs numpy and pyserial. The S0 to S7 buttons change the circuit's setting. It saves nothing, and only one program can use the board at a time, so stop it before running `capture.py`.

---

<p align="center"><sub><i>No nonlinear dynamicists were harmed in the making of this board. Several were mildly destabilised, but returned to their attractors.</i></sub></p>
