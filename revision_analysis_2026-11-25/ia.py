"""Minimal outward-rounded interval arithmetic on numpy arrays.

Every elementary result is widened by one ulp in each direction, which bounds the
round-to-nearest error of IEEE double operations. Used only for acceptance bounds.
"""
import numpy as np

INF = np.inf

def dn(x): return np.nextafter(x, -INF)
def up(x): return np.nextafter(x, INF)

class I:
    __slots__ = ("lo", "hi")
    def __init__(self, lo, hi=None):
        lo = np.asarray(lo, dtype=float)
        hi = lo if hi is None else np.asarray(hi, dtype=float)
        self.lo, self.hi = lo, hi
    @staticmethod
    def pt(x):
        x = np.asarray(x, dtype=float); return I(x, x)
    def __add__(s, o):
        o = o if isinstance(o, I) else I.pt(o)
        return I(dn(s.lo + o.lo), up(s.hi + o.hi))
    __radd__ = __add__
    def __neg__(s): return I(-s.hi, -s.lo)
    def __sub__(s, o):
        o = o if isinstance(o, I) else I.pt(o)
        return I(dn(s.lo - o.hi), up(s.hi - o.lo))
    def __rsub__(s, o): return I.pt(o) - s
    def __mul__(s, o):
        o = o if isinstance(o, I) else I.pt(o)
        p = np.stack([s.lo*o.lo, s.lo*o.hi, s.hi*o.lo, s.hi*o.hi])
        return I(dn(p.min(0)), up(p.max(0)))
    __rmul__ = __mul__
    def sq(s):
        a, b = s.lo*s.lo, s.hi*s.hi
        lo = np.where((s.lo <= 0) & (s.hi >= 0), 0.0, dn(np.minimum(a, b)))
        return I(lo, up(np.maximum(a, b)))
    def mag(s): return np.maximum(np.abs(s.lo), np.abs(s.hi))
    def hull(s, o): return I(np.minimum(s.lo, o.lo), np.maximum(s.hi, o.hi))
    def __getitem__(s, k): return I(s.lo[k], s.hi[k])
    def __repr__(s): return f"I({s.lo},{s.hi})"

def imin(a, b):
    return I(np.minimum(a.lo, b.lo), np.minimum(a.hi, b.hi))

def matvec_abs_up(M, v):
    """Upper bound of M @ v for nonnegative M, v (componentwise)."""
    out = M @ v
    # bound on accumulated rounding: n*eps*|M||v|
    n = M.shape[1]
    return up(out + 2*n*np.finfo(float).eps*np.abs(out) + 1e-300)

def sum_up(v):
    s = float(np.sum(v)); return float(up(s + 2*len(v)*np.finfo(float).eps*abs(s)))
