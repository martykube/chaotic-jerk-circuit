# The answer key: fixed points and eigenvalues from the circuit equations

**Why.** Many methods claim to recover the stability of a system's fixed points from a time series: where the equilibria are, and whether small disturbances grow or die away (the eigenvalues). Testing them needs real, noisy data from a system whose answer is known exactly. Simulations have a known answer but no real noise; lab experiments have real noise but no exact answer.

**What.** This board gives both. The board is an analog computer: three op-amp integrators wired to solve a chaotic *jerk equation* in real time, the elementary piecewise-linear flow found by Linz and Sprott in a search for the simplest chaotic flows [8]. The board's signal circles an unstable fixed point, a saddle focus, without ever settling there. Because every part obeys a known law, the equation and therefore the answer can be written down, and the board's own calibration pins it to each physical copy. This page is the answer key.

**How.** The same steps run in code, with every number on this page checked, in [`math.ipynb`](math.ipynb). The page goes **circuit → ODEs → prediction → experiment**: the parts' laws give the ODEs, the ODEs give the fixed points and eigenvalues, tolerances and calibration say how sure that prediction is, and the recorded data test it.

## 1. The circuit

<p align="center"><img src="../circuit/doc/math/jerk-circuit.svg" width="100%" alt="Simplified schematic of the jerk board: three inverting integrators U1A, U1B, U1C in a chain, an inverter U1D and a precision rectifier U2A, with labelled nets feeding back into U1A"></p>

*Simplified, checked against the KiCad netlist; switches, multiplexer, ADC buffers and power left out. The exact circuit is the full schematic ([PDF](../circuit/kicad/jerk-schematic.pdf), source [`circuit/kicad/jerk.kicad_sch`](../circuit/kicad/jerk.kicad_sch)).*

The method is the textbook one [7]: element laws, then Kirchhoff's current law (KCL) at each node. The laws: $`v = iR`$, $`i = C\,dv/dt`$, and an ideal op-amp holds its − input at the + input's voltage (here 0 V, a *virtual ground*) while drawing no current.

**Integrator.** The input currents $`V_i/R_i`$ can only flow into the capacitor:

<p align="center"><img src="../circuit/doc/math/integrator.svg" width="480" alt="Inverting summing integrator: inputs v1 to vn through R1 to Rn into the minus input of the op-amp, capacitor C from the output back to that input, plus input grounded"></p>

```math
C\,\frac{dV_{\text{out}}}{dt} = -\sum_i \frac{V_i}{R_i} . \qquad\qquad (1)
```
Each output is a state variable; choosing the resistors chooses the equation.

**Inverter** (U1D). KCL gives $`Y = -(R_8/R_7)\,YM = -YM`$.

<p align="center"><img src="../circuit/doc/math/inverter.svg" width="380" alt="Inverting amplifier U1D: YM through R7 into the minus input, R8 feedback, output Y"></p>

**Precision rectifier** (U2A). For $`X > 0`$, D2 conducts and $`HW = -X`$; for $`X < 0`$, D1 conducts instead and $`HW = 0`$. So $`HW = -\max(X, 0)`$.

<p align="center"><img src="../circuit/doc/math/rectifier.svg" width="460" alt="Precision half-wave rectifier U2A: X through R9 into the minus input, D1 from the output back to that input, D2 from the output to HW, R10 from HW back to the minus input"></p>

**KCL at the three integrators**, with $`R = 100\ \text{k}\Omega`$ and $`C = 47`$ nF:

```math
\begin{aligned}
C\,\dot Z &= -\left( \frac{Y}{R_1} + \frac{X}{R_2} + \frac{HW}{R_3} + \frac{V_\text{REF}}{R_4} + \frac{Z}{R_A} \right) && \text{(U1A)} \\
C\,\dot{YM} &= -Z/R_5 && \text{(U1B)} \\
C\,\dot X &= -YM/R_6 && \text{(U1C)}
\end{aligned} \qquad\qquad (2)
```
**Rescaling to the jerk equation.** Multiply each line of (2) by $`R`$ and divide by $`C`$. With $`\tau = RC = 4.7`$ ms, every term becomes a resistor ratio times a voltage:

```math
\begin{aligned}
\tau\,\dot Z &= -\left( \tfrac{R}{R_1} Y + \tfrac{R}{R_2} X + \tfrac{R}{R_3} HW + \tfrac{R}{R_4} V_\text{REF} + \tfrac{R}{R_A} Z \right) = -\left( Y + X + 2\,HW + 1 + A Z \right) \\
\tau\,\dot{YM} &= -Z \\
\tau\,\dot X &= -YM
\end{aligned} \qquad\qquad (3)
```
The ratios are the coefficients. R1, R2, R5 and R6 equal $`R`$, giving 1. R3 = 49.9k ≈ $`R/2`$ gives 2. R4 = 249k turns the 2.5 V reference into $`2.5 \times 100/249 = 1.004`$ V, the "1". $`R_A = R/A`$, one of eight picked by the multiplexer, gives $`A`$.

