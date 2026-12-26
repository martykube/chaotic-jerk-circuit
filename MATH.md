# The answer key: fixed points and eigenvalues from the circuit equations

<img src="circuit/art/badge.png" align="right" width="150" alt="The Chaotic Jerk badge from the back of the board">

The circuit is an analog computer: its op-amp integrators simulate a dynamical system in real time, and the board records the result. We solve the circuit's equations for the expected answer (fixed points and eigenvalues), then measure the real board with its calibration switches and compare the expected answer with the calibrated one. Methods that estimate stability from the recorded signal are then scored against that calibrated answer.

The page follows one path: **circuit → electrical engineering → ODEs → math → prediction → experiment.** The parts obey known laws, those laws give the ODEs, the ODEs give a predicted answer (fixed points and eigenvalues), tolerances and calibration say how sure that prediction is, and the board's recorded data test it.

## 1. The circuit

<p align="center"><img src="circuit/doc/math/jerk-circuit.svg" width="100%" alt="Simplified schematic of the jerk board: three inverting integrators U1A, U1B, U1C in a chain, an inverter U1D and a precision rectifier U2A, with labelled nets feeding back into U1A"></p>

*The whole board, simplified. Every connection shown was checked against the KiCad netlist. Left out: the CAL and RST switches (U6, U7), the multiplexer that picks R/A (U3), the ADC buffers, the power supplies and the Pico. The exact circuit is the KiCad schematic:*

<p align="center"><a href="circuit/kicad/jerk-schematic.pdf"><img src="circuit/doc/math/jerk-schematic.png" width="60%" alt="The full KiCad schematic of the jerk board (click for the PDF)"></a><br><sub>Full schematic: <a href="circuit/kicad/jerk-schematic.pdf">PDF</a>, source <a href="circuit/kicad/jerk.kicad_sch"><code>circuit/kicad/jerk.kicad_sch</code></a></sub></p>

The analysis follows the standard method of circuit theory (as in Agarwal and Lang [7]): write each element's law, apply Kirchhoff's current law (KCL) at each node, and solve for the capacitor voltages, which are the state variables.

**Element laws.**
- Resistor: $`v = iR`$.
- Capacitor: $`i = C\, dv/dt`$.
- Ideal op-amp with negative feedback: its two inputs sit at the same voltage, and no current flows into them. With the + input grounded, the − input is a *virtual ground* at 0 V.
- Ideal diode: conducts one way only.

**The integrator.** Each input $`V_i`$ drives a current $`V_i/R_i`$ into the virtual ground. None enters the op-amp, so KCL says it all flows into the capacitor:

<p align="center"><img src="circuit/doc/math/integrator.svg" width="480" alt="Inverting summing integrator: inputs v1 to vn through R1 to Rn into the minus input of the op-amp, capacitor C from the output back to that input, plus input grounded"></p>

```math
C\,\frac{dV_{\text{out}}}{dt} = -\sum_i \frac{V_i}{R_i} . \qquad\qquad (1)
```
Each integrator output is a state variable, and its rate of change is a weighted sum of the voltages wired into it, with weight $`1/R_i`$ and a minus sign. Choosing the resistors chooses the equation.

**The inverter** (U1D). KCL at the virtual ground: $`YM/R_7 + Y/R_8 = 0`$, so $`Y = -(R_8/R_7)\,YM = -YM`$.

<p align="center"><img src="circuit/doc/math/inverter.svg" width="380" alt="Inverting amplifier U1D: YM through R7 into the minus input, R8 feedback, output Y"></p>

**The precision rectifier** (U2A). For $`X > 0`$, current flows in through R9, the op-amp output swings negative, D2 conducts, and KCL at the virtual ground gives $`X/R_9 + HW/R_{10} = 0`$, so $`HW = -X`$. For $`X < 0`$, the output swings positive, D1 conducts and holds the loop closed, D2 is off, no current flows in R10, and $`HW = 0`$. Together: $`HW = -\max(X, 0)`$.

<p align="center"><img src="circuit/doc/math/rectifier.svg" width="460" alt="Precision half-wave rectifier U2A: X through R9 into the minus input, D1 from the output back to that input, D2 from the output to HW, R10 from HW back to the minus input"></p>

