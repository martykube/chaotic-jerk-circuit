"""Design analysis for the v1 jerk board (R = 100k, C = 47n, real BOM values).

Component-level model (ideal op-amps with input offsets, ideal precision rectifier):
  C1 dZ/dt  = -[ (Z-v1)/RA + (YP-v1)/R1e + (X-v1)/R2e + (HW-v1)/R3e + (VREF-v1)/R4 ]
  C2 dYM/dt = -(Z-v2)/R5          C3 dX/dt = -(YM-v3)/R6
  YP = -(R8/R7) YM ,  HW = -(R10/R9) max(X,0)
  R1e,R2e,R3e include the CAL switch (74HC4053) on-resistance; RA = RA_sel + 4051 R_on.
Outputs (to site/): JSON of numbers + PNG figures.
Run:  /data/marty/backprop-1993/.venv/bin/python analysis.py
"""
import json, sys, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

OUT = 'site/'
INK, MUTE, GRID = '#1a1a1a', '#6b6b6b', '#e4e4e4'
COP, TEAL, MASK, RED = '#c0612b', '#0d7680', '#1f5a3a', '#c8102e'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'axes.edgecolor': MUTE, 'axes.labelcolor': INK,
                     'xtick.color': MUTE, 'ytick.color': MUTE, 'axes.grid': True, 'grid.color': GRID, 'axes.spines.top': False,
                     'axes.spines.right': False, 'figure.dpi': 150, 'savefig.bbox': 'tight', 'savefig.facecolor': 'white'})
rng = np.random.default_rng(1)

RSEL = [165.1e3, 175e3, 171.5e3, 168.1e3, 160e3, 154.9e3, 162e3, 120e3]   # RA0..RA7 (series pairs summed)
NOM = dict(R1=100e3, R2=100e3, R3=49.9e3, R4=249e3, R5=100e3, R6=100e3, R7=10e3, R8=10e3, R9=10e3, R10=10e3,
           C1=47e-9, C2=47e-9, C3=47e-9, VREF=2.5, Ron51=70.0, Ron53=70.0, v1=0.0, v2=0.0, v3=0.0)
TAU0 = 100e3 * 47e-9   # 4.70 ms, the time unit

def coeffs(p, rsel):
    """Linear-PWL coefficients of the full model, time in units of TAU0, voltages in volts."""
    RA = rsel + p['Ron51']; R1e, R2e, R3e = (p[k] + p['Ron53'] for k in ('R1', 'R2', 'R3'))
    g = TAU0 / p['C1']
    return dict(kX=TAU0 / (p['R6'] * p['C3']), kY=TAU0 / (p['R5'] * p['C2']),
                kA=g / RA, k1=g * (p['R8'] / p['R7']) / R1e, k2=g / R2e, k3=g * (p['R10'] / p['R9']) / R3e,
                k0=g * p['VREF'] / p['R4'])

def jac(c, side):
    # state (X, YM, Z):  X' = -kX YM ; YM' = -kY Z ; Z' = -kA Z + k1 YM - k2 X + k3 max(X,0) - k0
    return np.array([[0, -c['kX'], 0], [0, 0, -c['kY']], [-c['k2'] + (c['k3'] if side > 0 else 0), c['k1'], -c['kA']]])

def eigs(c, side=-1):
    e = np.linalg.eigvals(jac(c, side)); lr = e[np.abs(e.imag) < 1e-9].real; lc = e[e.imag > 1e-9]
    return lr[0], lc[0]

def fixed_point(p, rsel):
    c = coeffs(p, rsel)   # with offsets: Z* = v2, YM* = v3; solve Z' = 0 for X on the negative branch
    g = TAU0 / p['C1']; RA = rsel + p['Ron51']; R1e, R2e, R3e = (p[k] + p['Ron53'] for k in ('R1', 'R2', 'R3'))
    v1, v2, v3 = p['v1'], p['v2'], p['v3']; YP = -(p['R8'] / p['R7']) * v3
    rhs = (v2 - v1) / RA + (YP - v1) / R1e + (-v1) / R3e + (p['VREF'] - v1) / p['R4']   # HW = 0 for X < 0
    return v1 - rhs * R2e

res = {'tau0_ms': TAU0 * 1e3, 'settings': []}
for i, rs in enumerate(RSEL):
    c = coeffs(NOM, rs); lr, lc = eigs(c, -1); lrp, lcp = eigs(c, +1)
    res['settings'].append(dict(ch=i, RA=rs, A=c['kA'], lam_r=lr, re=lc.real, im=lc.imag, nu=lc.real / abs(lr),
                                f_hz=lc.imag / (2 * np.pi * TAU0), growth_per_s=lc.real / TAU0, xstar=fixed_point(NOM, rs),
                                plus_real=lrp, plus_c=[lcp.real, lcp.imag]))
    print(f"ch{i}: A={c['kA']:.4f} lam_r={lr:+.4f} lam_c={lc.real:+.4f}±{lc.imag:.4f}j nu={lc.real/abs(lr):.3f} "
          f"f={lc.imag/(2*np.pi*TAU0):.1f} Hz x*={fixed_point(NOM, rs):+.4f} V")

