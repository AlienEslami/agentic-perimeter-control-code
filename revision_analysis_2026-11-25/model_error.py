import os
HERE = os.path.dirname(os.path.abspath(__file__))

import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, json, verify2 as V, run2, sim
rng = np.random.default_rng(11)
rows = []
def blocks_of(name):
    c = run2.cmds(name); return [(0.0, 1/12, np.array(c[0])), (1/12, 1.0 + 1e-9, np.array(c[1]))]
for name in ['0.65', 'backup']:
    for eps in [0.0, 0.01, 0.02, 0.03, 0.05, 0.075, 0.10]:
        res = V.check_plan(run2.Lt @ run2.X0, run2.Lt @ np.diag(run2.DX), blocks_of(name), wbar=6.0, epsG=eps, epsD=eps,
                           service=[(1.0, run2.N1ROW, 33.0)])
        # simulated worst over the 9-plant grid {1-eps,1,1+eps}^2 (same scaling for both regions) x corners x w extremes
        m = 256
        U = np.sign(2*rng.random((m, 7)) - 1); X0n = (run2.Lt @ (run2.X0 + U*run2.DX).T).T
        wsig = np.where(np.arange(m) % 2 == 0, 6.0, -6.0)
        worst = 0.0; worstq = 0.0
        for sG in (1 - eps, 1.0, 1 + eps):
            for sd in (1 - eps, 1.0, 1 + eps):
                X, mx, tts, _ = sim.simulate(X0n, blocks_of(name), lambda t: wsig, sG=(sG, sG), sd=sd, dt=4/3600)
                worst = max(worst, X[:, :3].sum(1).max()); worstq = max(worstq, mx['z'].max())
        rows.append(dict(plan='repair 0.65' if name == '0.65' else name, eps=eps, certified=res['accepted'], reason=res['reason'],
                         n1_60_bound=round(100*res['service'][0]['upper'], 1) if res['service'] else None,
                         n1_60_sim_worst=round(100*worst, 1), queue_bound=round(100*res['max_queue_upper'], 1),
                         queue_sim_worst=round(100*worstq, 1),
                         tts_bound=round(100*res['tts_upper'], 1) if res['accepted'] else None))
        print(json.dumps(rows[-1]), flush=True)
json.dump(rows, open(os.path.join(HERE, 'out_model_error.json'), 'w'), indent=1)
