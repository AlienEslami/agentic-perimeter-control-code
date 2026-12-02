"""Two-region seven-state MFD model with an exterior entry queue (independent re-implementation).

Destination coordinates xn = (n11, n12, n10, n22, n21, n20, z), units of 100 vehicles and hours,
matching Section 2.2 of the manuscript and the published code's conventions.
"""
import numpy as np
from ia import I, imin

A, B, C = 0.0014877, -0.29815, 15.0912          # v(n) = A n^2 + B n + C  (1/h), n in 100 veh
DEMAND = np.array([74.85630, 37.42815, 18.714075, 44.85630, 7.42815, 0.748563])  # d11 d12 d10 d22 d21 d20 (100 veh/h)
KAPPA, REL, PI = 120.0, 60.0, 0.5               # entrance capacity, release rate 1/tau, admission split
QMAX, NMAX = 20.0, 100.0
R1, R2 = (0, 1, 2), (3, 4, 5)

def v(n): return A*n*n + B*n + C
def dv(n): return 2*A*n + B

def forecast(t, amp=0.3, dur=1.0, start=0.25, ramp=1/12, base=60.0):
    loc = t - start
    if loc <= 0 or loc >= dur: return base
    return base*(1 + amp*min(1.0, loc/ramp, (dur - loc)/ramp))

def forecast_slope(t, amp=0.3, dur=1.0, start=0.25, ramp=1/12, base=60.0):
    """Right derivative of the piecewise-linear forecast."""
    loc = t - start
    if loc < 0 or loc >= dur: return 0.0
    if loc < ramp: return base*amp/ramp
    if loc >= dur - ramp: return -base*amp/ramp
    return 0.0

def field(xn, u, lam, w=0.0, sG=(1.0, 1.0), sd=1.0, demand=DEMAND):
    n11, n12, n10, n22, n21, n20, z = xn
    u12, u21, u02, u20 = u
    n1, n2 = n11 + n12 + n10, n22 + n21 + n20
    v1, v2 = sG[0]*v(n1), sG[1]*v(n2)
    q11, q12, q10 = n11*v1, n12*v1, n10*v1
    q22, q21, q20 = n22*v2, n21*v2, n20*v2
    a = min(REL*z, KAPPA*u02)
    d = sd*demand
    return np.array([d[0] - q11 + u21*q21,
                     d[1] - u12*q12,
                     d[2] - u12*q10,
                     d[3] - q22 + u12*q12 + PI*a,
                     d[4] - u21*q21 + (1 - PI)*a,
                     d[5] - u20*q20 + u12*q10,
                     lam + w - a])

def jac(xn, u):
    n = np.asarray(xn, float); u12, u21, u02, u20 = u
    J = np.zeros((7, 7))
    for reg, rows in ((R1, None), (R2, None)):
        pass
    n1, n2 = n[0] + n[1] + n[2], n[3] + n[4] + n[5]
    dq = np.zeros((6, 7))            # d q_class / d xn
    for cls, reg, tot in ((0, R1, n1), (1, R1, n1), (2, R1, n1), (3, R2, n2), (4, R2, n2), (5, R2, n2)):
        for k in reg:
            dq[cls, k] = (v(tot) if k == cls else 0.0) + n[cls]*dv(tot)
    da = np.zeros(7); da[6] = REL if REL*n[6] < KAPPA*u02 else 0.0
    J[0] = -dq[0] + u21*dq[4]
    J[1] = -u12*dq[1]
    J[2] = -u12*dq[2]
    J[3] = -dq[3] + u12*dq[1] + PI*da
    J[4] = -u21*dq[4] + (1 - PI)*da
    J[5] = -u20*dq[5] + u12*dq[2]
    J[6] = -da
    return J

# ---------------- interval versions over a box X (list of 7 scalar intervals) ----------------

def iv(n): return (n.sq()*A) + (n*B) + C
def idv(n): return (n*(2*A)) + B

def ijac(X, u, sG_hi=1.0, sG_lo=1.0):
    """Interval Jacobian of the NOMINAL field over box X (Clarke hull at the admission kink)."""
    u12, u21, u02, u20 = u
    n1 = X[0] + X[1] + X[2]; n2 = X[3] + X[4] + X[5]
    tot = {0: n1, 1: n1, 2: n1, 3: n2, 4: n2, 5: n2}
    reg = {0: R1, 1: R1, 2: R1, 3: R2, 4: R2, 5: R2}
    V = {0: iv(n1), 3: iv(n2)}; DV = {0: idv(n1), 3: idv(n2)}
    zero = I.pt(0.0)
    dq = [[zero]*7 for _ in range(6)]
    for c in range(6):
        base = 0 if c < 3 else 3
        for k in reg[c]:
            e = X[c]*DV[base]
            if k == c: e = e + V[base]
            dq[c][k] = e
    zl, zh = X[6].lo, X[6].hi
    if REL*zl >= KAPPA*u02: da6 = I.pt(0.0)
    elif REL*zh <= KAPPA*u02: da6 = I.pt(REL)
    else: da6 = I(0.0, REL)
    da = [zero]*6 + [da6]
    J = [[None]*7 for _ in range(7)]
    for k in range(7):
        J[0][k] = -dq[0][k] + dq[4][k]*u21
        J[1][k] = -(dq[1][k]*u12)
        J[2][k] = -(dq[2][k]*u12)
        J[3][k] = -dq[3][k] + dq[1][k]*u12 + da[k]*PI
        J[4][k] = -(dq[4][k]*u21) + da[k]*(1 - PI)
        J[5][k] = -(dq[5][k]*u20) + dq[2][k]*u12
        J[6][k] = -da[k]
    return J

