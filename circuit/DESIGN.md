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

---

## 7. Decisions (Marty, 2026-12-14)

Yes to all three: Pico 2 on the board, mux A-sweep, and assemble 2 boards.

## 8. SPICE check of the real netlist (`spice/`, ngspice via ctypes on KiCad's libngspice)

Behavioral op-amps (gain 1e5, GBW 3 MHz, output clamp ±4.6 V), 1N4148 model, the precision half-wave rectifier as drawn, R = 100 k, C = 10 n.
- Signal ranges match the ideal ODE to 0.01 V at A = 0.55, 0.60, 0.65 and 0.80. The rectifier and op-amp non-idealities don't matter at this frequency.
- Peak spacing ≈ 6.3 ms (about 158 Hz).
- **The chaotic window has periodic windows inside it:** A = 0.55 (period 3) and 0.59 are periodic, while 0.57, 0.60, 0.61 and 0.63 are chaotic.
- Tolerance Monte Carlo at A = 0.60 (0.1 % R, 1 % C): 4 of 6 boards chaotic, 2 of 6 periodic. **So any one mux setting may land chaotic or periodic on a given board.** That's fine: truth comes from the measured components either way, and the 8 settings span the window. Proposed set: A = 0.56, 0.57, 0.58, 0.60, 0.61, 0.62, 0.63, 0.80, using the nearest 0.1 % values, with A computed from the actual R/A + mux R_on.

## 9. JLC parts shortlist (jlcsearch, 2026-12-14; all "extended" unless noted)

| Function | Part | LCSC | Price | Note |
|---|---|---|---|---|
| Quad op-amp ×2 | OPA4171AIDR (SOIC-14) | C46269 | $1.47 | 36 V, rail-to-rail output, input includes V−. Good on ±5 V. TL074CDR (C12594, $0.28) is a cheaper fallback but has poor swing on ±5 V. |
| 8:1 mux | 74HC4051 (SOP-16) | C507180 | $0.13 | VCC +5 / VEE −5 (≤10 V total), R_on ≈ 70 Ω; logic from Pico 3.3 V (check VIH). CD4051B (C21379) needs a level shift. |
| −5 V rail | LM27761DSGR (charge pump + LDO, −5 V reg.) | C129351 | $1.32 | 250 mA, from USB 5 V |
| Reference | LM4040AIM3-2.5 (SOT-23) | C111866 | $0.89 | 0.1 % initial |
| Rectifier diodes | 1N4148W (SOD-123) | C81598 | $0.01 | **basic** |
| ADC clamps | BAT54S (SOT-23) | C408389 | $0.02 | |
| Integrator caps ×3 | 47 nF C0G ±1 % 1206 | C1864482 | $0.50 | Only 1 % C0G found near 10 nF; so R = 20 k → RC ≈ 0.94 ms |
| Precision R | RT0603BRD07 series, 0.1 % thin film | e.g. C95204 (10 k), C326733 (15 k) | ~$0.03 | Pick exact values from stock |
| MCU/ADC | Raspberry Pi Pico 2 module on headers | (hand-solder) | ~$5 | |

Total parts per board are roughly $10–15 plus the Pico. Five PCBs + 2 assembled: expect about $40–70 plus shipping.

## 10. Decisions and findings (2026-12-14, design-doc pass)

- **Order 5 boards, all 5 JLC-assembled** (was 2 of 5).
- **Pico 2 on socket strips, hand-soldered by Marty** (not JLC THT assembly). JLC assembles SMT only.
- Design doc for outside readers: `doc/site/` (published as a private claude.ai artifact). Scripts: `doc/analysis.py` (sensitivity, truth MC, chaos MC, bifurcation), `doc/spice_v1.py` (ngspice at v1 values), `doc/pcb_metrics.py`, `doc/prep_site.py`.
- Findings: Re λc has ~2 %/% sensitivity to C3, R6, R2 (others ≤ 0.6 %/%); with 1 % caps the 95 % truth band on Re λc is ±2.3–3.4 %, about ±0.7 % if CAL pins RC to 0.2 %. Chaos MC (150 boards): ch4 95 % chaotic, ch1/ch2 ~70–77 %, ch0 2 % escape, ch6/ch7 never chaotic, so consider moving ch0 and ch6 into 0.60–0.64. N1 autorouted 106 mm / 7 vias, so hand-route N1–N3 before ordering. Sheet note for V0 is stale (it is 2.5 V × 100k/249k = 1.004 V); "−5V" net is −3.9 V.

## 11. v1.1 for ordering (2026-12-14)

- Mux channels 0 and 6 retuned into the robust chaotic band: ch0 = 160k + 5.1k (A = 0.605), ch6 = 160k + 2k (A = 0.617). Monte Carlo (150 boards): ch0 97 %, ch4 95 %, ch6 97 % chaotic; no channel escapes.
- U6 (CAL) moved next to R1-R3, U7 (RST) under C1-C3, U3 (mux) 9 mm closer to U1. N1 + CAL legs: 228 mm -> 116 mm of copper.
- 1 mm track/via keep-out along all board edges (the router had hugged the top edge).
- DRC: 0 errors, 0 unconnected (15 silkscreen warnings). ERC: 0 errors. Sheet notes fixed (V0 = 1.004 V; -5V net is -3.9 V). Rev v1.1.
- Order: 5 boards, all 5 assembled.
