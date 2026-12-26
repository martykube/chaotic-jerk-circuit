# The answer key: fixed points and eigenvalues from the circuit equations

<img src="circuit/art/badge.png" align="right" width="150" alt="The Chaotic Jerk badge from the back of the board">

The circuit is an analog computer: its op-amp integrators simulate a dynamical system in real time, and the board records the result. We solve the circuit's equations for the expected answer (fixed points and eigenvalues), then measure the real board with its calibration switches and compare the expected answer with the calibrated one. Methods that estimate stability from the recorded signal are then scored against that calibrated answer.

Solving the equations takes three steps: find the fixed points, linearise around each one, take eigenvalues.

## 0. From the circuit to the equation

Both boards are built from one textbook block, the **inverting op-amp integrator**: an op-amp with a capacitor $`C`$ from its output back to its inverting input (the *summing node*), and each input voltage $`V_i`$ fed to that node through its own resistor $`R_i`$. The op-amp drives its output so that the summing node sits at 0 V (a *virtual ground*). Each input then pushes a current $`V_i/R_i`$ into the node. Nothing flows into the op-amp itself, so all of that current must go through the capacitor, and a capacitor's current is $`C\, dV/dt`$. 

<p align="center"><img src="circuit/doc/math/integrator.svg" width="560" alt="Inverting summing integrator: inputs v1 to vn through R1 to Rn into the minus input of the op-amp, capacitor C from the output back to that input, plus input grounded"></p>

With the output on the far side of the capacitor:

```math
C\,\frac{dV_{\text{out}}}{dt} = -\sum_i \frac{V_i}{R_i} \qquad\qquad (1)
```
That is the whole trick: **each integrator output is a state variable, and its rate of change is a weighted sum of the voltages wired into it**, with weight $`1/R_i`$ and a minus sign. Choosing the resistors chooses the equation.

The jerk board chains three integrators and two helpers. Part numbers below are from the schematic ([`circuit/kicad/jerk-schematic.pdf`](circuit/kicad/jerk-schematic.pdf)); all three integrator capacitors are 47 nF C0G (1 %), and the base resistor is $`R = 100\ \text{k}\Omega`$ (0.1 %), so $`\tau = RC = 4.7`$ ms.

| Block | Parts | Wired as | Gives |
|---|---|---|---|
| U1C, integrator → X | C3; R6 100k | YM through R6 | $`\tau\,\dot X = -YM`$ |
| U1B, integrator → YM | C2; R5 100k | Z through R5 | $`\tau\,\dot{YM} = -Z`$ |
| U1D, inverter → +Y | R7, R8 10k | YM, gain −1 | $`Y = -YM`$ |
| U2A, precision half-wave rectifier → HW | R9, R10 10k; D1, D2 1N4148W | X | $`HW = -\max(X, 0)`$ |
| U1A, integrator → Z | C1; R1 100k (+Y); R2 100k (X); R3 49.9k (HW, so about $`R/2`$); R4 249k (2.5 V reference, so 1.004 V through $`R`$); $`R/A`$ through mux U3 | Z, Y, X, HW, reference | $`\tau\,\dot Z = -(A Z + Y + X + 2\,HW + 1)`$ |

The $`A`$ resistor is one of eight networks RA0 to RA7 (with RB0 to RB6 in series where needed) from Z to the summing node, picked by the 74HC4051 multiplexer U3 under the Pico's control. For channel 0 it is RA0 160k + RB0 5.1k = 165.1k, so $`A = 100\text{k}/165.1\text{k} = 0.606`$; the mux's own on-resistance adds a little and is included in the analysis. The op-amps are the four sections of U1 (OPA4171) plus U2A.

(A resistor $`R/A`$ has weight $`A/R`$, so it multiplies its input by $`A`$; $`R/2`$ doubles. The multiplexer picks which $`R/A`$ resistor is connected, which is how the board steps through its eight settings.)