**KCL at the three summing nodes.** With $`R = 100\ \text{k}\Omega`$ (0.1 %) and C1 = C2 = C3 = $`C`$ = 47 nF (C0G, 1 %):

```math
\begin{aligned}
C\,\dot Z &= -\left( \frac{Y}{R_1} + \frac{X}{R_2} + \frac{HW}{R_3} + \frac{V_\text{REF}}{R_4} + \frac{Z}{R_A} \right) && \text{(U1A)} \\
C\,\dot{YM} &= -Z/R_5 && \text{(U1B)} \\
C\,\dot X &= -YM/R_6 && \text{(U1C)}
\end{aligned} \qquad\qquad (2)
```
The resistors set the coefficients. R1, R2, R5 and R6 are $`R`$, so their weight is 1. R3 = 49.9k ≈ $`R/2`$, so HW counts twice. R4 = 249k turns the +2.5 V reference into $`2.5 \times 100/249 = 1.004`$ V through $`R`$, the "1". $`R_A = R/A`$ is one of eight resistor networks (RA0–RA7, with RB0–RB6 in series where needed), picked by the 74HC4051 multiplexer under the Pico's control. Channel 0 is 160k + 5.1k = 165.1k, so $`A = 0.606`$; the mux's own on-resistance adds a little and is included in the analysis.

Now name the signals $`x = X`$, $`y = Y = -YM`$, $`z = Z`$ (volts) and set $`\tau = RC = 4.7`$ ms. The last two lines say $`\tau\dot x = y`$ and $`\tau\dot y = z`$. In the first, the rectifier and the plain X input combine into an absolute value, because $`-x - 2HW = -x + 2\max(x,0) = |x|`$, so $`\tau\dot z = -Az - y + |x| - 1`$.

The parts that set the equation are the resistor ratios and the time constants $`RC`$. The resistors are 0.1 % parts and their tolerance is carried as uncertainty. The 1 % capacitors are the largest uncertainty, so the board measures them: the CAL switch U6 lifts R1–R3 off the summing node, the mux is turned off, U1A ramps on the reference alone, and the Pico times the Z, YM and X ramps (section 4). RST (U7) shorts C1–C3 so every run starts from zero.

## 2. The ODEs

The integrator outputs are $`x`$, $`y = \dot x`$ and $`z = \ddot x`$, with time in units of $`\tau = 4.7`$ ms and $`x`$ in volts. So the board computes the jerk equation $`\dddot x = -A\,\ddot x - \dot x + |x| - 1`$ as

```math
\dot x = y, \qquad \dot y = z, \qquad \dot z = -A z - y + |x| - 1 . \qquad\qquad (3)
```

**Fixed points.** Set every rate to zero: $`y = 0`$, $`z = 0`$, and then $`|x| = 1`$. Two fixed points, $`(\mp 1, 0, 0)`$, for any $`A`$. The attractor winds around $`x^* = -1`$.

**Linearised.** Near a fixed point the offsets $`\boldsymbol\delta = (\delta x, \delta y, \delta z)`$ obey $`\dot{\boldsymbol\delta} = J\boldsymbol\delta`$, where row $`i`$ of the Jacobian $`J`$ holds the partial derivatives of equation $`i`$:

```math
J = \begin{pmatrix} 0 & 1 & 0 \\ 0 & 0 & 1 \\ s & -1 & -A \end{pmatrix}, \qquad s = \mathrm{sign}(x^*) . \qquad\qquad (4)
```
The only curve in the circuit is the corner of $`|x|`$ at $`x = 0`$. On either side $`|x|`$ is a straight line, so near a fixed point these linear equations are exact, not an approximation, until $`x`$ crosses zero.

![State space: the attractor, the two fixed points, the inbound direction and the outward spiral at x* = -1](circuit/doc/math/state-space.png)

*The attractor (grey) and the fixed points. Near $`x^* = -1`$ the flow comes in along one line (blue, the real eigenvalue $`\lambda_r < 0`$) and spirals out in a plane (red, the complex pair with Re $`\lambda_c > 0`$). The chaos is the trajectory being thrown out along the spiral, folded back by the corner of $`|x|`$, and brought in again along the line.*

## 3. The prediction: fixed points and eigenvalues

