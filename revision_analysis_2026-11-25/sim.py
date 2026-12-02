"""Vectorized RK4 simulation of the seven-state model (destination coordinates), for cross-checks."""
import numpy as np
import model as M

def field_batch(X, u, lam, w, sG=(1.0, 1.0), sd=1.0):
    n11, n12, n10, n22, n21, n20, z = X.T
    u12, u21, u02, u20 = u
    n1, n2 = n11 + n12 + n10, n22 + n21 + n20
    v1, v2 = sG[0]*M.v(n1), sG[1]*M.v(n2)
    a = np.minimum(M.REL*z, M.KAPPA*u02)
    d = sd*M.DEMAND
    return np.stack([d[0] - n11*v1 + u21*n21*v2, d[1] - u12*n12*v1, d[2] - u12*n10*v1,
                     d[3] - n22*v2 + u12*n12*v1 + M.PI*a, d[4] - u21*n21*v2 + (1 - M.PI)*a,
                     d[5] - u20*n20*v2 + u12*n10*v1, lam + w - a], 1)

def simulate(X0, blocks, wfun, T=1.0, dt=2/3600, sG=(1.0, 1.0), sd=1.0, fk=None, t0=0.0, record_every=None):
    """X0: (m,7). wfun(t)->(m,) arrival error. Returns final states and running maxima of n1,n2,z and TTS."""
    fk = fk or {}
    X = np.array(X0, float); m = X.shape[0]
    steps = int(round((T - t0)/dt))
    mx = dict(n1=X[:, :3].sum(1), n2=X[:, 3:6].sum(1), z=X[:, 6].copy())
    tts = np.zeros(m); hist = []
    for k in range(steps):
        t = t0 + k*dt
        u = next(uu for (a, b, uu) in blocks if a - 1e-12 <= t < b - 1e-12)
        def f(Y, s): return field_batch(Y, u, M.forecast(s, **fk), wfun(s), sG, sd)
        k1 = f(X, t); k2 = f(X + dt/2*k1, t + dt/2); k3 = f(X + dt/2*k2, t + dt/2); k4 = f(X + dt*k3, t + dt)
        Xn = X + dt/6*(k1 + 2*k2 + 2*k3 + k4)
        tts += dt/2*(X.sum(1) + Xn.sum(1)); X = Xn
        for key, val in (('n1', X[:, :3].sum(1)), ('n2', X[:, 3:6].sum(1)), ('z', X[:, 6])):
            mx[key] = np.maximum(mx[key], val)
        if record_every and (k + 1) % record_every == 0: hist.append(X.copy())
    return X, mx, tts, hist