# ---------------- 1. sensitivity (normalized: % change in eigenvalue per +1 % change in the part) ----------------
SENS_PARTS = ['C1', 'C2', 'C3', 'RA', 'R1', 'R2', 'R3', 'R5', 'R6', 'R7', 'R8', 'R9', 'R10', 'R4', 'VREF']
def eig_vec(p, rs):
    lr, lc = eigs(coeffs(p, rs)); return np.array([lr, lc.real, lc.imag])
ch = 3; rs0 = RSEL[ch]; base = eig_vec(NOM, rs0); sens = {}
for k in SENS_PARTS:
    p = dict(NOM); rs = rs0
    if k == 'RA': rs = rs0 * 1.01
    else: p[k] = NOM[k] * 1.01
    sens[k] = list((eig_vec(p, rs) - base) / np.abs(base) * 100)
res['sens_channel'] = ch; res['sens'] = sens
fig, axs = plt.subplots(1, 3, figsize=(12, 5.2), sharey=True)
order = sorted(SENS_PARTS, key=lambda k: -max(abs(v) for v in sens[k]))
names = {'lam_r': 'Real eigenvalue λr\n(stable direction)', 're': 'Re λc\n(spiral-out growth rate)', 'im': 'Im λc\n(rotation frequency)'}
for j, (ax, key) in enumerate(zip(axs, names)):
    v = [sens[k][j] for k in order]
    ax.barh(range(len(order)), v, color=[COP if x > 0 else TEAL for x in v], height=0.62)
    ax.axvline(0, color=INK, lw=0.8); ax.set_title(names[key], fontsize=11.5, color=INK, loc='left')
    ax.set_xlabel('% change per +1 % in the part'); ax.grid(axis='y', visible=False)
    lim = max(abs(np.array(v))) * 1.35 + 0.05; ax.set_xlim(-lim, lim)
    for y, x in enumerate(v):
        if abs(x) > 0.004: ax.text(x + (0.02 * lim if x > 0 else -0.02 * lim), y, f'{x:+.2f}', va='center', ha='left' if x > 0 else 'right', fontsize=9, color=INK)
axs[0].set_yticks(range(len(order))); axs[0].set_yticklabels(order); axs[0].invert_yaxis()
fig.suptitle(f'Eigenvalue sensitivity at the saddle focus x* ≈ −1 V (mux channel {ch}, A = {res["settings"][ch]["A"]:.3f})', x=0.01, ha='left', fontsize=13, color=INK)
fig.tight_layout(); fig.savefig(OUT + 'fig-sensitivity.png'); plt.close(fig)

# ---------------- 2. Monte Carlo truth interval: datasheet tolerances vs after RC calibration ----------------
def draw(n, cal=False):
    ps = []
    for _ in range(n):
        p = dict(NOM)
        for k in ('R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9', 'R10'): p[k] *= 1 + 0.001 * rng.uniform(-1, 1)
        for k in ('C1', 'C2', 'C3'): p[k] *= 1 + (0.002 if cal else 0.01) * rng.uniform(-1, 1)
        p['VREF'] *= 1 + 0.001 * rng.uniform(-1, 1)
        p['Ron51'] = rng.uniform(40, 110); p['Ron53'] = rng.uniform(40, 110)
        for k in ('v1', 'v2', 'v3'): p[k] = rng.normal(0, 0.6e-3)
        ps.append(p)
    return ps
mc = {}
for label, cal in (('datasheet', False), ('calibrated', True)):
    ps = draw(4000, cal); out = []
    for i, rs in enumerate(RSEL):
        E = np.array([eig_vec(p, rs) for p in ps]); X = np.array([fixed_point(p, rs) for p in ps])
        out.append(dict(lam_r=list(np.percentile(E[:, 0], [2.5, 50, 97.5])), re=list(np.percentile(E[:, 1], [2.5, 50, 97.5])),
                        im=list(np.percentile(E[:, 2], [2.5, 50, 97.5])), x=list(np.percentile(X, [2.5, 50, 97.5])),
                        rel95=[float((np.percentile(E[:, j], 97.5) - np.percentile(E[:, j], 2.5)) / 2 / abs(np.median(E[:, j])) * 100) for j in range(3)]))
    mc[label] = out
