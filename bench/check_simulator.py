#!/usr/bin/env python3
"""CI check of the README's no-hardware path, end to end: capture.py --fake records the real firmware (compiled for
this PC) on a simulated board, fit_eq.py fits the jerk equation to the recording, and the fit must recover the design:
the fixed point at x* = -1 and its eigenvalues (MATH.md section 3)."""
import glob, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fit_eq

with tempfile.TemporaryDirectory() as d:
    subprocess.run([sys.executable, os.path.join(HERE, 'capture.py'), 'run', '--fake', '--board', '99', '--sel', '0',
                    '--reps', '1', '--secs', '20', '--out', d], check=True)
    subprocess.run([sys.executable, os.path.join(HERE, 'fit_eq.py'), 'key', d], check=True)     # the CLI runs
    v, have, ev, meta = fit_eq.load(glob.glob(os.path.join(d, '*-run-sel0-r0.npz'))[0])
assert have.all(), 'lost frames'
m = fit_eq.fit_model(v[int(meta['discard_s'] * meta['fs']):], meta['fs'])
key = [p for p in fit_eq.fixed_points(m) if p['x'] < m['d']][0]
lam = np.array(key['eig']) / -m['b']
design = np.array(sorted(np.roots([1, 0.605, 1, 1]), key=lambda l: (abs(l.imag) > 1e-9, l.real)))
err = np.abs(lam - design) / np.abs(design)
print(f"x* {key['x']:+.4f} V; eigenvalues {np.round(lam, 4)}; design {np.round(design, 4)}; worst {100 * err.max():.2f} %")
assert abs(key['x'] + 1) < 0.02, 'fixed point not at -1'
assert err.max() < 0.01, 'eigenvalues more than 1 % from the design'
print('ok: the simulated board recorded through the real firmware gives back the design answer')
