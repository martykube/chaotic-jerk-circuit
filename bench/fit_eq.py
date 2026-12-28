"""Jerk board: ADC offset correction, and the circuit equation fitted from the board's own recordings.

Offset (PROTOCOL.md rule 1): every calibration record starts with RST on, which shorts the integrator capacitors, so
X, YM and Z are at 0 V. Whatever the ADC reads there is the channel offset (about -47 mV on rev 1). Subtract the
session's mean before any method sees the data.

Equation fit (PROTOCOL.md section 6): the design says
    dx/dt = y / tau3,   dy/dt = z / tau2,   dz/dt = (-A z - y + |x| - V0) / tau1,     y = -YM.
From offset-corrected records: smooth with a Savitzky-Golay filter, take derivatives, and fit by least squares
    dz/dt = a z + b y + c max(x - d, 0) + e min(x - d, 0) + f
(samples with X above --xmin, below which the bottom-of-X effect lives). With b = -1/tau1 every coefficient is
reported relative to 1/tau1, so tau1 cancels: A = -a/|b|, |x| halves = c/|b| and -e/|b|, V0 = -f/|b|.
Ideal: the table A, 1, 1, 1.004 V, and d = 0.
The bend d is found by a grid search; with offsets corrected it should come out near 0.

Usage:
    python3 bench/fit_eq.py offsets data/bench/board6            # per-session offsets from the cal records
    python3 bench/fit_eq.py fit data/bench/board6 [--sel 4] [--raw]   # fit every run (offset-corrected unless --raw)
"""
import argparse, glob, json, os, sys
import numpy as np
from scipy.signal import savgol_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jerkproto import codes_to_volts

A_NOMINAL = {0: 0.605, 1: 0.571, 2: 0.583, 3: 0.595, 4: 0.625, 5: 0.645, 6: 0.617, 7: 0.833}
V0_NOMINAL = 1.004


def load(path):
    d = np.load(path)
    meta = json.loads(str(d['meta']))
    return np.asarray(codes_to_volts(d['codes']), float), d['have'], d['events'], meta


def rst_offset(path):
    """Per-channel mean (V) of the RST-on segment at the start of one cal record: frames 50 to the RST release - 20."""
    v, have, ev, meta = load(path)
    if meta.get('kind') != 'cal' or len(ev) < 2:
        return None
    release = int(ev[1]['frame'])
    seg = slice(50, release - 20)
    if release - 70 < 100 or not have[seg].all():
        return None
    return v[seg].mean(0)


def session_offsets(board_dir):
    """Group cal records into sessions (records less than 30 min apart) and average each group's RST offsets.
    Returns [(first_start, last_start, offset[3], n_records)] in time order."""
    recs = []
    for p in sorted(glob.glob(os.path.join(board_dir, '*-cal-*.npz'))):
        o = rst_offset(p)
        if o is not None:
            recs.append((os.path.basename(p)[:15], o))
    groups = []
    for name, o in recs:
        t = np.datetime64(f'{name[:4]}-{name[4:6]}-{name[6:8]}T{name[9:11]}:{name[11:13]}:{name[13:15]}')
        if groups and t - groups[-1]['t1'] < np.timedelta64(30, 'm'):
            groups[-1]['o'].append(o); groups[-1]['t1'] = t
        else:
            groups.append(dict(t0=t, t1=t, o=[o]))
    return [(g['t0'], g['t1'], np.mean(g['o'], 0), len(g['o'])) for g in groups]


def offset_for(path, sessions):
    """The offset of the latest session that started at or before this record (the session's own calibration)."""
    name = os.path.basename(path)[:15]
    t = np.datetime64(f'{name[:4]}-{name[4:6]}-{name[6:8]}T{name[9:11]}:{name[11:13]}:{name[13:15]}')
    best = None
    for t0, t1, o, n in sessions:
        if t0 <= t + np.timedelta64(1, 'm'):
            best = o
    return best