res['mc'] = mc
fig, ax = plt.subplots(figsize=(12, 4.6))
w = 0.38; xs = np.arange(8)
labels = ['λr', 'Re λc', 'Im λc']
for q in range(3):
    for j, (lab, col) in enumerate((('datasheet', '#e8c3a8'), ('calibrated', COP))):
        v = [mc[lab][i]['rel95'][q] for i in range(8)]
        ax.bar(xs * 3.2 + q * 0.95 + (j - 0.5) * w, v, width=w, color=col, label=(f'1 % caps, datasheet' if j == 0 else 'RC measured to 0.2 % (CAL mode)') if q == 0 else None)
    for i in range(8): ax.text(i * 3.2 + q * 0.95, -0.35, labels[q], ha='center', va='top', fontsize=8.5, color=MUTE)
ax.set_xticks(xs * 3.2 + 0.95); ax.set_xticklabels([f'ch {i}\nA={s["A"]:.3f}' for i, s in enumerate(res['settings'])], fontsize=9.5)
ax.tick_params(axis='x', pad=24); ax.set_ylabel('95 % truth half-width (%)'); ax.grid(axis='x', visible=False)
ax.legend(frameon=False, loc='upper left'); ax.set_ylim(0, None)
ax.set_title('How well the true eigenvalues are known, per mux channel (4000-board Monte Carlo)', loc='left', fontsize=13, color=INK)
fig.tight_layout(); fig.savefig(OUT + 'fig-truth.png'); plt.close(fig)

# ---------------- 3. chaos map: bifurcation diagram vs A + per-channel Monte Carlo (chaotic / periodic / diverges) ----------------
def simulate(K, T_tr=1500.0, T=3000.0, h=0.02, peaks=False):
    """K: dict of coefficient arrays (n,). Returns MLE (1/tau0), diverged mask, and optional peak list."""
    n = K['kA'].size; u = np.zeros((3, n)); u[0] = -1.0 + 0.05; v = np.zeros((3, n)); v[0] = 1.0
    off = K.get('off', np.zeros((3, n)))
    def F(u):
        X, YM, Z = u
        return np.array([-K['kX'] * (YM - off[2]), -K['kY'] * (Z - off[1]),
                         -K['kA'] * Z + K['k1'] * YM - K['k2'] * X + K['k3'] * np.maximum(X, 0) - K['k0'] + off[0]])
    def Jv(u, v):
        s = (u[0] > 0).astype(float)
        return np.array([-K['kX'] * v[1], -K['kY'] * v[2], -K['kA'] * v[2] + K['k1'] * v[1] + (-K['k2'] + K['k3'] * s) * v[0]])
    S = np.zeros(n); dead = np.zeros(n, bool); pk = [[] for _ in range(n)] if peaks else None
    N_tr, N = int(T_tr / h), int(T / h); prev2 = prev1 = None
    for k in range(N_tr + N):
        k1 = F(u); l1 = Jv(u, v); k2 = F(u + h / 2 * k1); l2 = Jv(u + h / 2 * k1, v + h / 2 * l1)
        k3 = F(u + h / 2 * k2); l3 = Jv(u + h / 2 * k2, v + h / 2 * l2); k4 = F(u + h * k3); l4 = Jv(u + h * k3, v + h * l3)
        u = u + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4); v = v + h / 6 * (l1 + 2 * l2 + 2 * l3 + l4)
        bad = ~np.isfinite(u).all(0) | (np.abs(u).max(0) > 20); dead |= bad; u[:, bad] = 0.0; v[:, bad] = 1.0
        if k % 50 == 0:
            nv = np.linalg.norm(v, axis=0); S += np.log(nv) if k >= N_tr else 0; v = v / nv
        if peaks and k >= N_tr:
            x = u[0]
            if prev2 is not None:
                m = (prev1 > prev2) & (prev1 >= x) & ~dead
                for j in np.where(m)[0]: pk[j].append(prev1[j])
            prev2, prev1 = prev1, x.copy()
    return S / T, dead, pk

def kdict(plist, rsel_list):
    cs = [coeffs(p, r) for p, r in zip(plist, rsel_list)]
    K = {k: np.array([c[k] for c in cs]) for k in cs[0]}
    # input offsets: each (V - v)/R term leaves a constant g*v*sum(1/R) on the Z integrator; X, YM integrators see -v3, -v2
    K['off'] = np.array([[(TAU0 / p['C1']) * p['v1'] * (1 / (r + p['Ron51']) + 1 / (p['R1'] + p['Ron53']) + 1 / (p['R2'] + p['Ron53'])
                           + 1 / (p['R3'] + p['Ron53']) + 1 / p['R4']) for p, r in zip(plist, rsel_list)],
                         [p['v2'] for p in plist], [p['v3'] for p in plist]])
    return K

