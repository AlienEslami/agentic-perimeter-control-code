import os
HERE = os.path.dirname(os.path.abspath(__file__))

import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, json, verify2 as V, run2, sim
rng = np.random.default_rng(7)
out = {}
for name in ['0.65', 'backup']:
    c = run2.cmds(name)
    blocks = [(0.0, 1/12, np.array(c[0])), (1/12, 1.0 + 1e-9, np.array(c[1]))]
    res = V.check_plan(run2.Lt @ run2.X0, run2.Lt @ np.diag(run2.DX), blocks, wbar=6.0, service=[(1.0, run2.N1ROW, 33.0)], rows=True)
    tr = res['trace']
    m = 3000
    # initial states: half random interior, half random corners of the x-box
    U = 2*rng.random((m, 7)) - 1; U[: m//2] = np.sign(U[: m//2])
    X0x = run2.X0 + U*run2.DX; X0n = (run2.Lt @ X0x.T).T
    # arrival-error signals: random piecewise-constant +-wbar with 1-minute pieces, plus constant extremes
    pieces = rng.choice([-6.0, 6.0], size=(m, 61)); pieces[:200] = 6.0; pieces[200:400] = -6.0
    wfun = lambda t: pieces[:, min(int(t*60), 60)]
    hist_every = 30   # every minute with dt=2 s
    X, mx, tts, hist = sim.simulate(X0n, blocks, wfun, record_every=hist_every)
    viol = 0
    for i, Xh in enumerate(hist):
        t_rec = (i + 1)*hist_every*2/3600
        l = int(round(t_rec*240)) - 1
        b = tr[l]
        viol += int(np.sum(Xh[:, :3].sum(1) > b['n1u'] + 1e-9) + np.sum(Xh[:, 3:6].sum(1) > b['n2u'] + 1e-9) + np.sum(Xh[:, 6] > b['zu'] + 1e-9))
    out[name] = dict(certified=res['accepted'], n1_60_bound=round(100*res['service'][0]['upper'], 1),
                     n1_60_sim_max=round(100*X[:, :3].sum(1).max(), 1), queue_bound=round(100*res['max_queue_upper'], 1),
                     queue_sim_max=round(100*mx['z'].max(), 1), tts_bound=round(100*res['tts_upper'], 1),
                     tts_sim_max=round(100*tts.max(), 1), per_minute_bound_violations=viol, samples=m)
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out_soundness.json'), 'w'), indent=1)
