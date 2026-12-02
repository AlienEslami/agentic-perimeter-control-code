import os
HERE = os.path.dirname(os.path.abspath(__file__))

import sys, json, time, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import verify3 as V, model_aug as MA, run2, run3

def certify_box(name, sG_rng, sd_rng, wbar=6.0, dscale=1.0, limit=33.0, x_split=None):
    """Certify for constant common MFD scale in sG_rng and demand scale in sd_rng (closed intervals)."""
    cG, rG = 0.5*(sG_rng[0] + sG_rng[1]), 0.5*(sG_rng[1] - sG_rng[0])
    cD, rD = 0.5*(sd_rng[0] + sd_rng[1]), 0.5*(sd_rng[1] - sd_rng[0])
    x0 = np.r_[run2.Lt @ run2.X0, cG, cG, cD]
    cols = [np.r_[run2.Lt @ (np.eye(7)[k]*run2.DX[k]*dscale), 0, 0, 0] for k in range(7)]
    if rG > 0: cols.append(np.r_[np.zeros(7), rG, rG, 0])
    if rD > 0: cols.append(np.r_[np.zeros(7), 0, 0, rD])
    G0 = np.array(cols).T
    return V.check_plan(x0, G0, run3.blocks_of(name), wbar=wbar, mdl=MA, service=[(1.0, run2.N1ROW, limit)])

def certify_eps(name, eps, pieces=1, pieces_d=None, **kw):
    edges = np.linspace(1 - eps, 1 + eps, pieces + 1)
    pd_ = pieces if pieces_d is None else pieces_d
    edges_d = np.linspace(1 - eps, 1 + eps, pd_ + 1)
    worst = dict(n1=-np.inf, q=-np.inf, tts=-np.inf); t = time.time()
    for i, j in itertools.product(range(pieces), range(pd_)):
        res = certify_box(name, (edges[i], edges[i + 1]), (edges_d[j], edges_d[j + 1]), **kw)
        if not res['accepted']:
            return dict(certified=False, reason=res['reason'], piece=(i, j), sec=round(time.time() - t, 1))
        worst['n1'] = max(worst['n1'], res['service'][0]['upper']); worst['q'] = max(worst['q'], res['max_queue_upper'])
        worst['tts'] = max(worst['tts'], res['tts_upper'])
    return dict(certified=True, n1_60=round(100*worst['n1'], 1), queue=round(100*worst['q'], 1), tts=round(100*worst['tts'], 1),
                sec=round(time.time() - t, 1), boxes=pieces*pd_)

if __name__ == '__main__':
    for name in sys.argv[1].split(','):
        for e in [float(v) for v in sys.argv[2].split(',')]:
            for p in [int(v) for v in sys.argv[3].split(',')]:
                print(json.dumps(dict(plan=name, eps=e, pieces=p, **certify_eps(name, e, p))), flush=True)
