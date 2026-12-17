# The answer key: fixed points and eigenvalues from the circuit equations

The circuit is an analog computer: its op-amp integrators simulate a dynamical system in real time, and the board records the result. We solve the circuit's equations for the expected answer (fixed points and eigenvalues), then measure the real board with its calibration switches and compare the expected answer with the calibrated one. Methods that estimate stability from the recorded signal are then scored against that calibrated answer.

Solving the equations takes three steps: find the fixed points, linearise around each one, take eigenvalues.

## 1. The equation as three first-order equations

The circuit simulates

```math
\dddot x = -A\,\ddot x - \dot x + |x| - 1 \qquad\qquad (1)
```
with time in units of $`\tau = RC = 100\ \text{k}\Omega \times 47\ \text{nF} = 4.7`$ ms and $`x`$ in volts. The three integrator outputs are $`x`$, $`y = \dot x`$ and $`z = \ddot x`$, so the board is really

```math
\begin{aligned}
\dot x &= y \\
\dot y &= z \\
\dot z &= -A z - y + |x| - 1
\end{aligned} \qquad\qquad (2)
```
## 2. Fixed points: set every rate to zero

$`\dot x = 0`$ gives $`y = 0`$. $`\dot y = 0`$ gives $`z = 0`$. Then $`\dot z = 0`$ leaves

```math
|x| - 1 = 0 \quad\Rightarrow\quad x^* = -1 \ \text{ or } \ x^* = +1 . \qquad\qquad (3)
```
Two fixed points, at $`(\mp 1, 0, 0)`$, whatever $`A`$ is. The chaotic attractor winds around $`x^* = -1`$.

## 3. Linearise: the Jacobian

Near a fixed point, write $`x = x^* + \delta x`$ (and the same for $`y, z`$) and keep only first-order terms. The three equations then stack into one matrix equation for the small offsets:

```math
\frac{d}{dt}\begin{pmatrix} \delta x \\ \delta y \\ \delta z \end{pmatrix} = J \begin{pmatrix} \delta x \\ \delta y \\ \delta z \end{pmatrix} \qquad\qquad (4)
```
where $`J`$, the Jacobian, is the matrix of partial derivatives: row $`i`$ holds the derivatives of equation $`i`$.

```math
J = \begin{pmatrix} \dfrac{\partial \dot x}{\partial x} & \dfrac{\partial \dot x}{\partial y} & \dfrac{\partial \dot x}{\partial z} \\[8pt] \dfrac{\partial \dot y}{\partial x} & \dfrac{\partial \dot y}{\partial y} & \dfrac{\partial \dot y}{\partial z} \\[8pt] \dfrac{\partial \dot z}{\partial x} & \dfrac{\partial \dot z}{\partial y} & \dfrac{\partial \dot z}{\partial z} \end{pmatrix} = \begin{pmatrix} 0 & 1 & 0 \\ 0 & 0 & 1 \\ s & -1 & -A \end{pmatrix} \qquad\qquad (5)
```
where $`s = d|x|/dx = \mathrm{sign}(x^*)`$ is the slope of $`|x|`$ at the fixed point.

The only curve in the circuit is the corner of $`|x|`$ at $`x = 0`$. Away from it, $`|x|`$ is a straight line with slope $`s = -1`$ (at $`x^* = -1`$) or $`s = +1`$ (at $`x^* = +1`$), so near either fixed point the linear equations are not an approximation: they are exact as long as $`x`$ stays on the same side of zero.

![State space: the attractor, the two fixed points, the inbound direction and the outward spiral at x* = -1](circuit/doc/math/state-space.png)

*The attractor (grey) and the fixed points. Near $`x^* = -1`$ the flow comes in along one line (blue, the real eigenvalue $`\lambda_r < 0`$) and spirals out in a plane (red, the complex pair with Re $`\lambda_c > 0`$). The chaos is the trajectory being thrown out along the spiral, folded back by the corner of $`|x|`$, and brought in again along the line.*

## 4. Eigenvalues

