"""Design check for the PWL jerk circuit  x''' = -A x'' - x' + |x| - 1  (dimensionless, t in units of RC).
Equilibria x* = +-1; Jacobian char. poly  s^3 + A s^2 + s - sgn(x*) = 0.
Prints eigenvalues and saddle index vs A, and whether the attractor is chaotic + its voltage range."""
import numpy as np
from scipy.integrate import solve_ivp

def f(t, u, A):
    x, y, z = u
    return [y, z, -A*z - y + abs(x) - 1]

def eig(A, s):
    r = np.roots([1, A, 1, -s]); return r[np.argsort(r.imag)]

def lyap_max(A, T=4000, dt=0.01):
    u = np.array([0.1, 0, 0]); sol = solve_ivp(f, (0, 200), u, args=(A,), rtol=1e-9, atol=1e-11); u = sol.y[:, -1]
    if np.abs(u).max() > 50: return np.nan, None
    d0 = 1e-8; v = u + [d0, 0, 0]; s = 0; n = int(T/1)
    traj = []
    for k in range(n):
        a = solve_ivp(f, (0, 1), u, args=(A,), rtol=1e-9, atol=1e-11, max_step=dt*10)
        b = solve_ivp(f, (0, 1), v, args=(A,), rtol=1e-9, atol=1e-11, max_step=dt*10)
        u, v = a.y[:, -1], b.y[:, -1]; traj.append(a.y)
        if np.abs(u).max() > 50: return np.nan, None
        d = np.linalg.norm(v-u); s += np.log(d/d0); v = u + (v-u)*d0/d
    return s/n, np.hstack(traj)

print("A    | x*=-1: lam_r   Re lam_c  Im lam_c   nu=Re/|lam_r| | x*=+1 eigs            | MLE    | x range      y range      z range")
for A in [0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.8, 0.9, 1.0]:
    em = eig(A, -1); lr = em[np.abs(em.imag) < 1e-9].real[0]; lc = em[em.imag > 1e-9][0]
    ep = eig(A, +1)
    mle, tr = lyap_max(A, T=1500)
    rng = "diverged" if tr is None else "  ".join(f"[{tr[i].min():+.2f},{tr[i].max():+.2f}]" for i in range(3))
    print(f"{A:4.2f} | {lr:+.3f}  {lc.real:+.3f}  {lc.imag:+.3f}   {lc.real/abs(lr):5.2f}        | "
          f"{' '.join(f'{e.real:+.2f}{e.imag:+.2f}j' for e in ep)} | {mle:+.3f} | {rng}")