Now name the signals: $`x = X`$, $`y = Y = -YM`$, $`z = Z`$ (in volts). The first two rows say $`\tau \dot x = y`$ and $`\tau \dot y = z`$. In the last row, the rectifier and the plain $`X`$ input combine into an absolute value, because $`|x| = 2\max(x, 0) - x`$:

```math
-X - 2\,HW = -x + 2\max(x, 0) = |x| \qquad\qquad (2)
```
so $`\tau \dot z = -A z - y + |x| - 1`$. Measuring time in units of $`\tau`$ removes the $`\tau`$, and the three lines are the system below. The parts that set the equation are the resistor ratios ($`A`$, the 2 and the 1s) and the time constants $`RC`$. The 1 % capacitors are the largest uncertainty, so the calibration measures the time constants: the CAL switch U6 lifts R1 to R3 off the summing node and AOFF turns the mux off, so U1A ramps on the reference alone and the Pico times the Z, YM and X ramps. That measures C1, C2 and C3 (with their resistors) on each board. RST (U7) shorts C1 to C3 so every run starts from zero. The resistor ratios are **not** measured: the resistors are 0.1 % parts, and their tolerance is carried as uncertainty instead (section 6).

## 1. The equation as three first-order equations

The circuit simulates

```math
\dddot x = -A\,\ddot x - \dot x + |x| - 1 \qquad\qquad (3)
```
with time in units of $`\tau = RC = 100\ \text{k}\Omega \times 47\ \text{nF} = 4.7`$ ms and $`x`$ in volts. The three integrator outputs are $`x`$, $`y = \dot x`$ and $`z = \ddot x`$, so the board is really

```math
\begin{aligned}
\dot x &= y \\
\dot y &= z \\
\dot z &= -A z - y + |x| - 1
\end{aligned} \qquad\qquad (4)
```
## 2. Fixed points: set every rate to zero

$`\dot x = 0`$ gives $`y = 0`$. $`\dot y = 0`$ gives $`z = 0`$. Then $`\dot z = 0`$ leaves

```math
|x| - 1 = 0 \quad\Rightarrow\quad x^* = -1 \ \text{ or } \ x^* = +1 . \qquad\qquad (5)
```
Two fixed points, at $`(\mp 1, 0, 0)`$, whatever $`A`$ is. The chaotic attractor winds around $`x^* = -1`$.

## 3. Linearise: the Jacobian

Near a fixed point, write $`x = x^* + \delta x`$ (and the same for $`y, z`$) and keep only first-order terms. The three equations then stack into one matrix equation for the small offsets:

```math
\frac{d}{dt}\begin{pmatrix} \delta x \\ \delta y \\ \delta z \end{pmatrix} = J \begin{pmatrix} \delta x \\ \delta y \\ \delta z \end{pmatrix} \qquad\qquad (6)
```
where $`J`$, the Jacobian, is the matrix of partial derivatives: row $`i`$ holds the derivatives of equation $`i`$.

```math
J = \begin{pmatrix} \dfrac{\partial \dot x}{\partial x} & \dfrac{\partial \dot x}{\partial y} & \dfrac{\partial \dot x}{\partial z} \\[8pt] \dfrac{\partial \dot y}{\partial x} & \dfrac{\partial \dot y}{\partial y} & \dfrac{\partial \dot y}{\partial z} \\[8pt] \dfrac{\partial \dot z}{\partial x} & \dfrac{\partial \dot z}{\partial y} & \dfrac{\partial \dot z}{\partial z} \end{pmatrix} = \begin{pmatrix} 0 & 1 & 0 \\ 0 & 0 & 1 \\ s & -1 & -A \end{pmatrix} \qquad\qquad (7)
```
where $`s = d|x|/dx = \mathrm{sign}(x^*)`$ is the slope of $`|x|`$ at the fixed point.

The only curve in the circuit is the corner of $`|x|`$ at $`x = 0`$. Away from it, $`|x|`$ is a straight line with slope $`s = -1`$ (at $`x^* = -1`$) or $`s = +1`$ (at $`x^* = +1`$), so near either fixed point the linear equations are not an approximation: they are exact as long as $`x`$ stays on the same side of zero.

