"""SPICE check of the real jerk netlist (behavioral op-amps with finite gain/GBW and +-4.5 V output clamp, 1N4148 diodes)."""
import sys, numpy as np
sys.path.insert(0, '.'); import ngs
def netlist(A=0.6, R=100e3, Cv=10e-9, Vref=2.5, V0=1.0, tol=None, seed=0):
    rng = np.random.default_rng(seed)
    def r(v, t=0.001): return v*(1 + (t*rng.uniform(-1, 1) if tol else 0))
    def c(v): return v*(1 + (0.01*rng.uniform(-1, 1) if tol else 0))
    oa = lambda n, p, m, o: f"""B{n} {o}i 0 V=4.6*tanh(1e5*(V({p})-V({m}))/4.6)
R{n}o {o}i {o}x 1k
C{n}o {o}x 0 {1/(2*np.pi*1e3*3e6/1e5)*1e-3:.4e}
E{n}b {o} 0 {o}x 0 1"""
    return f"""* jerk
.model D1N4148 D(IS=2.52n RS=0.568 N=1.752 CJO=4p TT=20n)
VR vr 0 {Vref}
{oa('1','0','n1','z')}
C1 n1 z {c(Cv)} IC=0
RA z n1 {r(R/A)}
RY yp n1 {r(R)}
RX x n1 {r(R)}
RH hw n1 {r(R/2)}
RREF vr n1 {r(R*Vref/V0)}
{oa('2','0','n2','ym')}
R2 z n2 {r(R)}
C2 n2 ym {c(Cv)}
{oa('3','0','n3','x')}
R3 ym n3 {r(R)}
C3 n3 x {c(Cv)}
{oa('4','0','n4','yp')}
R4a ym n4 {r(10e3)}
R4b n4 yp {r(10e3)}
{oa('5','0','n5','o5')}
R5i x n5 {r(10e3)}
R5f n5 hw {r(10e3)}
D5a o5 n5 D1N4148
D5b hw o5 D1N4148
IKICK n1 0 PULSE(0 1u 0 1u 1u 50u 1)
.options method=gear reltol=1e-5 abstol=1e-12
.tran 2u 3 0 2u uic"""
if __name__ == '__main__':
    for A in [0.55, 0.6, 0.65, 0.8]:
        v = ngs.run(netlist(A), ['time', 'x', 'ym', 'z', 'hw'])
        t = v['time']; m = t > 1.0
        x = v['x'][m]; z = v['z'][m]
        # count crossings of x through -1 upward to estimate rotation freq near x*=-1
        print(f"A={A}: x[{x.min():+.2f},{x.max():+.2f}] y[{-v['ym'][m].max():+.2f},{-v['ym'][m].min():+.2f}] z[{z.min():+.2f},{z.max():+.2f}] hw[{v['hw'][m].min():+.2f},{v['hw'][m].max():+.2f}]")
        if len(sys.argv) > 1:                       # optional: a folder to save the traces in
            np.savez(f'{sys.argv[1]}/jerk_A{A}.npz', t=t, x=v['x'], ym=v['ym'], z=v['z'])
