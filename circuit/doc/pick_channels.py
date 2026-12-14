"""Chaotic fraction vs A over 150 random boards (same tolerances as analysis.py), to choose mux values."""
import numpy as np
src = open('analysis.py').read()
head = src[:src.index('res = {')]                                   # imports, NOM, coeffs, eigs, fixed_point
sim = src[src.index('def draw('):src.index('mc = {}')] + src[src.index('def simulate('):src.index("print('bifurcation")]
exec(head); exec(sim)
A = np.round(np.arange(0.600, 0.6451, 0.0025), 4); NB = 150; ps = draw(NB)
rs = [1e5 / a - 70 for a in A]
K = kdict([p for _ in rs for p in ps], [r for r in rs for _ in ps])
m, d, _ = simulate(K); m = m.reshape(len(A), NB); d = d.reshape(len(A), NB)
for a, mm, dd in zip(A, m, d): print(f"A={a:.4f}  chaotic {np.mean((mm > 0.004) & ~dd)*100:5.1f} %  escape {dd.mean()*100:.1f} %")