print('bifurcation diagram ...', flush=True)
Agrid = np.linspace(0.54, 0.86, 321)
K = {k: np.full(Agrid.size, v) for k, v in coeffs(NOM, 1e5).items()}; K['kA'] = Agrid.copy()
mle_g, dead_g, pk_g = simulate(K, T=2500.0, peaks=True)
print('per-channel Monte Carlo ...', flush=True)
NB = 150; ps = draw(NB, cal=False)
K2 = kdict([p for _ in RSEL for p in ps], [r for r in RSEL for _ in ps])
mle_mc, dead_mc, _ = simulate(K2)
mle_mc = mle_mc.reshape(8, NB); dead_mc = dead_mc.reshape(8, NB)
CHAOS = 0.004
frac = []
for i in range(8):
    d = dead_mc[i]; c = (~d) & (mle_mc[i] > CHAOS); frac.append(dict(chaotic=int(c.sum()), periodic=int(((~d) & ~c).sum()), diverged=int(d.sum())))
    print(f"ch{i} A={res['settings'][i]['A']:.3f}: {frac[-1]}")
res['chaos_mc'] = dict(boards=NB, threshold=CHAOS, per_channel=frac)
res['bif_chaotic_A'] = [float(a) for a, m, d in zip(Agrid, mle_g, dead_g) if m > CHAOS and not d]
res['bif_diverged_below'] = float(Agrid[~dead_g].min())

fig = plt.figure(figsize=(12, 6.4)); gs = fig.add_gridspec(2, 1, height_ratios=[3.2, 1.1], hspace=0.08)
ax = fig.add_subplot(gs[0]); ax2 = fig.add_subplot(gs[1], sharex=ax)
for a, p, d in zip(Agrid, pk_g, dead_g):
    if not d and p: pp = np.array(p[-400:]); ax.plot(np.full(pp.size, a), pp, ',', color=INK, alpha=0.55, rasterized=True)
ax.axvspan(0.5, Agrid[~dead_g].min(), color='#f3d5d5', lw=0); ax.text(Agrid[~dead_g].min() - 0.002, 1.6, 'orbit escapes', ha='right', color=RED, fontsize=10)
for s in res['settings']:
    ax.axvline(s['A'], color=COP, lw=1.1, alpha=0.9); ax.text(s['A'], 1.72, f"ch{s['ch']}", ha='center', color=COP, fontsize=9.5)
ax.set_ylabel('successive maxima of x (V)'); ax.set_ylim(-0.6, 1.85); ax.set_xlim(0.535, 0.865)
ax.set_title('Where each mux channel lands: bifurcation diagram of the ideal circuit', loc='left', fontsize=13, color=INK)
plt.setp(ax.get_xticklabels(), visible=False)
ax2.plot(Agrid[~dead_g], mle_g[~dead_g], color=TEAL, lw=1.4); ax2.axhline(0, color=MUTE, lw=0.8)
ax2.set_ylabel('largest Lyapunov\nexponent (1/τ)'); ax2.set_xlabel('A = R / R_A  (mux channel sets R_A)')
for s in res['settings']: ax2.axvline(s['A'], color=COP, lw=1.1, alpha=0.9)
fig.savefig(OUT + 'fig-bifurcation.png'); plt.close(fig)

fig, ax = plt.subplots(figsize=(12, 3.2))
for i, f in enumerate(frac):
    l = 0
    for key, col in (('chaotic', COP), ('periodic', TEAL), ('diverged', RED)):
        ax.barh(i, f[key], left=l, color=col, height=0.66, label=key if i == 0 else None)
        if f[key] >= 12: ax.text(l + f[key] / 2, i, str(f[key]), ha='center', va='center', color='white', fontsize=9)
        l += f[key]
ax.set_yticks(range(8)); ax.set_yticklabels([f"ch{s['ch']}  A={s['A']:.3f}" for s in res['settings']]); ax.invert_yaxis()
ax.set_xlim(0, NB); ax.set_xlabel(f'boards out of {NB} (random parts within tolerance)'); ax.grid(axis='y', visible=False)
ax.legend(frameon=False, ncol=3, loc='lower right', bbox_to_anchor=(1, 1.0))
ax.set_title('Same channel, different boards: what tolerance does to the attractor', loc='left', fontsize=13, color=INK, pad=22)
fig.tight_layout(); fig.savefig(OUT + 'fig-chaos-mc.png'); plt.close(fig)

json.dump(res, open(OUT + 'analysis.json', 'w'), indent=1, default=float)
print('done')
