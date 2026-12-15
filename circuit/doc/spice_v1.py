"""ngspice transient of the v1 netlist (R=100k, C=47n, real BOM values, behavioral op-amps, 1N4148, mux R_on).
Writes site/fig-waveform.png and site/spice.json. Run with the backprop venv python from circuit/doc/."""
import os, sys, json, numpy as np
sys.path.insert(0, '../spice'); import ngs
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
INK, MUTE, GRID, COP, TEAL = '#1a1a1a', '#6b6b6b', '#e4e4e4', '#c0612b', '#0d7680'
def oa(n, p, m, o):   # gain 1e5, GBW 3 MHz single pole, output clamp ~ rails (+4.9 / -3.8 V)
    return f"""B{n} {o}i 0 V=0.55+4.35*tanh((1e5*(V({p})-V({m}))-0.55)/4.35)
R{n}o {o}i {o}x 1k
C{n}o {o}x 0 {1/(2*np.pi*1e3*3e6/1e5):.4e}
E{n}b {o} 0 {o}x 0 1"""
def net(RA, ron=70):
    return f"""* jerk v1
.model D1N4148 D(IS=2.52n RS=0.568 N=1.752 CJO=4p TT=20n)
VR vr 0 2.5
{oa('1','0','n1','z')}
C1 n1 z 47n
RA z n1 {RA+ron}
RY yp n1 {100e3+ron}
RX x n1 {100e3+ron}
RH hw n1 {49.9e3+ron}
RREF vr n1 249k
{oa('2','0','n2','ym')}
R2 z n2 100k
C2 n2 ym 47n
{oa('3','0','n3','x')}
R3 ym n3 100k
C3 n3 x 47n
{oa('4','0','n4','yp')}
R4a ym n4 10k
R4b n4 yp 10k
{oa('5','0','n5','o5')}
R5i x n5 10k
R5f n5 hw 10k
D5a o5 n5 D1N4148
D5b hw o5 D1N4148
IKICK n1 0 PULSE(0 1u 0 1u 1u 200u 1)
.options method=gear reltol=1e-5 abstol=1e-12
.tran 10u 14 0 10u uic"""
RSEL = [165.1e3, 175e3, 171.5e3, 168.1e3, 160e3, 154.9e3, 162e3, 120e3]
CACHE = 'spice_v1_ch3.npz'          # waveform cache (gitignored); delete or pass --sim to re-simulate
if '--sim' in sys.argv or not os.path.exists(CACHE):
    res = {}
    for ch in (1, 3, 7):
        v = ngs.run(net(RSEL[ch]), ['time', 'x', 'ym', 'z', 'hw'])
        t = v['time']; m = t > 4.0
        x, ym, z = v['x'][m], v['ym'][m], v['z'][m]; tt = t[m]
        i = np.where((x[1:-1] > x[:-2]) & (x[1:-1] >= x[2:]))[0] + 1
        res[ch] = dict(x=[float(x.min()), float(x.max())], ym=[float(ym.min()), float(ym.max())], z=[float(z.min()), float(z.max())],
                       peak_spacing_ms=float(np.median(np.diff(tt[i])) * 1e3), distinct_peaks=int(len(np.unique(np.round(x[i][x[i] > -0.5], 2)))), n_peaks=int(len(i)))
        print(ch, res[ch], flush=True)
        if ch == 3: np.savez(CACHE, tt=tt, x=x, ym=ym, z=z)
    json.dump(res, open('site/spice.json', 'w'), indent=1)
d = np.load(CACHE); tt, x = d['tt'], d['x']

# ---- figure: ONE signal (X), two views: vs time, and vs its own past (delay embedding) ----
dt = np.median(np.diff(tt)); ts = np.arange(tt[0], tt[-1], 1e-4)          # resample to a uniform 0.1 ms grid
xs = np.interp(ts, tt, x)
TAU = 7e-3                                                                   # ~ quarter of the 27 ms spiral period
k = int(round(TAU / 1e-4))
W0, W1 = 6.0, 6.4                                                            # the highlighted 400 ms window
fig = plt.figure(figsize=(12, 4.8)); gs = fig.add_gridspec(1, 2, width_ratios=[1.75, 1], wspace=0.2)
a = fig.add_subplot(gs[0]); w = (ts > W0) & (ts < W1)
a.plot((ts[w] - W0) * 1e3, xs[w], color=COP, lw=1.5)
a.axhline(-1.004, color=MUTE, lw=0.9, ls='--')
a.text(398, -0.9, 'unstable fixed point, −1 V', color=MUTE, fontsize=10, ha='right', bbox=dict(fc='white', ec='none', alpha=0.9, pad=1.5), zorder=4)
a.set_xlabel('time (ms)'); a.set_ylabel('X (volts)'); a.set_ylim(-2.8, 1.8)
a.set_title('What the board records: one voltage, X, vs time', loc='left', fontsize=12.5, color=INK)
b = fig.add_subplot(gs[1]); m = ts > 4.0 + TAU
b.plot(xs[m][k:], xs[m][:-k], color='#b9b9b9', lw=0.35)                      # whole record, grey
wk = w.copy(); wk[:k] = False
b.plot(xs[wk], xs[np.nonzero(wk)[0] - k], color=COP, lw=1.1)                  # the 400 ms window, copper
b.plot([-1.004], [-1.004], 'o', ms=8, mfc='white', mec=INK, mew=2, zorder=5)
b.annotate('unstable fixed point', (-1.004, -1.004), (-2.55, 0.9), color=INK, fontsize=10, arrowprops=dict(arrowstyle='-', color=INK, lw=0.9))
b.set_xlabel('X now (V)'); b.set_ylabel('X 7 ms earlier (V)'); b.set_aspect('equal', adjustable='datalim')
b.set_title('Same signal, plotted against its own past', loc='left', fontsize=12.5, color=INK)
for ax in (a, b):
    ax.grid(color=GRID); [ax.spines[s].set_visible(False) for s in ('top', 'right')]
fig.savefig('site/fig-waveform.png', dpi=150, bbox_inches='tight', facecolor='white')
print('wrote site/fig-waveform.png')
