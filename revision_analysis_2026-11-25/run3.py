import os
HERE = os.path.dirname(os.path.abspath(__file__))

import sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import verify3 as V, model_aug as MA, run2
def blocks_of(name):
    c = run2.cmds(name); return [(0.0, 1/12, np.array(c[0])), (1/12, 1.0 + 1e-9, np.array(c[1]))]
def certify(name, wbar=6.0, epsG=0.0, epsD=0.0, dscale=1.0, limit=33.0, tv=0.0):
    """Constant model error |s_i-1|<=epsG, |sd-1|<=epsD as generators; tv adds time-varying MFD error bound."""
    x0 = np.r_[run2.Lt @ run2.X0, 1.0, 1.0, 1.0]
    G0 = np.zeros((10, 10)); G0[:7, :7] = run2.Lt @ np.diag(run2.DX*dscale)
    G0[7, 7] = epsG; G0[8, 8] = epsG; G0[9, 9] = epsD
    G0 = G0[:, np.abs(G0).sum(0) > 0]
    t = time.time()
    res = V.check_plan(x0, G0, blocks_of(name), wbar=wbar, epsG=tv, mdl=MA, service=[(1.0, run2.N1ROW, limit)])
    return res, time.time() - t
if __name__ == '__main__':
    for name in sys.argv[1].split(','):
        for e in [float(v) for v in sys.argv[2].split(',')]:
            res, sec = certify(name, epsG=e, epsD=e)
            print(json.dumps(dict(plan=name, eps=e, certified=res['accepted'], reason=res['reason'], sec=round(sec, 1),
                  n1_60=[round(100*s['upper'], 1) for s in res['service']], queue=round(100*res['max_queue_upper'], 1),
                  tts=round(100*res['tts_upper'], 1))), flush=True)
