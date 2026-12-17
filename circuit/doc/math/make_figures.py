#!/usr/bin/env python3
"""Figures for MATH.md: the ideal jerk equation at channel 0 (A = 0.605). Needs numpy, scipy, matplotlib.
  python3 circuit/doc/math/make_figures.py      -> circuit/doc/math/*.png"""
import os, json
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp

HERE = os.path.dirname(os.path.abspath(__file__))
A, TAU = 0.605, 4.7e-3
INK, GREY, BLUE, RED, GOLD = '#22252b', '#a9adb5', '#2a5bd7', '#d1495b', '#c98a00'
plt.rcParams.update({'figure.dpi': 120, 'axes.spines.top': False, 'axes.spines.right': False, 'font.size': 10.5,
                     'axes.edgecolor': '#8a8f99', 'axes.labelcolor': INK, 'xtick.color': '#555', 'ytick.color': '#555'})


def f(t, u, A=A):
    x, y, z = u; return [y, z, -A * z - y + abs(x) - 1]


def J(s, A=A):
    return np.array([[0, 1, 0], [0, 0, 1], [s, -1, -A]], float)


def run(u0, T, n=None, A=A):
    t = np.linspace(0, T, n or int(T * 40))
    return t, solve_ivp(f, (0, T), u0, t_eval=t, args=(A,), rtol=1e-10, atol=1e-12).y.T


# the attractor, after a transient
_, W = run([-0.5, 0.1, 0.3], 400); att = W[len(W) // 4:]
XS = np.array([-1., 0, 0]); lam, V = np.linalg.eig(J(-1)); r = np.argmin(abs(lam.imag)); c = np.argmax(lam.imag)
vs = np.real(V[:, r]); vs /= np.linalg.norm(vs); vc = V[:, c]; e1, e2 = np.real(vc), np.imag(vc)

# ---------- 1. state space: fixed points, the inbound direction, the outward spiral ----------
fig = plt.figure(figsize=(7.4, 5.6)); ax = fig.add_subplot(projection='3d')
ax.plot(*att[::2].T, color=GREY, lw=0.4, alpha=0.7, label='chaotic attractor')
for sgn in (1, -1):                                                # the inbound direction: start on it, slide into x*
    _, P = run(XS + sgn * 1.4 * vs, 6); ax.plot(*P.T, color=BLUE, lw=2.2, label='inbound (stable) direction, $\\lambda_r$' if sgn == 1 else None)
    ax.quiver(*(XS + sgn * 1.4 * vs), *(-sgn * 0.45 * vs), color=BLUE, arrow_length_ratio=0.45, lw=2)
u0 = XS + 0.02 * e1 / np.linalg.norm(e1); t, P = run(u0, 60)        # start just off x* in the spiral plane
P = P[:np.argmax(P[:, 0] > 0)] if (P[:, 0] > 0).any() else P          # until x reaches the |x| corner
ax.plot(*P.T, color=RED, lw=1.4, label='spiral out, $\\lambda_c$')
ax.scatter(*XS, s=70, color=INK, depthshade=False, zorder=5); ax.text(-1.05, 0, 0.32, '$x^* = -1$\nsaddle focus', fontsize=9.5, color=INK)
ax.scatter(1, 0, 0, s=70, facecolor='white', edgecolor=INK, depthshade=False); ax.text(1.05, 0, 0.25, '$x^* = +1$', fontsize=9.5, color=INK)
ax.set(xlabel='x  (V)', ylabel="y = x'", zlabel="z = x''"); ax.view_init(22, -62)
ax.legend(loc='upper left', fontsize=9, frameon=False); ax.set_title('State space near the fixed points (A = 0.605)', loc='left', fontsize=11.5, color=INK)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'state-space.png'), bbox_inches='tight'); plt.close(fig)

# ---------- 2. the complex plane, all eight settings ----------
S = sorted(json.load(open(os.path.join(HERE, '..', 'site', 'analysis.json')))['settings'], key=lambda q: q['A'])
fig, ax = plt.subplots(figsize=(7.4, 4.4))
ax.axvspan(0, 1.0, color=RED, alpha=0.06); ax.axvline(0, color='#8a8f99', lw=1)
ax.text(0.97, 1.33, 'grows', color=RED, ha='right', fontsize=9.5); ax.text(-0.97, 1.33, 'dies away', color=BLUE, fontsize=9.5)
for s, mk, lab, col in ((-1, 'o', '$x^* = -1$  (the attractor winds around it)', INK), (1, 's', '$x^* = +1$', '#7a7f89')):
    E = np.array([np.sort_complex(np.roots([1, q['A'], 1, -s])) for q in S])
    for k in range(3): ax.plot(E[:, k].real, E[:, k].imag, '-', color=col, lw=0.8, alpha=0.6)
    ax.plot(E.real.ravel(), E.imag.ravel(), mk, ms=5, mfc=col if s < 0 else 'white', mec=col, label=lab, ls='none')