![State space: the attractor, the two fixed points, the inbound direction and the outward spiral at x* = -1](circuit/doc/math/state-space.png)

*The attractor (grey) and the fixed points. Near $`x^* = -1`$ the flow comes in along one line (blue, the real eigenvalue $`\lambda_r < 0`$) and spirals out in a plane (red, the complex pair with Re $`\lambda_c > 0`$). The chaos is the trajectory being thrown out along the spiral, folded back by the corner of $`|x|`$, and brought in again along the line.*

## 4. Eigenvalues

> *If I have seen further it is by standing on the shoulders of Giants.*
> — Isaac Newton, letter to Robert Hooke, 1675/6 [1]

None of this section is new. Newton did not do this analysis himself, but the giants who did came soon after. Lagrange, in *Mécanique analytique* (1788) [2], linearised a mechanical system about its equilibrium (small oscillations of a loaded string, then the planets) and read its stability from the roots of one algebraic equation, long called the "secular equation" and now the characteristic equation. The first stability analysis of a machine was Maxwell's "On Governors" (*Proc. R. Soc.* **16**, 270, 1868) [3], on the steam-engine governor. His rule is the one used here: the motion is stable when "all the possible roots, and all the possible parts of the impossible roots" are negative, that is, the real roots and the real parts of the complex ones. Routh (1877) [4] and Hurwitz (1895) [5] found tests that need no root-solving. Lyapunov (1892) [6] proved that the linearised equations decide the stability of the full nonlinear ones whenever no eigenvalue lies on the imaginary axis.

Try a solution $`\boldsymbol\delta = \mathbf v\, e^{\lambda t}`$. Then $`\lambda \mathbf v = J \mathbf v`$, that is $`(\lambda I - J)\,\mathbf v = 0`$, which has a solution $`\mathbf v \neq 0`$ only if the determinant is zero:

```math
\det(\lambda I - J) = \det\left[\, \lambda \begin{pmatrix} 1 & 0 & 0 \\ 0 & 1 & 0 \\ 0 & 0 & 1 \end{pmatrix} - \begin{pmatrix} 0 & 1 & 0 \\ 0 & 0 & 1 \\ s & -1 & -A \end{pmatrix} \right] = \begin{vmatrix} \lambda & -1 & 0 \\ 0 & \lambda & -1 \\ -s & 1 & \lambda + A \end{vmatrix} = 0 \qquad\qquad (8)
```
Expand along the first row (each entry times the 2×2 determinant left when its row and column are crossed out, with signs $`+,-,+`$):

```math
\begin{aligned}
\begin{vmatrix} \lambda & -1 & 0 \\ 0 & \lambda & -1 \\ -s & 1 & \lambda + A \end{vmatrix}
&= \lambda \begin{vmatrix} \lambda & -1 \\ 1 & \lambda + A \end{vmatrix} - (-1) \begin{vmatrix} 0 & -1 \\ -s & \lambda + A \end{vmatrix} + 0 \\[6pt]
&= \lambda\left[\lambda(\lambda + A) + 1\right] + \left[0 - s\right] \\[4pt]
&= \lambda^3 + A\lambda^2 + \lambda - s
\end{aligned} \qquad\qquad (9)
```
So the **characteristic equation** is

```math
\lambda^3 + A\lambda^2 + \lambda - s = 0 . \qquad\qquad (10)
```
For a jerk equation this is just the equation itself with $`\lambda`$ in place of each derivative.

- At $`x^* = -1`$ ($`s = -1`$): $`\lambda^3 + A\lambda^2 + \lambda + 1 = 0`$.
- At $`x^* = +1`$ ($`s = +1`$): $`\lambda^3 + A\lambda^2 + \lambda - 1 = 0`$.

**Worked example, channel 0, $`A = 0.605`$, at $`x^* = -1`$.** The cubic has one real root and a complex pair:

```math
\lambda_r = -0.837, \qquad \lambda_c = 0.116 \pm 1.087\,i \quad (\text{per } \tau). \qquad\qquad (11)
```
Check: the three roots must add to $`-A`$: $`-0.837 + 2(0.116) = -0.605`$. ✓ And multiply to $`-1`$: $`-0.837 \times (0.116^2 + 1.087^2) = -0.837 \times 1.195 = -1.000`$. ✓

What it means: a **saddle focus**. Along one direction the offset dies away ($`\lambda_r < 0`$); in the other two it spirals outward, growing by $`e^{2\pi \cdot 0.116/1.087} = 1.96\times`$ per turn. In real time, divide by $`\tau`$: growth $`0.116 / 4.7\ \text{ms} = 24.7\ \text{s}^{-1}`$, rotation $`1.087 / (2\pi \cdot 4.7\ \text{ms}) = 36.8`$ Hz, decay $`-178\ \text{s}^{-1}`$.

![Time series: the chaotic signal, and the linear prediction near x* matching the full equation until x crosses 0](circuit/doc/math/time-series.png)

*Top: the signal the board records. It passes near $`x^* = -1`$ but never sits there. Bottom: started just off $`x^*`$, the full equation (black) and the linear prediction $`\sum_k c_k\, \mathbf v_k\, e^{\lambda_k t}`$ (red, from the eigenvalues and eigenvectors) lie on top of each other until $`x`$ crosses 0, where the corner of $`|x|`$ takes over. The envelope grows as $`e^{0.116\,t/\tau}`$.*

At $`x^* = +1`$ the picture flips: one real root is positive (0.588, the escape direction) and the pair is stable ($`-0.597 \pm 1.160\,i`$).

## 5. All eight settings (ideal components)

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

## 6. Nominal, then calibrated, then compare

Real parts differ from their ratings: resistors 0.1 %, capacitors 1 %, plus switch on-resistance and op-amp offsets. So each board's answer is found in three steps, and checked at each.

1. **Nominal:** the table above, from the schematic's part values.
2. **Tolerance band:** what a board built from parts anywhere within their ratings could give. `circuit/doc/analysis.py` repeats steps 2 to 4 for 4000 simulated boards with random parts within tolerance. The capacitors dominate: the growth rate moves about 2 % for each 1 % in C3.
3. **Calibrated:** the board's CAL switches break the loop, feed each integrator a known level from the 2.5 V reference, and the firmware times the ramp. That measures each integrator's real $`R_iC_i`$. Redo steps 2 to 4 with the measured values: the matrix becomes This measures the time constants only. It does not measure the resistor ratios (R1 to R3, the $`A`$ resistors) or the multiplexer's on-resistance, so those 0.1 % tolerances and the 40 to 110 Ω on-resistance stay in the calibrated range below. (The $`A`$ resistors RA/RB are not yet in the Monte Carlo; at 0.1 % they would add about ±0.16 % to the growth rate, from its sensitivity of 1.6 % per 1 % in $`R_A`$.)

```math
J = \begin{pmatrix} 0 & g_1 & 0 \\ 0 & 0 & g_2 \\ s\,g_3 & -g_3 & -A g_3 \end{pmatrix}, \qquad g_i = \frac{\tau}{R_i C_i}\ \ (\text{all } 1 \text{ if nominal}). \qquad\qquad (12)
```
4. **Compare:** each calibrated board should land inside the tolerance band. If one does not, something is wrong with that board or with the model, and we find out before using its data. The calibrated value, with its much narrower range, is that board's answer key for the benchmark.

Channel 0 ($`A = 0.605`$) at $`x^* = -1`$, 95 % ranges from the Monte Carlo:

| | $`\lambda_r`$ | Growth rate Re $`\lambda_c`$ | Rotation Im $`\lambda_c`$ | $`x^*`$ (V) |
|---|---|---|---|---|
| Nominal (schematic) | −0.837 | 0.116 | 1.087 | −1.005 |
| Parts as rated, uncalibrated | −0.843 to −0.831 | 0.113 to 0.119 (±2.7 %) | 1.079 to 1.094 | −1.011 to −0.999 |
| After calibration (simulated) | −0.839 to −0.836 | 0.115 to 0.117 (±0.7 %) | 1.085 to 1.088 | −1.011 to −0.998 |
| Board 1 to 5, calibrated | *at bring-up* | | | |