Three renamings turn (3) into textbook form:
- **Signals:** $`x = X`$, $`y = -YM`$, $`z = Z`$, in volts. U1B's output is $`-y`$ because every integrator inverts; the inverter U1D supplies $`+y`$ where it is needed, as $`Y`$.
- **Time:** count it in units of $`\tau`$, so $`\tau\,d/dt`$ is just $`d/dt`$. One time unit on the board is 4.7 ms.
- **The absolute value:** the rectifier and the plain $`X`$ input combine, since $`-x - 2\,HW = -x + 2\max(x, 0) = |x|`$.

So the board computes

```math
\dot x = y, \qquad \dot y = z, \qquad \dot z = -A z - y + |x| - 1 \qquad\qquad (4)
```
Read line by line, this is the circuit:
- $`\dot x = y`$: U1C integrates $`y`$ to make $`x`$.
- $`\dot y = z`$: U1B integrates $`z`$ to make $`y`$ (inverted, as $`YM`$).
- $`\dot z = -Az - y + |x| - 1`$: U1A sums four currents. $`-Az`$ is the damping through $`R_A`$, $`-y`$ comes back through R1, $`|x|`$ is the rectifier plus R2, and $`-1`$ is the reference through R4.

Since $`y = \dot x`$ and $`z = \ddot x`$, the three equations condense to one, the **jerk equation**:

```math
\dddot x = -A\,\ddot x - \dot x + |x| - 1
```
Here $`x`$ is the position, $`y`$ the velocity, $`z`$ the acceleration, and $`\dot z`$ the jerk. The real board differs only by small part errors (the 1.004 V, the 49.9k), which the analysis carries along; that is why the board's nominal fixed point is at −1.005 V instead of −1.

## 2. Solving the ODEs

The circuit has done its job. Everything from here works on the jerk equation

```math
\dddot x = -A\,\ddot x - \dot x + |x| - 1 ,
```
in its first-order form (4): $`\dot x = y`$, $`\dot y = z`$, $`\dot z = -Az - y + |x| - 1`$.

**Fixed points.** All rates zero: $`y = z = 0`$ and $`|x| = 1`$, so $`(\mp 1, 0, 0)`$. The attractor winds around $`x^* = -1`$.

**Linearised.** Near a fixed point, small offsets obey $`\dot{\boldsymbol\delta} = J\boldsymbol\delta`$ with

```math
J = \begin{pmatrix} 0 & 1 & 0 \\ 0 & 0 & 1 \\ s & -1 & -A \end{pmatrix}, \qquad s = \mathrm{sign}(x^*) . \qquad\qquad (5)
```
Away from the corner of $`|x|`$ at $`x = 0`$ the equations are exactly linear, so this is exact until $`x`$ crosses zero.

![State space: the attractor, the two fixed points, the inbound direction and the outward spiral at x* = -1](../circuit/doc/math/state-space.png)

*The attractor (grey). Near $`x^* = -1`$ the flow comes in along a line (blue) and spirals out in a plane (red); the corner of $`|x|`$ folds it back.*

## 3. The prediction: fixed points and eigenvalues

> *If I have seen further it is by standing on the shoulders of Giants.*
> — Sir Isaac Newton, letter to Robert Hooke, 1675/6 [1]

None of this is new. Lagrange (1788) [2] read the stability of an equilibrium from the roots of one algebraic equation, now the characteristic equation. Maxwell (1868) [3] applied it to a machine, the steam-engine governor: stable when the real parts of all roots are negative. Routh (1877) [4] and Hurwitz (1895) [5] found tests without root-solving, and Lyapunov (1892) [6] proved that the linearised equations decide the nonlinear ones unless an eigenvalue sits on the imaginary axis.

Try $`\boldsymbol\delta = \mathbf v\, e^{\lambda t}`$; a solution needs $`\det(\lambda I - J) = 0`$, the **characteristic equation**

```math
\lambda^3 + A\lambda^2 + \lambda - s = 0 , \qquad\qquad (6)
```
which is the jerk equation with $`\lambda`$ in place of each derivative.

**Channel 0, $`A = 0.605`$, at $`x^* = -1`$:**

```math
\lambda_r = -0.837, \qquad \lambda_c = 0.116 \pm 1.087\,i \quad (\text{per } \tau). \qquad\qquad (7)
```
A **saddle focus**: in along one direction, spiralling out in the other two, growing $`1.96\times`$ per turn. In real time: growth 24.7 s⁻¹, rotation 36.8 Hz, decay −178 s⁻¹. (Check: the roots sum to $`-A`$ and multiply to $`-1`$. ✓)

