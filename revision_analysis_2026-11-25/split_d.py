import os
HERE = os.path.dirname(os.path.abspath(__file__))

import sys, json, time, itertools; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, verify3 as V, run2, run3, sim
def certify_split(name, sc, k, dims=(0, 1, 2, 3)):
    """Subdivide the x-box (scaled by sc) into k pieces along the given x-coordinates; all pieces must pass."""
    DX = run2.DX*sc; t = time.time(); worst = dict(n1=-1, q=-1, tts=-1); cnt = 0
    for idx in itertools.product(range(k), repeat=len(dims)):
        c = run2.X0.copy(); r = DX.copy()
        for d_, i in zip(dims, idx):
            lo = run2.X0[d_] - DX[d_]; w = 2*DX[d_]/k
            c[d_] = lo + (i + 0.5)*w; r[d_] = w/2
        res = V.check_plan(run2.Lt @ c, run2.Lt @ np.diag(r), run3.blocks_of(name), wbar=6.0, service=[(1.0, run2.N1ROW, 33.0)])
        cnt += 1
        if not res['accepted']: return dict(certified=False, reason=res['reason'], boxes_tried=cnt, sec=round(time.time() - t, 1))
        worst['n1'] = max(worst['n1'], res['service'][0]['upper']); worst['q'] = max(worst['q'], res['max_queue_upper']); worst['tts'] = max(worst['tts'], res['tts_upper'])
    return dict(certified=True, boxes=cnt, n1_60=round(100*worst['n1'], 1), queue=round(100*worst['q'], 1), tts=round(100*worst['tts'], 1), sec=round(time.time() - t, 1))
def sampled(name, sc, m=2000, seed=3):
    rng = np.random.default_rng(seed)
    U = 2*rng.random((m, 7)) - 1; U[: m//2] = np.sign(U[: m//2])
    X0n = (run2.Lt @ (run2.X0 + U*run2.DX*sc).T).T
    X0n = np.maximum(X0n, 0)
    pieces = rng.choice([-6.0, 6.0], size=(m, 61)); pieces[:300] = 6.0
    X, mx, tts, _ = sim.simulate(X0n, run3.blocks_of(name), lambda t: pieces[:, min(int(t*60), 60)], dt=4/3600)
    n1 = X[:, :3].sum(1)
    return dict(n1_60_max=round(100*n1.max(), 1), queue_max=round(100*mx['z'].max(), 1), deadline_violations=int((n1 > 33).sum()),
                queue_violations=int((mx['z'] > 20).sum()), samples=m)
if __name__ == '__main__':
    out = []
    for sc, k in [(2, 2), (4, 2), (4, 3)]:
        r = certify_split('0.65', sc, k); out.append(dict(plan='repair 0.65', d=25*sc, split=k, **r)); print(json.dumps(out[-1]), flush=True)
    for sc in [2, 4, 8, 16, 32]:
        r = sampled('0.65', sc); out.append(dict(plan='repair 0.65', d=25*sc, kind='sampled', **r)); print(json.dumps(out[-1]), flush=True)
    json.dump(out, open(os.path.join(HERE, 'out_split_d.json'), 'w'), indent=1)
