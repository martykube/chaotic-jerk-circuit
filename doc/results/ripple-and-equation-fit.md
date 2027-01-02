# The ripple hunt, and the jerk equation fitted from the board data

How the jerk boards were checked against their design equation, what looked wrong at first (a 2.9 kHz ripple at the
bottom of X, and a smaller attractor), and how it turned out to be the bench location, not the circuit. Moved here
from stability-from-data `data/HARDWARE.md` on 2027-01-01; that page keeps the conclusion and the answer-key rules.
Scripts: `bench/fit_eq.py` (`offsets`, `fit`, `key`); diagnostics on beelink in
`/data/marty/bench-diagnostics/2026-12-29-ripple/`; details in each board's `LOG.md`.

## Where it stands (clean session, 2026-12-30)

The answer key (`bench/fit_eq.py key`) at setting 0, the fixed point at x* = -1, eigenvalues in units of the fitted
time constant:

| | Fast decay | Growth rate | Rotation |
|---|---|---|---|
| Design (`notebooks/MATH.md`) | -0.837 | 0.116 | 1.086 |
| Parts as rated, 95 % range | -0.843 to -0.831 | 0.113 to 0.119 | 1.079 to 1.094 |
| Board 0006 | -0.840 | 0.116 | 1.085 |
| Board 0004 | -0.832 | 0.111 | 1.085 |

Board 0006 matches the design within about 1 % at every setting. Board 0004's growth rate runs 3-4 % low at every
setting (0.118 against 0.123 at setting 2, 0.108 against 0.112 at setting 6), outside the parts band, though on the
2026-12-28 session at the old location it was on the design (0.116). Not yet explained. `notebooks/MATH.md` section 4
still shows the 2026-12-28 values.

**What the jerk claim is (2026-12-30).** On a clean rig the jerk boards follow their design equation over the whole swing, not only near the fixed point (below; to be confirmed by `fit_eq.py fit` on a session from the floor location). The X-bottom ripple and the smaller attractor in the 2026-12-27/30 records were a rig artifact of the old location (below, "Update 2026-12-30"), not the circuit; paper 1 says so in one line and gives the ripple check as part of the method. Any disturbance found later is reported the same way (stability-from-data `data/HARDWARE.md` rule 2).

## The equation fitted from the board data (2026-12-28, old location)

