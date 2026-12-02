"""Matched simulations: all 128 corners of the initial box x five arrival-error profiles (640 runs),
as in the manuscript: zero, constant +wbar, constant -wbar, 5-minute alternating, 10-minute sinusoid."""
import os, sys, itertools, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, sim

def profiles(t, t0, wbar):
    s = t - t0
    alt = wbar if int(math.floor((s + 1e-10)*12)) % 2 == 0 else -wbar
    return np.array([0.0, wbar, -wbar, alt, wbar*math.sin(12*math.pi*s)])

def run(x0_x, half_widths, blocks, *, Lt, wbar, t0=0.0, T=1.0, fk=None, dt=2/3600, nmax=100.0, qmax=20.0, n1_limit=None):
    corners = np.array(list(itertools.product((-1.0, 1.0), repeat=7)))
    X0x = np.repeat(np.asarray(x0_x) + corners*np.asarray(half_widths), 5, axis=0)
    X0n = (Lt @ X0x.T).T
    pidx = np.tile(np.arange(5), len(corners))
    wfun = lambda t: profiles(t, t0, wbar)[pidx]
    X, mx, tts, _ = sim.simulate(X0n, blocks, wfun, T=T, t0=t0, dt=dt, fk=fk)
    n1 = X[:, :3].sum(1)
    phys = (mx['n1'] <= nmax) & (mx['n2'] <= nmax) & (mx['z'] <= qmax)
    serv = n1 <= n1_limit if n1_limit is not None else np.ones(len(n1), bool)
    st = lambda a: dict(min=round(100*float(a.min()), 1), max=round(100*float(a.max()), 1), median=round(100*float(np.median(a)), 1))
    return dict(runs=len(n1), final_n1=st(n1), peak_queue=st(mx['z']), tts=st(tts), physical_passes=int(phys.sum()),
                service_passes=int(serv.sum()), both=int((phys & serv).sum()))
