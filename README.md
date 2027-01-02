# Chaotic Jerk Circuit

**Chaos from one equation, on a circuit board.** Jerk equations, x‴ = f(x″, x′, x), are the simplest autonomous flows that can be chaotic; this board solves one in real time with op-amps and a precision rectifier, and a Raspberry Pi Pico 2 records all three variables over USB. It is built for anyone who estimates fixed points and their stability from data: a real, noisy, physical system whose answer is known, so you can test a method against hardware instead of only against simulations. Here is the board:

<p align="center"><img src="circuit/render/jerk-angle.png" width="54%" alt="3D render of the assembled board"> <img src="circuit/render/jerk-top.png" width="40%" alt="3D render, top view"></p>
<p align="center"><sub>KiCad 3D renders of board v1.1.</sub></p>

An open-hardware analog jerk system with a **known answer**: the board's unstable fixed point and eigenvalues follow from the component values, with a stated uncertainty, and eight software-selected settings change the dynamics.

Companion to the [Chaotic Lorenz Circuit](https://github.com/martykube/chaotic-lorenz-circuit), which uses nonlinear analog multipliers and calibrates its own equations.

We know the answer because the equation is built in. Each op-amp integrator turns currents through precision resistors into a capacitor voltage (i = C dv/dt), and the precision rectifier computes |x|, so the jerk equation, with A set by resistor ratios, follows from the parts by first principles; fitting the same equation to the board's own recordings matches the design's eigenvalues to within 0.5 % on every setting.

**Two known answers from one board**, which make it a bridge between simulations, where the answer is exact, and real-world data, where nobody knows it:
1. **The circuit equation**, from the schematic ([MATH.md §1–3](notebooks/MATH.md#1-the-circuit)).
2. **The same equation fitted to this board**, in the volts it records ([MATH.md §4](notebooks/MATH.md#three-levels-for-one-board)).

Then record a time series and see how close your method gets.

The board is an analog simulation: three op-amp integrators in a chain and a precision rectifier obey the jerk equation in real time:

<p align="center"><img src="circuit/doc/math/jerk-circuit.svg" width="90%" alt="Simplified schematic: three op-amp integrators in a chain, an inverter and a precision rectifier"></p>
<p align="center"><sub>The circuit, simplified: each integrator is one differential equation (details in <a href="notebooks/MATH.md">MATH.md</a>).</sub></p>

    x''' = -A x'' - x' + |x| - 1        (A = 0.571 to 0.833, 8 settings; one time unit = RC = 4.7 ms)

The circuit, the fixed point and eigenvalues, and how sure we are, step by step: [MATH.md](notebooks/MATH.md).

## Example data

<p align="center"><img src="doc/results/example-board0006.png" width="100%" alt="Board 0006 at A = 0.605: the attractor in X vs Z, and half a second of X, YM and Z"></p>
<p align="center"><sub>An example of the data you can collect: board 0006's attractor (X vs Z) and half a second of the three recorded signals, 5 kS/s.</sub></p>

## Build one

1. **Order:** upload the three files in `circuit/kicad/jlcpcb/` (Gerbers, BOM, placement) to a board fab with assembly. For v1.1 we used JLCPCB.
2. **Solder:** the Pico 2 socket strips.
3. **Flash:** a Pico 2 with headers, from `firmware/` (`firmware/README.md`).
4. **Run:** calibrate and record ([`bench/README.md`](bench/README.md)).

## What is in this repository

| Folder | What |
|---|---|
| [`circuit/`](circuit/README.md) | The design: component values, KiCad project, fab files, SPICE and uncertainty checks |
| [`firmware/`](firmware/README.md) | Pico 2 firmware: streams X, YM and Z over USB and drives the setting, calibration and reset switches |
| [`bench/`](bench/README.md) | Host software: recording and the equation fit |
| [`notebooks/`](notebooks/) | The answer key explained: [`MATH.md`](notebooks/MATH.md), the derivation from the schematic; `math.ipynb`, the same steps in code, checked against every number `MATH.md` prints; `jerk_ode_fit.ipynb`, the equations fitted from the board's own chaotic recordings, cross-checked against `bench/fit_eq.py` (runs on simulated data without the recordings) |
| [`doc/`](doc/README.md) | Pictures of real data |

Each folder's README says why it is there, what is in it, and how to use it. The math is in [MATH.md](notebooks/MATH.md).

## Licences
- Hardware (everything under `circuit/`): **CERN-OHL-S-2.0**
- Firmware and software (`firmware/`, `bench/`, scripts): **MIT**

See `LICENSE.md`.

---

<p align="center"><sub><i>No nonlinear dynamicists were harmed in the making of this board. Several were mildly destabilised, but returned to their attractors.</i></sub></p>