At $`x^* = +1`$ the roles flip: one real root grows (0.588), the pair decays ($`-0.596 \pm 1.160\,i`$). Across the seven chaotic settings ($`A`$ = 0.571 to 0.645) the growth rate runs from 0.127 to 0.103 and the rotation barely moves (`circuit/jerk_design.py`); at $`A = 0.833`$ the board is periodic, not chaotic.

## 4. How sure: tolerances and fitting the board

Real parts are off their ratings (resistors 0.1 %, capacitors 1 %), so each board's answer comes in steps:

1. **Nominal:** the numbers above.
2. **Tolerance band:** 4000 simulated boards with random parts (`circuit/doc/analysis.py`). The capacitors dominate: 1 % in C3 moves the growth rate about 2 %.
3. **Fitted on the board:** the board records all three state variables, so the equations themselves can be fitted to a recording (`bench/fit_eq.py key`). Each equation of (4) gets its own coefficients and constant term, in the volts the ADC reports:

```math
\dot x = p_1 y + p_0, \qquad \dot y = q_1 z + q_0, \qquad \dot z = a z + b y + c \max(x - d, 0) + e \min(x - d, 0) + f . \qquad\qquad (8)
```
   The derivatives come from a cubic Savitzky–Golay filter (7 samples, 1.4 ms at 5 kS/s); each line of (8) is then a linear least-squares fit, and the bend $`d`$ of $`|x|`$ is found by searching ±0.15 V in 5 mV steps. The fixed point follows by setting (8) to zero, and the eigenvalues from its Jacobian, (5) with the fitted numbers:
```math
J = \begin{pmatrix} 0 & p_1 & 0 \\ 0 & 0 & q_1 \\ k & b & a \end{pmatrix}, \qquad k = c \text{ or } e \text{ (the branch of } |x| \text{ the fixed point is on)} .
```
   The fit uses the first 62 s run on each setting and leaves out the bottom of the swing ($`x < -2.1`$ V), where the board does something the equation does not describe: the attractor comes out smaller than the fitted equation predicts, while near the fixed point the fit holds. The CAL switches separately time each integrator's ramp on the reference, a check on the fitted rates.
4. **Compare:** each fitted board should land inside the band. If not, something is wrong, and we find out before using its data.

Channel 0 at $`x^* = -1`$, 95 % ranges from the simulated boards:

| | $`\lambda_r`$ | Growth rate Re $`\lambda_c`$ | Rotation Im $`\lambda_c`$ | $`x^*`$ (V) |
|---|---|---|---|---|
| Nominal (schematic) | −0.837 | 0.116 | 1.086 | −1.005 |
| Parts as rated (95 %) | −0.843 to −0.831 | 0.113 to 0.119 (±2.7 %) | 1.079 to 1.094 | −1.011 to −0.999 |

### Three levels for one board

| Level | What it knows | Where |
|---|---|---|
| 1. Circuit equations | the schematic and nominal part values | sections 1-3 |
| 2. Circuit equations fitted to the board | the equations' form; coefficients fitted to the board's three recorded state variables (step 3 above) | `bench/fit_eq.py key` |
| 3. Estimate from the recording | nothing about the equations: the full state, or one signal by delay embedding | any analysis method; compare it with level 2 |

Level 2 on the first two boards (clean session at the farm location, 2026-12-30), channel 0 ($`A = 0.605`$), fixed point $`x^* = -1`$, eigenvalues in units of the fitted $`\tau_1`$ (about 4.74 ms), $`x^*`$ in raw ADC volts:

| | $`\lambda_r`$ | Re $`\lambda_c`$ | Im $`\lambda_c`$ | $`x^*`$ |
|---|---|---|---|---|
| Level 1 (design) | −0.837 | 0.116 | 1.086 | −1.005 V (circuit volts) |
| Level 2, board 0006 | −0.840 | 0.116 | 1.085 | −1.068 V (raw) |
| Level 2, board 0004 | −0.832 | 0.111 | 1.085 | −1.057 V (raw) |

Board 0006 agrees with the design within about 1 % in every eigenvalue at every setting. Board 0004 does in the fast decay and the rotation, but its growth rate runs 3-4 % low at every setting, outside the parts band; on the 2026-12-28 session at the old location it was on the design (0.116), and the cause is not yet known (`doc/results/ripple-and-equation-fit.md`). Scoring is unaffected: each board is scored against its own level 2. $`x^*`$ differs because it is in raw ADC volts: the channels read about 47 mV low at 0 V, and the ADC's scale is not corrected. The methods see the same volts, so the comparison at level 3 is like for like.

## 5. The experiment: testing the prediction with data

