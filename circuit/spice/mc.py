import sys, numpy as np; sys.path.insert(0,'.'); import ngs, jerk_sim
def peaks(t, x):
    i = np.where((x[1:-1] > x[:-2]) & (x[1:-1] >= x[2:]))[0]+1; return t[i], x[i]
def summary(v):
    t, x = v['time'], v['x']; m = t > 1.0; tp, xp = peaks(t[m], x[m])
    big = xp[xp > -0.5]
    return len(np.unique(np.round(big, 2))), len(big), np.median(np.diff(tp))
for A in [0.55, 0.57, 0.59, 0.60, 0.61, 0.63, 0.70, 0.90]:
    v = ngs.run(jerk_sim.netlist(A), ['time','x'])
    u, n, dt = summary(v)
    print(f"nominal A={A:.2f}: distinct peak heights {u}/{n}  median peak spacing {dt*1e3:.2f} ms ({1/dt:.0f} Hz)")
print('--- tolerance Monte Carlo at A=0.60 (0.1% R, 1% C)')
for s in range(6):
    v = ngs.run(jerk_sim.netlist(0.60, tol=True, seed=s), ['time','x'])
    u, n, dt = summary(v); x = v['x'][v['time']>1]
    print(f"seed {s}: distinct {u}/{n}, x[{x.min():+.2f},{x.max():+.2f}]")