($`x^*`$ nominal is −1.005 V rather than −1 because the switch on-resistance and the reference divider are included. Calibration measures time constants, not the reference, so it does not narrow $`x^*`$; the fixed point's location is the easy part for every method anyway.)

## References

The history in §4, with the original sources.

1. I. Newton, letter to R. Hooke, 5 February 1675/6. In *The Correspondence of Isaac Newton*, vol. 1, ed. H. W. Turnbull (Cambridge University Press, 1959), p. 416.
2. J.-L. Lagrange, *Méchanique analitique* (Paris: Veuve Desaint, 1788). Later editions: *Mécanique analytique*.
3. J. C. Maxwell, "On governors," *Proceedings of the Royal Society of London* **16**, 270–283 (1868). [doi:10.1098/rspl.1867.0055](https://doi.org/10.1098/rspl.1867.0055)
4. E. J. Routh, *A Treatise on the Stability of a Given State of Motion* (Adams Prize essay; London: Macmillan, 1877).
5. A. Hurwitz, "Ueber die Bedingungen, unter welchen eine Gleichung nur Wurzeln mit negativen reellen Theilen besitzt," *Mathematische Annalen* **46**, 273–284 (1895). [doi:10.1007/BF01446812](https://doi.org/10.1007/BF01446812)
6. A. M. Lyapunov, *The General Problem of the Stability of Motion* (Kharkov Mathematical Society, 1892; in Russian). English translation by A. T. Fuller, *International Journal of Control* **55**(3) (1992). [doi:10.1080/00207179208934253](https://doi.org/10.1080/00207179208934253)

### The giants

<table><tr>
<td align="center" valign="top"><img src="circuit/doc/math/giants/newton.jpg" width="110" alt="Isaac Newton"><br><sub>Isaac Newton<br>1643–1727</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/lagrange.jpg" width="110" alt="Joseph-Louis Lagrange"><br><sub>Joseph-Louis Lagrange<br>1736–1813</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/maxwell.jpg" width="110" alt="James Clerk Maxwell"><br><sub>James Clerk Maxwell<br>1831–1879</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/routh.jpg" width="110" alt="Edward Routh"><br><sub>Edward Routh<br>1831–1907</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/hurwitz.jpg" width="110" alt="Adolf Hurwitz"><br><sub>Adolf Hurwitz<br>1859–1919</sub></td>
<td align="center" valign="top"><img src="circuit/doc/math/giants/lyapunov.jpg" width="110" alt="Aleksandr Lyapunov"><br><sub>Aleksandr Lyapunov<br>1857–1918</sub></td>
<td align="center" valign="top"><img src="circuit/art/badge.png" width="110" alt="The Chaotic Jerk badge"><br><sub>M. Kube<br>2026 –<br><i>not to be used for navigation</i></sub></td>
</tr></table>

<sub>Portraits from Wikimedia Commons: [Isaac Newton](https://commons.wikimedia.org/wiki/File:Portrait_of_Sir_Isaac_Newton,_1689_(brightened).jpg) (public domain); [Joseph-Louis Lagrange](https://commons.wikimedia.org/wiki/File:Lagrange_crop.jpg) (cc0); [James Clerk Maxwell](https://commons.wikimedia.org/wiki/File:James-Clerk-Maxwell-1831-1879.jpg) (public domain); [Edward Routh](https://commons.wikimedia.org/wiki/File:Edward_J_Routh.jpg) (public domain); [Adolf Hurwitz](https://commons.wikimedia.org/wiki/File:Adolf_Hurwitz.jpg) (public domain); [Aleksandr Lyapunov](https://commons.wikimedia.org/wiki/File:Alexander_Ljapunow_jung.jpg) (public domain).</sub>