The board records its three integrator outputs, $`x`$, $`y = \dot x`$ and $`z = \ddot x`$, so a method sees the full state and needs no delay embedding. The trajectory passes near $`x^* = -1`$ on every turn but never stays, so a method has to infer the fixed point and its eigenvalues from brief, repeated visits.

- **Easy:** the location $`x^*`$ and the rotation Im $`\lambda_c`$, which shows in every turn.
- **Hard:** the growth rate Re $`\lambda_c = 0.116`$, small next to the rotation, and the fast decay $`\lambda_r`$, which the data barely sample.
- **Scoring:** each estimate is compared with the board's fitted answer (level 2) and its range, in the raw ADC volts both sides share.


## References

Sources for the history in §3, the circuit method in §1 and the equation.

1. I. Newton, letter to R. Hooke, 5 February 1675/6. In *The Correspondence of Isaac Newton*, vol. 1, ed. H. W. Turnbull (Cambridge University Press, 1959), p. 416.
2. J.-L. Lagrange, *Méchanique analitique* (Paris: Veuve Desaint, 1788). Later editions: *Mécanique analytique*.
3. J. C. Maxwell, "On governors," *Proceedings of the Royal Society of London* **16**, 270–283 (1868). [doi:10.1098/rspl.1867.0055](https://doi.org/10.1098/rspl.1867.0055)
4. E. J. Routh, *A Treatise on the Stability of a Given State of Motion* (Adams Prize essay; London: Macmillan, 1877).
5. A. Hurwitz, "Ueber die Bedingungen, unter welchen eine Gleichung nur Wurzeln mit negativen reellen Theilen besitzt," *Mathematische Annalen* **46**, 273–284 (1895). [doi:10.1007/BF01446812](https://doi.org/10.1007/BF01446812)
6. A. M. Lyapunov, *The General Problem of the Stability of Motion* (Kharkov Mathematical Society, 1892; in Russian). English translation by A. T. Fuller, *International Journal of Control* **55**(3) (1992). [doi:10.1080/00207179208934253](https://doi.org/10.1080/00207179208934253)
7. A. Agarwal and J. H. Lang, *Foundations of Analog and Digital Electronic Circuits* (Morgan Kaufmann, 2005). The textbook of MIT 6.002.
8. S. J. Linz and J. C. Sprott, "Elementary chaotic flow," *Physics Letters A* **259**, 240–245 (1999). [sprott.physics.wisc.edu/pubs/paper240.htm](https://sprott.physics.wisc.edu/pubs/paper240.htm)

### The giants

<table><tr>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/newton.jpg" width="110" alt="Isaac Newton"><br><sub>Sir Isaac Newton<br>1643–1727</sub></td>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/lagrange.jpg" width="110" alt="Joseph-Louis Lagrange"><br><sub>Joseph-Louis Lagrange<br>1736–1813</sub></td>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/maxwell.jpg" width="110" alt="James Clerk Maxwell"><br><sub>James Clerk Maxwell<br>1831–1879</sub></td>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/routh.jpg" width="110" alt="Edward Routh"><br><sub>Edward Routh<br>1831–1907</sub></td>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/hurwitz.jpg" width="110" alt="Adolf Hurwitz"><br><sub>Adolf Hurwitz<br>1859–1919</sub></td>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/lyapunov.jpg" width="110" alt="Aleksandr Lyapunov"><br><sub>Aleksandr Lyapunov<br>1857–1918</sub></td>
<td align="center" valign="top"><img src="../circuit/doc/math/giants/agarwal.jpg" width="110" alt="Anant Agarwal"><br><sub>Anant Agarwal<br>with Jeffrey H. Lang<br>circuits textbook, 2005</sub></td>
</tr></table>

<sub>Portraits from Wikimedia Commons: [Isaac Newton](https://commons.wikimedia.org/wiki/File:Portrait_of_Sir_Isaac_Newton,_1689_(brightened).jpg) (public domain); [Joseph-Louis Lagrange](https://commons.wikimedia.org/wiki/File:Lagrange_crop.jpg) (cc0); [James Clerk Maxwell](https://commons.wikimedia.org/wiki/File:James-Clerk-Maxwell-1831-1879.jpg) (public domain); [Edward Routh](https://commons.wikimedia.org/wiki/File:Edward_J_Routh.jpg) (public domain); [Adolf Hurwitz](https://commons.wikimedia.org/wiki/File:Adolf_Hurwitz.jpg) (public domain); [Aleksandr Lyapunov](https://commons.wikimedia.org/wiki/File:Alexander_Ljapunow_jung.jpg) (public domain); [Anant Agarwal](https://commons.wikimedia.org/wiki/File:Anant_Agarwal_in_2015_New_America_panel.jpg) (New America, CC BY 3.0, cropped).</sub>

---

<p align="center"><sub><i>Every chaotic jerk is deterministic: it knows exactly what it will do next. It just won't tell you.</i></sub></p>