> *If I have seen further it is by standing on the shoulders of Giants.*
> — Isaac Newton, letter to Robert Hooke, 1675/6

None of this section is new. Newton did not do this analysis himself, but the giants who did came soon after. Lagrange, in *Mécanique analytique* (1788), linearised a mechanical system about its equilibrium (small oscillations of a loaded string, then the planets) and read its stability from the roots of one algebraic equation, long called the "secular equation" and now the characteristic equation. The first stability analysis of a machine was Maxwell's "On Governors" (*Proc. R. Soc.* **16**, 270, 1868), on the steam-engine governor. His rule is the one used here: the motion is stable when "all the possible roots, and all the possible parts of the impossible roots" are negative, that is, the real roots and the real parts of the complex ones. Routh (1877) and Hurwitz (1895) found tests that need no root-solving. Lyapunov (1892) proved that the linearised equations decide the stability of the full nonlinear ones whenever no eigenvalue lies on the imaginary axis.

Try a solution $`\boldsymbol\delta = \mathbf v\, e^{\lambda t}`$. Then $`\lambda \mathbf v = J \mathbf v`$, that is $`(\lambda I - J)\,\mathbf v = 0`$, which has a solution $`\mathbf v \neq 0`$ only if the determinant is zero:

```math
\det(\lambda I - J) = \det\left[\, \lambda \begin{pmatrix} 1 & 0 & 0 \\ 0 & 1 & 0 \\ 0 & 0 & 1 \end{pmatrix} - \begin{pmatrix} 0 & 1 & 0 \\ 0 & 0 & 1 \\ s & -1 & -A \end{pmatrix} \right] = \begin{vmatrix} \lambda & -1 & 0 \\ 0 & \lambda & -1 \\ -s & 1 & \lambda + A \end{vmatrix} = 0 \qquad\qquad (6)
```
Expand along the first row (each entry times the 2×2 determinant left when its row and column are crossed out, with signs $`+,-,+`$):

```math
\begin{aligned}
\begin{vmatrix} \lambda & -1 & 0 \\ 0 & \lambda & -1 \\ -s & 1 & \lambda + A \end{vmatrix}
&= \lambda \begin{vmatrix} \lambda & -1 \\ 1 & \lambda + A \end{vmatrix} - (-1) \begin{vmatrix} 0 & -1 \\ -s & \lambda + A \end{vmatrix} + 0 \\[6pt]
&= \lambda\left[\lambda(\lambda + A) + 1\right] + \left[0 - s\right] \\[4pt]
&= \lambda^3 + A\lambda^2 + \lambda - s
\end{aligned} \qquad\qquad (7)
```
So the **characteristic equation** is

```math
\lambda^3 + A\lambda^2 + \lambda - s = 0 . \qquad\qquad (8)
```
For a jerk equation this is just the equation itself with $`\lambda`$ in place of each derivative.

- At $`x^* = -1`$ ($`s = -1`$): $`\lambda^3 + A\lambda^2 + \lambda + 1 = 0`$.
- At $`x^* = +1`$ ($`s = +1`$): $`\lambda^3 + A\lambda^2 + \lambda - 1 = 0`$.

**Worked example, channel 0, $`A = 0.605`$, at $`x^* = -1`$.** The cubic has one real root and a complex pair:

```math
\lambda_r = -0.837, \qquad \lambda_c = 0.116 \pm 1.087\,i \quad (\text{per } \tau). \qquad\qquad (9)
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
3. **Calibrated:** the board's CAL switches break the loop, feed each integrator a known level from the 2.5 V reference, and the firmware times the ramp. That measures each integrator's real $`R_iC_i`$. Redo steps 2 to 4 with the measured values: the matrix becomes

```math
J = \begin{pmatrix} 0 & g_1 & 0 \\ 0 & 0 & g_2 \\ s\,g_3 & -g_3 & -A g_3 \end{pmatrix}, \qquad g_i = \frac{\tau}{R_i C_i}\ \ (\text{all } 1 \text{ if nominal}). \qquad\qquad (10)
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
