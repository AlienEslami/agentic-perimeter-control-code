"""Signed-generator check (Proposition 2 of the manuscript), destination coordinates, with model error.

e(s) = x - p(s) = Gamma(s) xi + zeta(s),  |xi| <= 1,  Gamma(s) = expm(A0 s) Gamma_l.
Remainder bound via a Metzler comparison matrix; model error and arrival error enter the remainder forcing.
All acceptance quantities are rounded upward with explicit floating-point error terms.
"""
import math
import numpy as np
import model as M
import model as M7
from ia import I, up, dn

EPS = np.finfo(float).eps
H_STEP = 1/240

def gam(n): return 2*n*EPS/(1 - 2*n*EPS)

def mm_err(A, B):
    """float product and componentwise rounding-error bound."""
    P = A @ B
    return P, gam(A.shape[1] + 1)*(np.abs(A) @ np.abs(B))

def taylor_terms(A0, G, h, N=14):
    """Terms T_k = A0^k G h^k/k! (k=1..N) with rounding-error bounds, plus entrywise tail bound."""
    T, Ts, Es = G.copy(), [], []
    E = np.zeros_like(G)
    absA = np.abs(A0)
    for k in range(1, N + 1):
        P, e = mm_err(A0, T)
        Tn = P*(h/k)
        E = absA @ E*(h/k) + e*(h/k) + EPS*np.abs(Tn)
        E = up(E*(1 + 1e-12))
        T = Tn; Ts.append(T); Es.append(E)
    sigma = float(up(np.max(np.sum(absA, 1))*h))
    tailnorm = math.exp(sigma)*sigma**(N + 1)/math.factorial(N + 1)*float(np.max(np.sum(np.abs(G), 1)))
    tail = float(up(tailnorm*(1 + 1e-12)))
    return Ts, Es, tail

def metzler_exp(N, h, K=16):
    """Upper bounds of expm(N h) and int_0^h expm(N t) dt for entrywise nonnegative N."""
    n = N.shape[0]
    E = np.eye(n); Psi = np.eye(n)*h
    T = np.eye(n)
    for k in range(1, K + 1):
        T = up((N @ T)*(h/k)*(1 + gam(n + 2)))
        E = up(E + T); Psi = up(Psi + T*(h/(k + 1)))
    s = float(up(np.max(np.sum(N, 1))*h))
    tail = math.exp(s)*s**(K + 1)/math.factorial(K + 1)
    E = up(E + tail + gam(4*K)*E); Psi = up(Psi + h*tail + gam(4*K)*Psi)
    return E, Psi