def derivatives(v, fs, window_s=0.0006):
    w = max(int(fs * window_s) | 1, 7)
    s = savgol_filter(v, w, 3, axis=0)
    ds = savgol_filter(v, w, 3, deriv=1, delta=1 / fs, axis=0)
    keep = np.ones(len(v), bool); keep[:w] = keep[-w:] = False
    return s, ds, keep


def fit_z(s, ds, mask, bend=0.0):
    x, ym, z = s.T
    y = -ym
    M = np.c_[z, y, np.maximum(x - bend, 0), np.minimum(x - bend, 0), np.ones_like(x)][mask]
    c, *_ = np.linalg.lstsq(M, ds[mask, 2], rcond=None)
    r = ds[mask, 2] - M @ c
    b = -c[1]                                   # the y term is -y/tau1, so b = 1/tau1
    return dict(A=c[0] / -b, k_pos=c[2] / b, k_neg=-c[3] / b, V0=-c[4] / b, rate1=b,
                unexplained=r.var() / ds[mask, 2].var())


def fit_record(v, fs, xmin=-2.1, bends=np.arange(-0.15, 0.1501, 0.005)):
    s, ds, keep = derivatives(v, fs)
    mask = keep & (s[:, 0] > xmin)
    fits = [fit_z(s, ds, mask, b) for b in bends]
    i = int(np.argmin([f['unexplained'] for f in fits]))
    out = dict(fits[i], bend=float(bends[i]))
    x, ym, z = s[mask].T
    out['rate3'] = np.linalg.lstsq(np.c_[-ym, np.ones_like(ym)], ds[mask, 0], rcond=None)[0][0]    # dx/dt = y/tau3
    out['rate2'] = np.linalg.lstsq(np.c_[z, np.ones_like(z)], -ds[mask, 1], rcond=None)[0][0]       # dy/dt = z/tau2
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('what', choices=['offsets', 'fit'])
    ap.add_argument('board_dir')
    ap.add_argument('--sel', type=int, help='only this mux setting')
    ap.add_argument('--raw', action='store_true', help='fit without the offset correction')
    ap.add_argument('--xmin', type=float, default=-2.1)
    a = ap.parse_args()
    sessions = session_offsets(a.board_dir)
    if a.what == 'offsets':
        for t0, t1, o, n in sessions:
            print(f'{t0} .. {t1}  {n:2d} cal records  offset X {o[0]*1e3:+.1f}  YM {o[1]*1e3:+.1f}  Z {o[2]*1e3:+.1f} mV')
        return
    pat = f'*-run-sel{a.sel}-*.npz' if a.sel is not None else '*-run-sel*.npz'
    print('record                             A nom  A fit   |x|+   |x|-   V0     bend V   1/tau1 1/tau2 1/tau3  unexpl.')
    for p in sorted(glob.glob(os.path.join(a.board_dir, pat))):
        v, have, ev, meta = load(p)
        if not have.all():
            print(f'{os.path.basename(p)}: {int((~have).sum())} missing frames, skipped'); continue
        if not a.raw:
            o = offset_for(p, sessions)
            if o is None:
                print(f'{os.path.basename(p)}: no calibration before it, skipped (use --raw)'); continue
            v = v - o
        v = v[int(meta.get('discard_s', 2.0) * meta['fs']):]
        f = fit_record(v, meta['fs'], a.xmin)
        sel = meta.get('sel')
        print(f"{os.path.basename(p):34s} {A_NOMINAL.get(sel, float('nan')):.3f}  {f['A']:.3f}  {f['k_pos']:.3f}  {f['k_neg']:.3f}  "
              f"{f['V0']:.3f}  {f['bend']:+.3f}  {f['rate1']:6.1f} {f['rate2']:6.1f} {f['rate3']:6.1f}  {f['unexplained']:.1e}")


if __name__ == '__main__':
    main()