> *If I have seen further it is by standing on the shoulders of Giants.*
> — Sir Isaac Newton, letter to Robert Hooke, 1675/6 [1]

None of this section is new. Newton did not do this analysis himself, but the giants who did came soon after. Lagrange, in *Mécanique analytique* (1788) [2], linearised a mechanical system about its equilibrium (small oscillations of a loaded string, then the planets) and read its stability from the roots of one algebraic equation, long called the "secular equation" and now the characteristic equation. The first stability analysis of a machine was Maxwell's "On Governors" (*Proc. R. Soc.* **16**, 270, 1868) [3], on the steam-engine governor. His rule is the one used here: the motion is stable when "all the possible roots, and all the possible parts of the impossible roots" are negative, that is, the real roots and the real parts of the complex ones. Routh (1877) [4] and Hurwitz (1895) [5] found tests that need no root-solving. Lyapunov (1892) [6] proved that the linearised equations decide the stability of the full nonlinear ones whenever no eigenvalue lies on the imaginary axis.

Try $`\boldsymbol\delta = \mathbf v\, e^{\lambda t}`$: then $`J\mathbf v = \lambda \mathbf v`$, which needs $`\det(\lambda I - J) = 0`$. Expanding the determinant along its first row gives the **characteristic equation**

```math
\lambda^3 + A\lambda^2 + \lambda - s = 0 , \qquad\qquad (5)
```
which is the jerk equation itself with $`\lambda`$ in place of each derivative.

**Channel 0, $`A = 0.605`$, at $`x^* = -1`$** ($`s = -1`$): one real root and a complex pair,

```math
\lambda_r = -0.837, \qquad \lambda_c = 0.116 \pm 1.087\,i \quad (\text{per } \tau). \qquad\qquad (6)
```
Check: the roots add to $`-A`$ ($`-0.837 + 0.232 = -0.605`$) and multiply to $`s = -1`$ ($`-0.837 \times 1.195 = -1.000`$). ✓

What it means: a **saddle focus**. Along one direction the offset dies away ($`\lambda_r < 0`$); in the other two it spirals outward, growing by $`e^{2\pi \cdot 0.116/1.087} = 1.96\times`$ per turn. In real time, divide by $`\tau`$: growth $`0.116 / 4.7\ \text{ms} = 24.7\ \text{s}^{-1}`$, rotation $`1.087 / (2\pi \cdot 4.7\ \text{ms}) = 36.8`$ Hz, decay $`-178\ \text{s}^{-1}`$.

![Time series: the chaotic signal, and the linear prediction near x* matching the full equation until x crosses 0](circuit/doc/math/time-series.png)

*Top: the signal the board records. It passes near $`x^* = -1`$ but never sits there. Bottom: started just off $`x^*`$, the full equation (black) and the linear prediction $`\sum_k c_k\, \mathbf v_k\, e^{\lambda_k t}`$ (red, from the eigenvalues and eigenvectors) lie on top of each other until $`x`$ crosses 0, where the corner of $`|x|`$ takes over. The envelope grows as $`e^{0.116\,t/\tau}`$.*

At $`x^* = +1`$ the picture flips: one real root is positive (0.588, the escape direction) and the pair is stable ($`-0.597 \pm 1.160\,i`$).

### All eight settings (ideal components)

| Channel | $`A`$ | $`x^* = -1`$: $`\lambda_r`$ | $`x^* = -1`$: $`\lambda_c`$ | $`x^* = +1`$: real | $`x^* = +1`$: pair |
|---|---|---|---|---|---|
| 1 | 0.571 | −0.826 | 0.127 ± 1.093 i | 0.592 | −0.582 ± 1.162 i |
| 2 | 0.583 | −0.830 | 0.124 ± 1.091 i | 0.591 | −0.587 ± 1.161 i |
| 3 | 0.595 | −0.834 | 0.120 ± 1.089 i | 0.589 | −0.592 ± 1.161 i |
| 0 | 0.605 | −0.837 | 0.116 ± 1.087 i | 0.588 | −0.597 ± 1.160 i |
| 6 | 0.617 | −0.841 | 0.112 ± 1.085 i | 0.586 | −0.602 ± 1.159 i |
| 4 | 0.625 | −0.844 | 0.110 ± 1.083 i | 0.585 | −0.605 ± 1.159 i |
| 5 | 0.645 | −0.851 | 0.103 ± 1.079 i | 0.583 | −0.614 ± 1.157 i |
| 7 | 0.833 | −0.923 | 0.045 ± 1.040 i | 0.561 | −0.697 ± 1.139 i |

