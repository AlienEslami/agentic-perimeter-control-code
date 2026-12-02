import sys, json, time
import numpy as np
import verify2 as V
# x-coordinates (n1,n2,n11,n22,n10,n20,z) -> destination coordinates (n11,n12,n10,n22,n21,n20,z)
Lt = np.array([[0,0,1,0,0,0,0],[1,0,-1,0,-1,0,0],[0,0,0,0,1,0,0],[0,0,0,1,0,0,0],[0,1,0,-1,0,-1,0],[0,0,0,0,0,1,0],[0,0,0,0,0,0,1.]])
import os
INPUTS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'inputs.json')))
_C = INPUTS['congested']
X0 = np.array(_C['x0'], float); DX = np.array(_C['half_widths'], float)
PLANS = {'proposal': _C['proposal'], 'backup': _C['backup']}
N1ROW = [1, 1, 1, 0, 0, 0, 0]
def cmds(name):
    if name in PLANS: return PLANS[name]
    lam = float(name); p, b = np.array(PLANS['proposal']), np.array(PLANS['backup'])
    return ((1 - lam)*p + lam*b).tolist()
def run(name, wbar, eG=0.0, eD=0.0, dscale=1.0, limit=33.0):
    c = cmds(name)
    blocks = [(0.0, 1/12, np.array(c[0])), (1/12, 1.0 + 1e-9, np.array(c[1]))]
    t0 = time.time()
    res = V.check_plan(Lt @ X0, Lt @ np.diag(DX*dscale), blocks, wbar=wbar, epsG=eG, epsD=eD, service=[(1.0, N1ROW, limit)])
    return dict(plan=name, wbar_vehh=100*wbar, epsG=eG, epsD=eD, dx_scale=dscale, seconds=round(time.time() - t0, 1),
                accepted=res['accepted'], reason=res['reason'],
                n1_deadline_upper=[round(100*s['upper'], 1) for s in res['service']],
                max_queue_upper=round(100*res['max_queue_upper'], 1), n_upper=[round(100*x, 1) for x in res['n_upper']],
                tts_upper_vehh=round(100*res['tts_upper'], 1), min_class_lower=round(100*res['min_class_lower'], 1),
                branches=sorted(res['branches']))
if __name__ == '__main__':
    wbar = float(sys.argv[1]); eG = float(sys.argv[2]); eD = float(sys.argv[3])
    for name in sys.argv[4].split(','):
        print(json.dumps(run(name, wbar, eG, eD, float(sys.argv[5]) if len(sys.argv) > 5 else 1.0)), flush=True)