e0 = np.roots([1, A, 1, 1])
for v in e0:
    if v.imag >= 0: ax.annotate(f'{v.real:.3f}{v.imag:+.3f}i' if abs(v.imag) > 1e-9 else f'{v.real:.3f}', (v.real, v.imag), (8, 6 if v.imag else -14), textcoords='offset points', fontsize=9, color=INK)
ax.set(xlabel='Re $\\lambda$  (per $\\tau$ = 4.7 ms)', ylabel='Im $\\lambda$', xlim=(-1.0, 1.0), ylim=(-1.4, 1.4))
ax.legend(loc='lower left', fontsize=9, frameon=False)
ax.set_title('Eigenvalues for the eight A settings (lines join A = 0.571 to 0.833; labels: A = 0.605)', loc='left', fontsize=11, color=INK)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'complex-plane.png'), bbox_inches='tight'); plt.close(fig)

# ---------- 3. time series: the chaotic signal, and the linear prediction near x* ----------
fig, ax = plt.subplots(2, 1, figsize=(7.4, 5.8), gridspec_kw=dict(height_ratios=[1, 1.15]))
t, P = run(att[0], 60, 3000); ms = t * TAU * 1e3
ax[0].plot(ms, P[:, 0], color=INK, lw=0.9); ax[0].axhline(-1, color=BLUE, ls='--', lw=1); ax[0].axhline(1, color='#7a7f89', ls=':', lw=1)
ax[0].text(ms[0], -0.95, '$x^* = -1$', va='bottom', ha='left', color=BLUE, fontsize=9); ax[0].set(ylabel='x  (V)')
ax[0].set_title('The recorded signal: chaotic, and it never sits at $x^*$', loc='left', fontsize=11, color=INK)
eps = 0.02; u0 = XS + eps * (e1 / np.linalg.norm(e1)) + 0.3 * vs; T = 60; t, P = run(u0, T, 2000); ms = t * TAU * 1e3
coef = np.linalg.solve(V, u0 - XS); lin = np.array([XS + np.real(V @ (coef * np.exp(lam * q))) for q in t])
cross = np.argmax(P[:, 0] > 0) if (P[:, 0] > 0).any() else len(t)
ax[1].plot(ms, P[:, 0] + 1, color=INK, lw=1.6, label='full equation')
ax[1].plot(ms[:cross], lin[:cross, 0] + 1, '--', color=RED, lw=1.4, label='linear prediction $\\sum_k c_k\\, v_k\\, e^{\\lambda_k t}$')
a0 = 2 * abs(coef[c] * V[0, c])                                    # size of the spiral part of x at t = 0
ax[1].plot(ms, a0 * np.exp(lam[c].real * t), ':', color=GOLD, lw=1.2, label=f'envelope $e^{{{lam[c].real:.3f}\\,t/\\tau}}$')
ax[1].plot(ms, -a0 * np.exp(lam[c].real * t), ':', color=GOLD, lw=1.2)
if cross < len(t): ax[1].axvline(ms[cross], color='#8a8f99', lw=0.8); ax[1].text(ms[cross], 0.85, ' x crosses 0:\n the |x| corner', fontsize=8.5, color='#555', va='top')
ax[1].set(xlabel='time (ms)', ylabel='$x - x^*$  (V)', ylim=(-1.3, 1.3)); ax[1].legend(loc='lower left', fontsize=8.5, frameon=False)
ax[1].set_title(f'Started just off $x^*$: spirals out {np.exp(2*np.pi*lam[c].real/lam[c].imag):.2f}x per turn, one turn = {2*np.pi/lam[c].imag*TAU*1e3:.1f} ms', loc='left', fontsize=11, color=INK)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'time-series.png'), bbox_inches='tight'); plt.close(fig)
print('wrote state-space.png, complex-plane.png, time-series.png')