Units: per $`\tau`$ (multiply by 213 s⁻¹ for per second). $`A = R/R_A`$ is set by the multiplexer channel.

![Complex plane: eigenvalues at both fixed points for the eight A settings](circuit/doc/math/complex-plane.png)

*All eight settings in the complex plane. At $`x^* = -1`$ (filled) the complex pair sits just right of the axis: slow growth, fast rotation. Raising $`A`$ pulls it toward the axis (A = 0.833 is the leftmost pair, and is periodic, not chaotic). At $`x^* = +1`$ (open) the roles swap: one real root grows, the pair decays.*

## 4. How sure: tolerances and calibration

Real parts differ from their ratings: resistors 0.1 %, capacitors 1 %, plus switch on-resistance and op-amp offsets. So each board's answer is found in three steps, and checked at each.

1. **Nominal:** the table above, from the schematic's part values.
2. **Tolerance band:** what a board built from parts anywhere within their ratings could give. `circuit/doc/analysis.py` repeats sections 2 and 3 for 4000 simulated boards with random parts within tolerance. The capacitors dominate: the growth rate moves about 2 % for each 1 % in C3.
3. **Calibrated:** the board's CAL switches break the loop, feed each integrator a known level from the 2.5 V reference, and the firmware times the ramp. That measures each integrator's real $`R_iC_i`$, and the Jacobian becomes

   ```math
   J = \begin{pmatrix} 0 & g_1 & 0 \\ 0 & 0 & g_2 \\ s\,g_3 & -g_3 & -A g_3 \end{pmatrix}, \qquad g_i = \frac{\tau}{R_i C_i}\ \ (\text{all } 1 \text{ if nominal}). \qquad\qquad (7)
   ```
   Calibration measures the time constants only, not the resistor ratios (R1 to R3, the $`A`$ resistors) or the multiplexer's 40 to 110 Ω on-resistance, so those stay in the calibrated range below. (The $`A`$ resistors are not yet in the Monte Carlo; at 0.1 % they would add about ±0.16 % to the growth rate.)
4. **Compare:** each calibrated board should land inside the tolerance band. If one does not, something is wrong with that board or with the model, and we find out before using its data. The calibrated value, with its much narrower range, is that board's answer key for the benchmark.

Channel 0 ($`A = 0.605`$) at $`x^* = -1`$, 95 % ranges from the Monte Carlo:

| | $`\lambda_r`$ | Growth rate Re $`\lambda_c`$ | Rotation Im $`\lambda_c`$ | $`x^*`$ (V) |
|---|---|---|---|---|
| Nominal (schematic) | −0.837 | 0.116 | 1.087 | −1.005 |
| Parts as rated, uncalibrated | −0.843 to −0.831 | 0.113 to 0.119 (±2.7 %) | 1.079 to 1.094 | −1.011 to −0.999 |
| After calibration (simulated) | −0.839 to −0.836 | 0.115 to 0.117 (±0.7 %) | 1.085 to 1.088 | −1.011 to −0.998 |
| Board 1 to 5, calibrated | *at bring-up* | | | |

