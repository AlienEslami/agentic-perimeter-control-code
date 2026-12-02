"""Seven-state model augmented with constant model-error parameters theta = (s1, s2, sd).

q_ij = s_i n_ij v(n_i): regional MFD outflow scale (calibration error), d_ij -> sd d_ij: internal-demand scale.
Parameters are unknown constants on the plan interval (theta' = 0), so they are carried as signed generators.
State order: (n11, n12, n10, n22, n21, n20, z, s1, s2, sd).
"""
import numpy as np
import model as M
from ia import I
NX = 10

def field(xa, u, lam, w=0.0):
    xn = xa[:7]; s1, s2, sd = xa[7:10]
    f = M.field(xn, u, lam, w, sG=(s1, s2), sd=sd)
    return np.r_[f, 0.0, 0.0, 0.0]

def jac(xa, u):
    n = np.asarray(xa[:7], float); s1, s2, sd = xa[7:10]
    u12, u21, u02, u20 = u
    n1, n2 = n[0] + n[1] + n[2], n[3] + n[4] + n[5]
    J = np.zeros((10, 10))
    dq = np.zeros((6, 7)); qb = np.zeros(6)          # dq/dxn (scaled by s) and unscaled flows n_c v(n)
    for cls, reg, tot, s in ((0, M.R1, n1, s1), (1, M.R1, n1, s1), (2, M.R1, n1, s1), (3, M.R2, n2, s2), (4, M.R2, n2, s2), (5, M.R2, n2, s2)):
        for k in reg:
            dq[cls, k] = s*((M.v(tot) if k == cls else 0.0) + n[cls]*M.dv(tot))
        qb[cls] = n[cls]*M.v(tot)
    da = np.zeros(7); da[6] = M.REL if M.REL*n[6] < M.KAPPA*u02 else 0.0
    J[0, :7] = -dq[0] + u21*dq[4]; J[1, :7] = -u12*dq[1]; J[2, :7] = -u12*dq[2]
    J[3, :7] = -dq[3] + u12*dq[1] + M.PI*da; J[4, :7] = -u21*dq[4] + (1 - M.PI)*da
    J[5, :7] = -u20*dq[5] + u12*dq[2]; J[6, :7] = -da
    # parameter columns
    J[0, 7] = -qb[0]; J[0, 8] = u21*qb[4]
    J[1, 7] = -u12*qb[1]; J[2, 7] = -u12*qb[2]
    J[3, 8] = -qb[3]; J[3, 7] = u12*qb[1]
    J[4, 8] = -u21*qb[4]
    J[5, 8] = -u20*qb[5]; J[5, 7] = u12*qb[2]
    J[:6, 9] = M.DEMAND
    return J

def ijac(X, N1, N2, u):
    u12, u21, u02, u20 = u
    S1, S2, SD = X[7], X[8], X[9]
    zero = I.pt(0.0)
    J7 = M.ijac_tight(X[:7], N1, N2, u)   # unscaled MFD derivatives (s = 1)
    # scale MFD-derived parts by s: rebuild dq with scaling
    dq = [[zero]*7 for _ in range(6)]
    for reg, N, S in ((M.R1, N1, S1), (M.R2, N2, S2)):
        for c in reg:
            off = M._g_range(N, X[c], 0.0)*S; dia = M._g_range(N, X[c], 1.0)*S
            for k in reg: dq[c][k] = dia if k == c else off
    zl, zh = X[6].lo, X[6].hi
    if M.REL*zl >= M.KAPPA*u02: da6 = I.pt(0.0)
    elif M.REL*zh <= M.KAPPA*u02: da6 = I.pt(M.REL)
    else: da6 = I(0.0, M.REL)
    da = [zero]*6 + [da6]
    J = [[zero]*10 for _ in range(10)]
    for k in range(7):
        J[0][k] = -dq[0][k] + dq[4][k]*u21
        J[1][k] = -(dq[1][k]*u12)
        J[2][k] = -(dq[2][k]*u12)
        J[3][k] = -dq[3][k] + dq[1][k]*u12 + da[k]*M.PI
        J[4][k] = -(dq[4][k]*u21) + da[k]*(1 - M.PI)
        J[5][k] = -(dq[5][k]*u20) + dq[2][k]*u12
        J[6][k] = -da[k]
    v1, v2 = M.iv(N1), M.iv(N2)
    qb = [X[0]*v1, X[1]*v1, X[2]*v1, X[3]*v2, X[4]*v2, X[5]*v2]
    J[0][7] = -qb[0]; J[0][8] = qb[4]*u21
    J[1][7] = -(qb[1]*u12); J[2][7] = -(qb[2]*u12)
    J[3][8] = -qb[3]; J[3][7] = qb[1]*u12
    J[4][8] = -(qb[4]*u21)
    J[5][8] = -(qb[5]*u20); J[5][7] = qb[2]*u12
    for i in range(6): J[i][9] = I.pt(M.DEMAND[i])
    return J
