import os
HERE = os.path.dirname(os.path.abspath(__file__))

import sys, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, model as M, sim, run2, run3, verify3 as V
from ia import I, up
uT = np.array([1.0, 1.0, 0.75, 1.0])
res = V.check_plan(run2.Lt @ run2.X0, run2.Lt @ np.diag(run2.DX), run3.blocks_of('0.65'), wbar=6.0, service=[(1.0, run2.N1ROW, 33.0)])
term = res['terminal']; c = np.array(term['center']); G1 = np.hstack([np.array(term['Gamma']), np.diag(term['rrem'])])
X, _, _, _ = sim.simulate(c.reshape(1, 7), [(0, 100, uT)], lambda t: np.array([0.0]), T=6.0, dt=10/3600, fk=dict(amp=0.0))
xe = X[0]
J = M.jac(xe, uT); Mb = np.abs(J); np.fill_diagonal(Mb, np.diag(J))
b0 = np.abs(M.field(xe, uT, 60.0)) + np.r_[np.zeros(6), 6.0]
def box_ok(gam_, scale=1.0):
    rho = scale*(-np.linalg.solve(Mb, b0 + gam_*np.r_[xe[:6], 2.0]))
    lo = xe - rho; hi = xe + rho
    if lo.min() < 0 or np.any(rho <= 0): return False, None
    X = [I(lo[k], hi[k]) for k in range(7)]
    JB = M.ijac_tight(X, X[0] + X[1] + X[2], X[3] + X[4] + X[5], uT)
    MB = np.array([[JB[i][j].hi if i == j else JB[i][j].mag() for j in range(7)] for i in range(7)])
    b = up(b0 + 1e-9)
    marg = up(MB @ rho + b)
    ok = bool(np.all(marg < 0) and hi[:3].sum() <= 100 and hi[3:6].sum() <= 100 and hi[6] <= 20)
    return ok, (lo, hi, marg)
def MB_of(rho):
    lo = xe - rho; hi = xe + rho
    X = [I(lo[k], hi[k]) for k in range(7)]
    JB = M.ijac_tight(X, X[0] + X[1] + X[2], X[3] + X[4] + X[5], uT)
    return np.array([[JB[i][j].hi if i == j else JB[i][j].mag() for j in range(7)] for i in range(7)])
best = None
for g_ in [0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0]:
    wts = g_*np.r_[xe[:6], 2.0]
    rho = -np.linalg.solve(Mb, b0 + wts)
    for k in range(30):
        if np.any(xe - rho < 0): rho = None; break
        MB = MB_of(rho)
        if max(np.linalg.eigvals(MB).real) >= 0: rho = None; break
        marg = up(MB @ rho + up(b0 + 1e-9))
        if np.all(marg < 0): break
        rho = -np.linalg.solve(MB, b0 + wts)
    if rho is None: print(g_, 'no box'); continue
    lo, hi = xe - rho, xe + rho
    ok = bool(np.all(marg < 0) and lo.min() >= 0 and hi[:3].sum() <= 100 and hi[3:6].sum() <= 100 and hi[6] <= 20)
    print(g_, ok, (100*rho).round(1).tolist(), marg.round(2).tolist())
    if ok and (best is None or np.sum(rho) > np.sum(best[1][1] - best[1][0])/2): best = (g_, (lo, hi, marg))
s, (lo, hi, marg) = best
print('certified box params', s, 'box (veh) lo', (100*lo).round(1).tolist(), 'hi', (100*hi).round(1).tolist())
trans = None
for T2 in [1.5, 2.0, 2.5, 3.0, 3.5]:
    r2 = V.check_plan(c, G1, [(1.0, 100.0, uT)], wbar=6.0, t0=1.0, T_end=T2)
    if not r2['accepted']: print('propagation', T2, r2['reason']); trans = dict(T2=T2, accepted=False, reason=r2['reason']); break
    t2 = r2['terminal']; cc = np.array(t2['center']); rad = np.abs(np.array(t2['Gamma'])).sum(1) + np.array(t2['rrem'])
    inside = bool(np.all(cc - rad >= lo) and np.all(cc + rad <= hi))
    trans = dict(T2=T2, accepted=True, inside=inside, n_upper=[round(100*x, 1) for x in r2['n_upper']], queue_upper=round(100*r2['max_queue_upper'], 1),
                 encl_lo=(100*(cc - rad)).round(1).tolist(), encl_hi=(100*(cc + rad)).round(1).tolist())
    print(json.dumps(trans))
    if inside: break
out = dict(terminal_input=uT.tolist(), equilibrium_veh=(100*xe).round(1).tolist(), box_lo_veh=(100*lo).round(1).tolist(), box_hi_veh=(100*hi).round(1).tolist(),
           box_params=s, box_n1=[round(100*lo[:3].sum(), 1), round(100*hi[:3].sum(), 1)], box_n2=[round(100*lo[3:6].sum(), 1), round(100*hi[3:6].sum(), 1)],
           face_margins=marg.round(3).tolist(), transition=trans, arrival_after_75min_vehh=[5400, 6600])
json.dump(out, open(os.path.join(HERE, 'out_terminal.json'), 'w'), indent=1); print(json.dumps(out, indent=1))
