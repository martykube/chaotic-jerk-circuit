#!/usr/bin/env python3
"""CI check: the design numbers MATH.md quotes follow from the equation (section 3, channel 0, A = 0.605)."""
import numpy as np
def eig(A, sign):
    return np.array(sorted(np.roots([1, A, 1, -sign]), key=lambda l: (abs(l.imag) > 1e-9, l.real)))
lam = eig(0.605, -1)
print('x* = -1:', np.round(lam, 4)); print('x* = +1:', np.round(eig(0.605, +1), 4))
assert np.allclose([lam[0].real, lam[2].real, abs(lam[2].imag)], [-0.837, 0.116, 1.087], atol=6e-4)
assert np.isclose(lam.sum().real, -0.605) and np.isclose(np.prod(lam).real, -1)       # MATH.md's check
assert np.allclose(sorted(eig(0.605, +1).real)[-1], 0.588, atol=6e-4)
print('ok: MATH.md section 3 numbers reproduce')
