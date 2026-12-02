import os
HERE = os.path.dirname(os.path.abspath(__file__))

import sys, json, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, model as M, run2, run3, verify3 as V
from ia import up
box = json.load(open(os.path.join(HERE, 'out_terminal.json')))
lo = np.array(box['box_lo_veh'])/100; hi = np.array(box['box_hi_veh'])/100
uT = np.array(box['terminal_input'])
res = V.check_plan(run2.Lt @ run2.X0, run2.Lt @ np.diag(run2.DX), run3.blocks_of('0.65'), wbar=6.0, service=[(1.0, run2.N1ROW, 33.0)])
term = res['terminal']; c = np.array(term['center']); G1 = np.hstack([np.array(term['Gamma']), np.diag(term['rrem'])])
zonly = (np.abs(G1[:6]).sum(0) == 0) & (np.abs(G1[6]) > 0)
gz = float(up(np.abs(G1[6, zonly]).sum()))
Gr = G1[:, ~zonly]
print('z-only columns', int(zonly.sum()), 'merged z radius (veh)', round(100*gz, 1), 'other z content', np.abs(Gr[6]).sum())
def transition(k, T2=2.0):
    worst = dict(n1=-1, n2=-1, z=-1); allin = True; t0 = time.time()
    for j in range(k):
        cz = -gz + (2*j + 1)*gz/k; rz = gz/k
        cj = c.copy(); cj[6] += cz
        Gj = np.hstack([Gr, np.eye(7)[:, [6]]*rz])
        r2 = V.check_plan(cj, Gj, [(1.0, 100.0, uT)], wbar=6.0, t0=1.0, T_end=T2)
        if not r2['accepted']: return dict(ok=False, piece=j, reason=r2['reason'])
        t2 = r2['terminal']; cc = np.array(t2['center']); rad = np.abs(np.array(t2['Gamma'])).sum(1) + np.array(t2['rrem'])
        allin &= bool(np.all(cc - rad >= lo) and np.all(cc + rad <= hi))
        worst['n1'] = max(worst['n1'], r2['n_upper'][0]); worst['n2'] = max(worst['n2'], r2['n_upper'][1]); worst['z'] = max(worst['z'], r2['max_queue_upper'])
    return dict(ok=True, pieces=k, T2=T2, all_inside_box=allin, n1_max=round(100*worst['n1'], 1), n2_max=round(100*worst['n2'], 1),
                queue_max=round(100*worst['z'], 1), sec=round(time.time() - t0, 1))
outs = []
for k, T2 in [(8, 2.0), (16, 2.0), (16, 2.5), (32, 2.5)]:
    r = transition(k, T2); print(json.dumps(r), flush=True); outs.append(r)
    if r.get('ok') and r.get('all_inside_box'): break
box['transition_pieces'] = outs
json.dump(box, open(os.path.join(HERE, 'out_terminal.json'), 'w'), indent=1)
