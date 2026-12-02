"""Refined check on the 80 unchanged full-scenario proposals (minute-20 settings), with our own matched simulations."""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, verify3 as V, run2, matched

INPUTS = json.load(open(os.path.join(HERE, 'inputs.json')))
M20 = INPUTS['minute20']; X0 = np.array(M20['x0'], float); t0 = M20['t0']
rows = []
for case in M20['grid']:
    cmds = np.array(case['commands']); w = case['d_veh']/100; DX = np.r_[[w]*7]
    blocks = [(t0, t0 + 1/12, cmds[0]), (t0 + 1/12, 1.0 + 1e-9, cmds[1])]
    fk = dict(amp=case['amp'], dur=case['dur']); eta = case['eta_veh']/100
    t = time.time()
    r = V.check_plan(run2.Lt @ X0, run2.Lt @ np.diag(DX), blocks, wbar=case['wbar_vehh']/100, t0=t0, T_end=1.0,
                     service=[(1.0, run2.N1ROW, eta)], forecast_kw=fk)
    sec = time.time() - t
    ms = matched.run(X0, DX, blocks, Lt=run2.Lt, wbar=case['wbar_vehh']/100, t0=t0, fk=fk, dt=10/3600, n1_limit=eta)
    rows.append(dict(id=case['id'], p=case['p'], d=case['d_veh'], wbar=case['wbar_vehh'], eta=case['eta_veh'],
                     base_signed_certified=case['base_signed_certified'], base_n1=case['base_n1_upper_veh'],
                     refined_certified=r['accepted'], refined_n1=round(100*r['service'][0]['upper'], 1) if r['service'] else None,
                     reason=r['reason'], sampled_n1_max=ms['final_n1']['max'], sampled_both=ms['both'], sec=round(sec, 1)))
    print(json.dumps(rows[-1]), flush=True)
json.dump(rows, open(os.path.join(HERE, 'out_recheck_grid.json'), 'w'), indent=1)
both = [r for r in rows if r['base_signed_certified'] and r['refined_certified']]
gb = sorted(r['base_n1'] - r['sampled_n1_max'] for r in both); gr = sorted(r['refined_n1'] - r['sampled_n1_max'] for r in both)
med = lambda a: (a[len(a)//2] + a[(len(a) - 1)//2])/2
print(json.dumps(dict(base_signed=sum(r['base_signed_certified'] for r in rows), refined=sum(r['refined_certified'] for r in rows),
      both=len(both), refined_only=[r['id'] for r in rows if r['refined_certified'] and not r['base_signed_certified']],
      base_only=sum(r['base_signed_certified'] and not r['refined_certified'] for r in rows),
      median_gap_base=round(med(gb), 1), median_gap_refined=round(med(gr), 1),
      all_sampled_pass=all(r['sampled_both'] == 640 for r in rows))))