def ifield_flow_magnitudes(X, u):
    """Upper bounds, per equation, of the sum of |MFD outflow terms| over box X (for MFD model error)."""
    u12, u21, u02, u20 = u
    n1 = X[0] + X[1] + X[2]; n2 = X[3] + X[4] + X[5]
    v1, v2 = iv(n1), iv(n2)
    q = [ (X[0]*v1).mag(), (X[1]*v1).mag(), (X[2]*v1).mag(), (X[3]*v2).mag(), (X[4]*v2).mag(), (X[5]*v2).mag() ]
    return np.array([q[0] + u21*q[4], u12*q[1], u12*q[2], q[3] + u12*q[1], u21*q[4], u20*q[5] + u12*q[2], 0.0])

def _dq_range(Y, mid, c_local, k_local):
    """Range of d q_c / d y_k over box Y (3 class intervals of one region) by a centered (mean-value) form.
    g(y) = [c==k] v(n) + y_c v'(n), n = y1+y2+y3.  dg/dy_m = ([c==k] + [c==m]) v'(n) + 2A y_c."""
    dlt = 1.0 if c_local == k_local else 0.0
    nm = float(sum(mid))
    gm = dlt*v(nm) + mid[c_local]*dv(nm)
    lo = I.pt(gm)
    acc = I.pt(gm)
    for m in range(3):
        coef = dlt + (1.0 if c_local == m else 0.0)
        # gradient component: coef*(2A n + B) + 2A y_c, linear in y -> exact range via per-variable coefficients
        lin_coef = [coef*2*A + (2*A if j == c_local else 0.0) for j in range(3)]
        gconst = coef*B
        gr = I.pt(gconst)
        for j in range(3):
            gr = gr + Y[j]*lin_coef[j]
        acc = acc + gr*(Y[m] - mid[m])
    return acc

def ijac_cf(X, u):
    """Interval Jacobian over box X using centered forms for the MFD terms (tighter than ijac)."""
    u12, u21, u02, u20 = u
    zero = I.pt(0.0)
    dq = [[zero]*7 for _ in range(6)]
    for reg in (R1, R2):
        Y = [X[k] for k in reg]
        mid = [0.5*(X[k].lo + X[k].hi) for k in reg]
        for ci, c in enumerate(reg):
            for ki, k in enumerate(reg):
                dq[c][k] = _dq_range(Y, mid, ci, ki)
    zl, zh = X[6].lo, X[6].hi
    if REL*zl >= KAPPA*u02: da6 = I.pt(0.0)
    elif REL*zh <= KAPPA*u02: da6 = I.pt(REL)
    else: da6 = I(0.0, REL)
    da = [zero]*6 + [da6]
    J = [[None]*7 for _ in range(7)]
    for k in range(7):
        J[0][k] = -dq[0][k] + dq[4][k]*u21
        J[1][k] = -(dq[1][k]*u12)
        J[2][k] = -(dq[2][k]*u12)
        J[3][k] = -dq[3][k] + dq[1][k]*u12 + da[k]*PI
        J[4][k] = -(dq[4][k]*u21) + da[k]*(1 - PI)
        J[5][k] = -(dq[5][k]*u20) + dq[2][k]*u12
        J[6][k] = -da[k]
    return J

def _g_range(N, Yc, delta):
    """Range of g(n, y) = delta v(n) + y v'(n) over (n, y) in N x Yc by a centered form in (n, y)."""
    nm = 0.5*(N.lo + N.hi); ym = 0.5*(Yc.lo + Yc.hi)
    gm = delta*v(nm) + ym*dv(nm)
    dgdn = (N*(delta*2*A)) + delta*B + Yc*(2*A)        # delta v'(n) + y v''(n)
    dgdy = (N*(2*A)) + B                               # v'(n)
    return I.pt(gm) + dgdn*(N - nm) + dgdy*(Yc - ym)

def ijac_tight(X, N1, N2, u):
    """Interval Jacobian using class boxes X and separately bounded regional totals N1, N2."""
    u12, u21, u02, u20 = u
    zero = I.pt(0.0)
    dq = [[zero]*7 for _ in range(6)]
    for reg, N in ((R1, N1), (R2, N2)):
        for c in reg:
            off = _g_range(N, X[c], 0.0); dia = _g_range(N, X[c], 1.0)
            for k in reg:
                dq[c][k] = dia if k == c else off
    zl, zh = X[6].lo, X[6].hi
    if REL*zl >= KAPPA*u02: da6 = I.pt(0.0)
    elif REL*zh <= KAPPA*u02: da6 = I.pt(REL)
    else: da6 = I(0.0, REL)
    da = [zero]*6 + [da6]
    J = [[None]*7 for _ in range(7)]
    for k in range(7):
        J[0][k] = -dq[0][k] + dq[4][k]*u21
        J[1][k] = -(dq[1][k]*u12)
        J[2][k] = -(dq[2][k]*u12)
        J[3][k] = -dq[3][k] + dq[1][k]*u12 + da[k]*PI
        J[4][k] = -(dq[4][k]*u21) + da[k]*(1 - PI)
        J[5][k] = -(dq[5][k]*u20) + dq[2][k]*u12
        J[6][k] = -da[k]
    return J

def iflow_mag_tight(X, N1, N2, u):
    u12, u21, u02, u20 = u
    v1, v2 = iv(N1), iv(N2)
    q = [(X[0]*v1).mag(), (X[1]*v1).mag(), (X[2]*v1).mag(), (X[3]*v2).mag(), (X[4]*v2).mag(), (X[5]*v2).mag()]
    return np.array([q[0] + u21*q[4], u12*q[1], u12*q[2], q[3] + u12*q[1], u21*q[4], u20*q[5] + u12*q[2], 0.0])

def intersect(a, b):
    return I(np.maximum(a.lo, b.lo), np.minimum(a.hi, b.hi))
