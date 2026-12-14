# Open chaotic-circuit board: design v0 (2026-12-14)

Goal: an experimental system with a **known model** and a **saddle-focus fixed point**, whose parameters are set by precision components, so fixed-point estimates from its measured data can be scored against an analytic answer. Open hardware; 2-layer PCB, assembled by JLCPCB; data streamed to a laptop over USB.

## 1. Model

Piecewise-linear jerk system (Linz & Sprott 1999, "elementary chaotic flow"; check the citation before using it):

    x''' = -A x'' - x' + |x| - 1        (time in units of RC)

- Equilibria at x* = ±1, y* = z* = 0. Characteristic polynomial: s³ + A s² + s − sgn(x*) = 0, so the eigenvalues are exact functions of A.
- **x* = −1 is a saddle focus**: one stable real eigenvalue and an unstable complex pair (2-D unstable manifold).
- **x* = +1 is the opposite type**: one unstable real eigenvalue and a stable complex pair.
- So one board gives two different saddle foci.

Simulated (`jerk_design.py`, `scan.py`):

| A | λ_r (x*=−1) | λ_c (x*=−1) | ν = Re/|λ_r| | max Lyapunov exp. | x range |
|---|---|---|---|---|---|
| 0.55 | −0.819 | 0.135 ± 1.097i | 0.16 | 0.12 | [−2.55, 1.58] |
| 0.60 | −0.836 | 0.118 ± 1.088i | 0.14 | 0.07 | [−2.47, 1.28] |
| 0.65 | −0.853 | 0.101 ± 1.078i | 0.12 | 0.02 | [−2.40, 1.03] |
| 0.70–1.0 | | | | ≈ 0 (periodic) | |
| < 0.55 | | | | diverges | |

- Chaos for A ≈ 0.56–0.64. Periodic orbits for larger A; the trajectory still passes near both equilibria, which also makes useful data.
- **ν stays ≈ 0.1–0.2.** This family can't move ν across 1. Generalizing to B|x| (scan over B) didn't help either. If crossing ν = 1 matters later, that needs a different circuit family (v2). Not needed for the core benchmark.
- With R = 100 kΩ and C = 10 nF, RC = 1 ms and the rotation near x* is ≈ 1.09/(2π·1 ms) ≈ **173 Hz**.

## 2. Circuit (one signal path)

Voltage unit V0 = 1.0 V, so the signals stay within about ±2.6 V.

| Block | Function |
|---|---|
| U1a | Inverting integrator → node Z = z. Inputs: Z via R/A (selectable), +Y via R, X via R, HW via R/2, VREF via R·Vref/V0 |
| U1b | Inverting integrator of Z → node YM = −y |
| U1c | Inverting integrator of YM → node X = x |
| U1d | Unity inverter YM → +Y |
| U2a | Inverting precision half-wave rectifier (2× 1N4148W): HW = −max(X, 0) |
| U2b–d | Three level shifters for the ADC: out = 1.65 V − 0.5·in (±2.6 V → 0.35–2.95 V), with 1 kΩ + BAT54S clamps to 0 / 3.3 V |
| A select | CD4051-type 8:1 analog mux picks one of 8 precision resistors for R/A. A ∈ {0.55, 0.57, 0.59, 0.60, 0.61, 0.63, 0.70, 0.90}: chaos, the edge of chaos, and periodic. Selected by 3 Pico GPIOs, so parameter sweeps run unattended. |
| Reference | 2.5 V shunt reference (LM4040-2.5 class) → divider/buffer for V0 and the 1.65 V ADC midpoint |
| Power | USB 5 V from the Pico → charge-pump inverter (LM2663/LM27761 class) → −5 V; op-amps on ±5 V; ferrites + LC filtering |
| ADC | **Raspberry Pi Pico 2** (RP2350) on headers: 3 ADC channels (X, YM, Z), round-robin via DMA at about 50–100 kS/s per channel, streamed over USB. Firmware to write. |

Why |x| = 2·max(x, 0) − x: a single-op-amp precision half-wave rectifier, with no diode-drop error, keeps the circuit exactly piecewise-linear, so the model stays analytic.

Op-amps: a quad that runs on ±5 V with an input range including the negative rail. Pick from the JLC parts library when laying out (prefer a JLC "basic" part for cost; LM324 is basic but has crossover distortion; a JFET/CMOS quad is better). Offsets of a few mV shift x* by under 1 %, and that can be measured from the data.

## 3. Ground truth and its uncertainty

- **Resistors:** 0.1 % thin film in the dynamics path (R, R/A set, R/2, reference). The mux on-resistance (~100 Ω) adds to R/A; its tolerance enters as a small, stated uncertainty (<0.5 % with 100 kΩ-class R).
- **Capacitors:** 1 % C0G/NP0 10 nF ×3. C0G holds its value over voltage and temperature.
- **Truth model** uses the per-integrator time constants RᵢCᵢ, not one RC, so the eigenvalues come from the 3×3 Jacobian with the real values. Propagate the tolerances by Monte Carlo to get a **truth interval**: estimates are scored against an interval, not a point.
- **Calibration hooks:** test pads on every integrator node; an optional jumper to break the loop and step-test each integrator's RC from the Pico (inject a known DC level and measure the ramp slope). That gives each integrator's time constant independently of the chaotic data.

## 4. Board

- 2-layer, about 70 × 90 mm. Analog ground plane, star point at the reference. Pico 2 on 2× 20-pin sockets, or castellated mounting.
- JLC assembly of all SMD parts; we hand-solder the Pico headers.
- Test points: X, YM, Z, +Y, HW, VREF, ±5 V. A 4-pin header for an external scope.
- License: CERN-OHL-S (hardware), MIT (firmware and analysis). Publish when the paper goes out.

## 5. Open questions for Marty

1. A Pico 2 on the board (one USB cable, automated sweeps) or a bare analog board plus an external scope/ADC? **Recommendation: the Pico 2.**
2. Is the mux A-sweep worth the extra parts and uncertainty, versus fixed A plus a jumper-selected few? **Recommendation: the mux.** Unattended sweeps across the chaos window are a strong dataset.
3. Two boards (assemble 2 of the 5 JLC makes): a second unit gives a board-to-board reproducibility check.
4. KiCad version on beelink? (Next step: schematic + ngspice simulation of the actual netlist, then layout, BOM/CPL for JLC.)

## 6. Next steps

1. KiCad schematic; ngspice transient on the real netlist (behavioral op-amps, real diodes) to confirm the chaos window and amplitudes with component tolerances.
2. Choose JLC parts (basic vs extended), check stock, finalize the BOM.
3. Layout, DRC, Gerbers, BOM/CPL (mind JLC CPL rotation, as on Maiana).
4. Pico 2 firmware: DMA ADC streaming, mux control, timestamped binary output.
5. Order.