def check_plan(x0_net, Gamma0, blocks, *, wbar, epsG=0.0, epsD=0.0, T_end=1.0, h=H_STEP, service=(), mdl=None, t0=0.0,
               forecast_kw=None, max_iter=80, rows=None, absorb_every=8, max_gens=70):
    fk = forecast_kw or {}
    if mdl is None:
        class _D: pass
        mdl = _D(); mdl.NX = 7; mdl.field = lambda x, u, lam: M7.field(x, u, lam); mdl.jac = M7.jac
        mdl.ijac = lambda X, N1, N2, u: M7.ijac_tight(X, N1, N2, u)
    n = mdl.NX
    c = np.array(x0_net, float); G = np.array(Gamma0, float); rrem = np.zeros(n)
    nsteps = int(round((T_end - t0)/h))
    svc = {round((t - t0)/h): (np.r_[np.asarray(row, float), np.zeros(n - len(row))], lim) for (t, row, lim) in service}
    one = np.r_[np.ones(7), np.zeros(n - 7)]; n1row = np.r_[1, 1, 1, 0, 0, 0, 0., np.zeros(n - 7)]; n2row = np.r_[0, 0, 0, 1, 1, 1, 0., np.zeros(n - 7)]
    out = dict(accepted=False, reason=None, tts_upper=0.0, max_queue_upper=-np.inf, n_upper=[-np.inf, -np.inf],
               min_class_lower=np.inf, service=[], branches=set(), trace=[])
    growth = np.full(n, 1e-6); Rprev = None
    for l in range(nsteps):
        t = t0 + l*h
        u = next(uu for (a, b, uu) in blocks if a - 1e-12 <= t < b - 1e-12)
        lam0 = M.forecast(t, **fk); slope = M.forecast_slope(t, **fk)
        f0 = mdl.field(c, u, lam0); A0 = mdl.jac(c, u)
        ft = np.zeros(n); ft[6] = slope
        g = A0 @ f0 + ft
        # predictor hull
        p_end = c + h*f0 + h*h/2*g
        lo = np.minimum(c, p_end); hi = np.maximum(c, p_end)
        with np.errstate(divide='ignore', invalid='ignore'):
            ss = np.where(g != 0, -f0/g, -1.0)
        inside = (ss > 0) & (ss < h); vert = c + ss*f0 + ss*ss/2*g
        lo = np.where(inside, np.minimum(lo, vert), lo); hi = np.where(inside, np.maximum(hi, vert), hi)
        pad = 1e-12*(1 + np.abs(c)); lo = dn(lo - pad); hi = up(hi + pad)
        P = [I(lo[k], hi[k]) for k in range(n)]
        dmax = up(h*np.abs(f0) + h*h/2*np.abs(g) + 1e-12)
        JP = mdl.ijac(P, P[0] + P[1] + P[2], P[3] + P[4] + P[5], u)
        DmP = np.array([[(JP[i][k] - A0[i, k]).mag() for k in range(n)] for i in range(n)])
        delta = up((DmP @ dmax + np.abs(A0) @ (h*h/2*np.abs(g)))*(1 + 1e-12) + 1e-13)
        # generator enclosure over [0,h]
        Ts, Es, tail = taylor_terms(A0, G, h)
        Gmag = up(np.abs(G) + sum(np.abs(T) + E for T, E in zip(Ts, Es)) + tail)   # sup_s |Gamma(s)| entrywise
        rgen = up(Gmag.sum(1))
        def supp(row):   # sup_s ||row^T Gamma(s)||_1
            v = np.abs(row @ G).sum() + sum(np.abs(row @ T).sum() + np.abs(row) @ E.sum(1) for T, E in zip(Ts, Es))
            return float(up(v*(1 + 1e-12) + np.abs(row).sum()*tail*n + 1e-15))
        Rz = up(rrem + 1.5*growth + 1e-9)
        ok = False
        r1 = n1row; r2 = n2row
        s1, s2 = supp(r1), supp(r2)
        for it in range(max_iter):
            R = up(rgen + Rz)
            X = [I(dn(P[k].lo - R[k]), up(P[k].hi + R[k])) for k in range(n)]
            N1 = M.intersect(X[0] + X[1] + X[2], I(dn(r1 @ lo - s1 - r1 @ Rz), up(r1 @ hi + s1 + r1 @ Rz)))
            N2 = M.intersect(X[3] + X[4] + X[5], I(dn(r2 @ lo - s2 - r2 @ Rz), up(r2 @ hi + s2 + r2 @ Rz)))
            JX = mdl.ijac(X, N1, N2, u)
            Mb = np.array([[JX[i][j].hi if i == j else JX[i][j].mag() for j in range(n)] for i in range(n)])
            Dm = np.array([[(JX[i][k] - A0[i, k]).mag() for k in range(n)] for i in range(n)])
            mism = up((Dm @ Gmag).sum(1)*(1 + gam(2*n)))
            eta = np.zeros(n)
            if epsG > 0: eta[:7] += epsG*M.iflow_mag_tight(X[:7], N1, N2, u)
            if epsD > 0: eta[:6] += epsD*M.DEMAND
            wv = np.zeros(n); wv[6] = wbar
            bz = up((mism + delta + up(eta*(1 + 1e-13)) + wv)*(1 + 1e-13))
            dg = np.diag(Mb)
            Pm = Mb - np.diag(dg) + np.diag(np.maximum(dg, 0.0))     # Metzler majorant with nonnegative diagonal
            if np.max(Pm.sum(1))*h > 5: break
            EP, PsiP = metzler_exp(Pm, h)                           # sup_s expm(Mb s) <= expm(Pm h), entrywise
            mu = max(0.0, -float(np.min(dg)))
            useN = mu*h <= 3
            if useN:
                EN, PsiN = metzler_exp(Mb + mu*np.eye(n), h)
            rz = up(EP @ rrem + PsiP @ bz)
            if np.all(rz < Rz):
                ok = True; break
            Rz = np.maximum(Rz, up(1.05*rz + 1e-9))
        if not ok:
            out['reason'] = f'self-inclusion failed at t={t:.4f} h'
            out['fail_detail'] = dict(Rz=Rz.tolist(), rz=(rz.tolist() if 'rz' in dir() else None), rgen=rgen.tolist(), rrem=rrem.tolist(), it=it, ngens=G.shape[1])
            return out
        R = up(rgen + rz)
        branch = 'capacity' if X[6].lo*M.REL >= M.KAPPA*u[2] else ('release' if X[6].hi*M.REL <= M.KAPPA*u[2] else 'both')
        out['branches'].add(branch)
        # constraints over the step (signed supports retain cancellations)
        def cont_upper(row):
            ph = float(up(max(row @ lo, row @ hi) if np.all(row >= 0) else np.sum(np.where(row >= 0, row*hi, row*lo))))
            return float(up((ph + supp(row) + np.abs(row) @ rz)*(1 + 1e-13) + 1e-13))
        n1u, n2u = cont_upper(n1row), cont_upper(n2row)
        zrow = np.eye(n)[6]; zu = cont_upper(zrow)
        Mu = cont_upper(one)
        class_lo = min(X[k].lo for k in range(7))
        out['min_class_lower'] = min(out['min_class_lower'], float(class_lo))
        out['n_upper'] = [max(out['n_upper'][0], n1u), max(out['n_upper'][1], n2u)]
        out['max_queue_upper'] = max(out['max_queue_upper'], zu)
        out['tts_upper'] = float(up(out['tts_upper'] + h*Mu))
        if n1u > M.NMAX or n2u > M.NMAX: out['reason'] = f'regional limit at t={t:.4f}'; return out
        if zu > M.QMAX: out['reason'] = f'queue limit at t={t:.4f} (upper {100*zu:.1f} veh)'; return out
        # endpoint update
        Ghat = G + sum(Ts)
        dG = up(sum(E for E in Es).sum(1) + n*tail + gam(len(Ts) + 2)*np.abs(Ghat).sum(1))
        c_new = p_end
        drec = up(1e-12*(1 + np.abs(c_new)))
        endA = EP @ rrem; endB = PsiP @ bz
        if useN:
            endA = np.minimum(endA, math.exp(-mu*h)*(1 + 4e-15)*(EN @ rrem)); endB = np.minimum(endB, PsiN @ bz)
        rrem_new = up(dG + up(endA) + up(endB) + drec)
        growth = np.maximum(rrem_new - rrem, 1e-9)
        c, G, rrem = c_new, Ghat, rrem_new
        if absorb_every and (l + 1) % absorb_every == 0:
            # fold the remainder box into new generators (zeta = diag(rrem) xi', |xi'|<=1), then reduce order
            G = np.hstack([G, np.diag(rrem)]); rrem = np.zeros(n)
            if G.shape[1] > max_gens:
                norms = np.abs(G).sum(0); keep = np.argsort(norms)[::-1]
                small = keep[max_gens - n:]; big = keep[:max_gens - n]
                rrem = up(np.abs(G[:, small]).sum(1)*(1 + gam(G.shape[1])))
                G = G[:, np.sort(big)]
        if rows is not None: out['trace'].append(dict(t=t0 + (l + 1)*h, n1u=n1u, n2u=n2u, zu=zu, rgen=rgen.copy(), rrem=rrem.copy(), mism=mism.copy(), delta=delta.copy(), it=it, R=R.copy(), Mb=Mb.copy()))
        if (l + 1) in svc:
            row, lim = svc[l + 1]
            ub = float(up((row @ c + np.abs(row @ G).sum() + np.abs(row) @ rrem)*(1 + 1e-12) + 1e-13))
            out['service'].append(dict(time=t0 + (l + 1)*h, upper=ub, limit=lim, passed=ub <= lim))
            if ub > lim:
                out['reason'] = f'service requirement at t={(l+1)*h:.4f}: upper {100*ub:.1f} > {100*lim:.0f} veh'; return out
    out['accepted'] = True
    out['terminal'] = dict(center=c.tolist(), Gamma=G.tolist(), rrem=rrem.tolist())
    return out