From the recordings themselves: smooth X, Y (= −YM), Z with a Savitzky-Golay filter, take dz/dt, and fit by least squares dz/dt = a·z + b·y + c·max(x − d, 0) + e·min(x − d, 0) + f, using samples with X above −2.1 V (the cut used for this table, 2026-12-28; since 2026-12-30 the key is fitted to the whole swing, `fit_eq.py`'s default, see the confirmation at the end of this section). In design units the ideal is a/b = A, c/b = 1, e/b = −1, f/b = −V0, d = 0. The two halves of |x| get separate coefficients so a bend in the wrong place would show.

| | Design | Jerk 0006 (sel 0, 1, 4, 5) | Jerk 0004 (sel 4) |
|---|---|---|---|
| Bend of \|x\| (d) | 0 | −0.050 V (= the ADC offset, stability-from-data `data/HARDWARE.md` rule 1) | −0.045 V |
| A | table value | +0.6 to +0.8 % | +0.6 % |
| \|x\|, positive half | 1 | 0.998 to 1.000 | 1.000 |
| \|x\|, negative half | 1 | 1.007 | 1.007 |
| V0 | 1.004 V | 1.022-1.023 V after the offset correction (1.005-1.009 V raw, where the Y and Z offsets leak into the constant) | 1.023 V corrected (1.009 raw) |
| 1/τ, each integrator (dx/dt vs y, dy/dt vs z, the b term) | equal | 211 /s each | 211-212 /s |
| Variance left unexplained | | 0.01 % | 0.04 % |

Repeat runs agree to ±0.001. With the bend fixed at 0 instead, the positive half came out 7-10 % strong; that was the offset, not the circuit. After subtracting the RST offsets (a check only; the key itself uses raw volts) the fitted bend is 0.000 to −0.005 V, as it should be. Script: chaotic-jerk-circuit `bench/fit_eq.py` (`offsets` and `fit`).

**V0 is 1.8 % high in ADC volts** (no longer affects scoring, since the key is in raw volts, stability-from-data `data/HARDWARE.md` rule 1; still worth one DMM reading to know whether it is the circuit or the ADC). Two explanations, not yet told apart: the circuit's V0 is high (but it is set by 0.1 % resistors and the 2.5 V reference, which read 2.50 V), or the ADC's scale is off by 1.8 % (the volts conversion assumes the ADC reference is exactly 3.3 V; on the Pico 2 it is the 3.3 V supply, typically within a few %). A uniform ADC scale error cancels in A, the |x| halves and the timing, so **the eigenvalues are unaffected**, but it scales the fixed point's position (x* = −V0). To settle it: measure the Pico's 3V3 pin (or ADC_VREF) with the DMM and scale the volts by 3.3 / reading.

**Not explained:** a simulation of the fitted equation swings 0.15-0.2 V wider than the boards at both ends (sel 4: fitted equation X −2.44 to +1.16 V; board, offset-corrected, about −2.27 to +0.96 V). Binned by X, every equation's residual is near zero except one: below X = −2.1 V the X integrator stops following dx/dt = y/τ (mean residual +0.09 to +0.15, against about 0.001 elsewhere). That is where the ripple starts. Ruled out: the −3.9 V rail (SPICE with the op-amps limited at −3.8 V: no change, no node goes below −2.5 V), ADC clipping (X stays well inside the range), and the RP2350 ADC-pin leakage erratum (the SDK's `adc_gpio_init` disables the pad's digital input). Next step: probe the X node and the ADC pin together with the DHO814 (ordered 2026-12-28). A cause found after the freeze is reported; it does not change the frozen rules.

Both jerk boards show the same thing (two-band attractor at sel 0-6, the ripple, the offset), so it belongs to the design, not to one assembly.

**Update 2026-12-30: the ripple was the location, not the design.** With the Rigol DHO804 on the beelink (2026-12-29), the X node (J1-1) and the ADC pin (Pico pin 31) were both smooth to the bottom of the swing, and a record on the beelink had 1.2 mV rms ripple. The same board on pi5 at the soldering bench had 74 mV at 2.9 kHz, through the hub or straight into pi5's USB3 port, with the attractor shrunk (X top +0.89 V against +1.16 V). With pi5 moved to the scope desk the ripple was gone on either USB-C supply (CanaKit or another), so it was neither pi5, its supply, the hub nor the firmware, but something at that spot (its outlet or strip, or nearby gear). At the floor location (stability-from-data `data/HARDWARE.md` section 5): jerk 0006 1.2 mV, jerk 0004 1.7 mV, X -2.54 to +1.15/+1.17 V raw, i.e. the full swing of the fitted equation above. Diagnostics: beelink `/data/marty/bench-diagnostics/2026-12-29-ripple/`; details in each board's `LOG.md`.

**Confirmed on the first clean session (jerk 0006, floor location, 2026-12-30 03:51 UTC, 50 records, 0 frames missing):** the X-integrator residual below X = -2.1 V is gone (-0.001 V in every X bin, against +0.07 to +0.14 V at the old location, same analysis, sel 4); X swings -2.48 to +1.18 V offset-corrected, matching the fitted equation's -2.44 to +1.16 V; `fit_eq.py fit` gives the same coefficients with or without the bottom of X (sel 4: A 0.628 vs 0.625 nominal, |x| halves 0.996 / 1.006, V0 1.023 V, 1/tau 211 /s, unexplained variance 8.4e-5 either way). So the "Not explained" swing deficit and residual above were the old location's disturbance. The two-band attractor at sel 0-6 is NOT settled: a first pass on the clean session finds a gap in the X maxima at sel 3 and 5 but mostly not at the others, and the old-location records are a poor comparison (ripple bumps at the bottom of X count as peaks). Needs a proper return-map check on clean data. The answer-key rules were rewritten for clean data (Marty, 2026-12-30: still before the freeze; boards usable with the disturbance or without). The bring-up records from the old location stay as they are.