($`x^*`$ nominal is −1.005 V rather than −1 because the switch on-resistance and the reference divider are included. Calibration measures time constants, not the reference, so it does not narrow $`x^*`$; the fixed point's location is the easy part for every method anyway.)

## 5. The experiment: testing the prediction with data

The board records its three integrator outputs, $`x`$, $`y = \dot x`$ and $`z = \ddot x`$, so a method sees the full state and needs no delay embedding. The trajectory passes near $`x^* = -1`$ on every turn but never stays, so a method has to infer the fixed point and its eigenvalues from brief, repeated visits.

- **Easy:** the location $`x^*`$ and the rotation Im $`\lambda_c`$, which shows in every turn.
- **Hard:** the growth rate Re $`\lambda_c = 0.116`$, small next to the rotation, and the fast decay $`\lambda_r`$, which the data barely sample.
- **Scoring:** each estimate is compared with the board's calibrated answer and its range (section 4), in units of $`\tau`$ or per second.

The methods and the scoring live in the companion repo, [stability-from-data](https://github.com/martykube/stability-from-data).

## References

The history in §3 and the circuit method in §1, with the original sources.

1. I. Newton, letter to R. Hooke, 5 February 1675/6. In *The Correspondence of Isaac Newton*, vol. 1, ed. H. W. Turnbull (Cambridge University Press, 1959), p. 416.
2. J.-L. Lagrange, *Méchanique analitique* (Paris: Veuve Desaint, 1788). Later editions: *Mécanique analytique*.
3. J. C. Maxwell, "On governors," *Proceedings of the Royal Society of London* **16**, 270–283 (1868). [doi:10.1098/rspl.1867.0055](https://doi.org/10.1098/rspl.1867.0055)
4. E. J. Routh, *A Treatise on the Stability of a Given State of Motion* (Adams Prize essay; London: Macmillan, 1877).
5. A. Hurwitz, "Ueber die Bedingungen, unter welchen eine Gleichung nur Wurzeln mit negativen reellen Theilen besitzt," *Mathematische Annalen* **46**, 273–284 (1895). [doi:10.1007/BF01446812](https://doi.org/10.1007/BF01446812)
6. A. M. Lyapunov, *The General Problem of the Stability of Motion* (Kharkov Mathematical Society, 1892; in Russian). English translation by A. T. Fuller, *International Journal of Control* **55**(3) (1992). [doi:10.1080/00207179208934253](https://doi.org/10.1080/00207179208934253)
7. A. Agarwal and J. H. Lang, *Foundations of Analog and Digital Electronic Circuits* (Morgan Kaufmann, 2005). The textbook of MIT 6.002.

### The giants

<table><tr>
<td align="center" valign="top"><img src="circuit/doc/math/giants/newton.jpg" width="110" alt="Isaac Newton"><br><sub>Sir Isaac Newton<br>1643–1727</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/lagrange.jpg" width="110" alt="Joseph-Louis Lagrange"><br><sub>Joseph-Louis Lagrange<br>1736–1813</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/maxwell.jpg" width="110" alt="James Clerk Maxwell"><br><sub>James Clerk Maxwell<br>1831–1879</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/routh.jpg" width="110" alt="Edward Routh"><br><sub>Edward Routh<br>1831–1907</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/hurwitz.jpg" width="110" alt="Adolf Hurwitz"><br><sub>Adolf Hurwitz<br>1859–1919</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/lyapunov.jpg" width="110" alt="Aleksandr Lyapunov"><br><sub>Aleksandr Lyapunov<br>1857–1918</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/agarwal.jpg" width="110" alt="Anant Agarwal"><br><sub>Anant Agarwal<br>with Jeffrey H. Lang<br>circuits textbook, 2005</sub></td>
<td align="center" valign="top"><img src="circuit/art/badge.png" width="110" alt="The Chaotic Jerk badge"><br><sub>M. Kube<br>2026 –<br><i>not to be used for navigation</i></sub></td>
</tr></table>

<sub>Portraits from Wikimedia Commons: [Isaac Newton](https://commons.wikimedia.org/wiki/File:Portrait_of_Sir_Isaac_Newton,_1689_(brightened).jpg) (public domain); [Joseph-Louis Lagrange](https://commons.wikimedia.org/wiki/File:Lagrange_crop.jpg) (cc0); [James Clerk Maxwell](https://commons.wikimedia.org/wiki/File:James-Clerk-Maxwell-1831-1879.jpg) (public domain); [Edward Routh](https://commons.wikimedia.org/wiki/File:Edward_J_Routh.jpg) (public domain); [Adolf Hurwitz](https://commons.wikimedia.org/wiki/File:Adolf_Hurwitz.jpg) (public domain); [Aleksandr Lyapunov](https://commons.wikimedia.org/wiki/File:Alexander_Ljapunow_jung.jpg) (public domain); [Anant Agarwal](https://commons.wikimedia.org/wiki/File:Anant_Agarwal_in_2015_New_America_panel.jpg) (New America, CC BY 3.0, cropped).</sub>
