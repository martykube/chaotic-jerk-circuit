"""Scan x''' = -A x'' - K x' + B|x| - 1 over (A, B) with K=1: max Lyapunov exponent (RK4 + tangent), bounded?, nu at x*=-1/B."""
import numpy as np
A_ = np.linspace(0.3, 1.2, 46); B_ = np.array([0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0]); K = 1.0
A, B = np.meshgrid(A_, B_); A = A.ravel(); B = B.ravel(); n = A.size
def F(u):
    x, y, z = u; return np.array([y, z, -A*z - K*y + B*np.abs(x) - 1])
def J(u, v):
    x = u[0]; return np.array([v[1], v[2], -A*v[2] - K*v[1] + B*np.sign(x)*v[0]])
u = np.tile(np.array([[-0.1], [0.0], [0.0]]), (1, n)) + 1e-3*np.random.default_rng(0).standard_normal((3, n))
v = np.tile(np.array([[1.0], [0.0], [0.0]]), (1, n)); h = 0.01; S = np.zeros(n); xmin = np.full(n, 9e9); xmax = -xmin
for k in range(400000):
    k1 = F(u); l1 = J(u, v); k2 = F(u+h/2*k1); l2 = J(u+h/2*k1, v+h/2*l1)
    k3 = F(u+h/2*k2); l3 = J(u+h/2*k2, v+h/2*l2); k4 = F(u+h*k3); l4 = J(u+h*k3, v+h*l3)
    u = u + h/6*(k1+2*k2+2*k3+k4); v = v + h/6*(l1+2*l2+2*l3+l4)
    u = np.where(np.abs(u) > 1e3, np.nan, u)
    if k % 100 == 0:
        nv = np.linalg.norm(v, axis=0); 
        if k >= 50000: S += np.log(nv)
        v = v/nv
        if k >= 50000: xmin = np.fmin(xmin, u[0]); xmax = np.fmax(xmax, u[0])
mle = S/((400000-50000)*h)
for b in B_:
    m = B == b
    r = np.roots  # nu at x* = -1/B: s^3 + A s^2 + K s + B
    line = []
    for a, l, lo, hi in zip(A[m], mle[m], xmin[m], xmax[m]):
        e = np.roots([1, a, K, b]); lr = e[np.abs(e.imag) < 1e-9].real.min(); lc = e[e.imag > 1e-9]
        nu = lc[0].real/abs(lr) if lc.size else np.nan
        tag = 'D' if np.isnan(l) else ('C' if l > 0.01 else '.')
        line.append((a, tag, nu, l, lo, hi))
    ch = [t for t in line if t[1] == 'C']
    print(f"B={b:4.2f}: " + ''.join(t[1] for t in line))
    if ch: print(f"   chaos A {ch[0][0]:.2f}-{ch[-1][0]:.2f}; nu {min(t[2] for t in ch):.2f}-{max(t[2] for t in ch):.2f}; MLE max {max(t[3] for t in ch):.3f}; x range [{min(t[4] for t in ch):.2f},{max(t[5] for t in ch):.2f}]")
print("A grid:", A_[0], "..", A_[-1], "step", A_[1]-A_[0])
