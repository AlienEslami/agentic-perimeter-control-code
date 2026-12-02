"""Recompute every number cited from this package in the revised manuscript; writes final_results.json.
Needs only inputs.json (plan coefficients, states and the published base-check bounds)."""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, run2, run3, run4, matched

INPUTS = json.load(open(os.path.join(HERE, 'inputs.json')))
out = {}; t = time.time()
for name, key in [('0.65', 'repair'), ('backup', 'backup'), ('proposal', 'proposal')]:
    if key != 'proposal':
        r = run2.run(name, run2._C['wbar'])
        out[f'refined_{key}'] = dict(certified=r['accepted'], n1_deadline_upper=r['n1_deadline_upper'][0], queue_upper=r['max_queue_upper'],
                                     regional_upper=r['n_upper'], tts_upper=r['tts_upper_vehh'], min_class_lower=r['min_class_lower'], seconds=r['seconds'])
    out[f'matched640_{key}'] = matched.run(run2.X0, run2.DX, run3.blocks_of(name), Lt=run2.Lt, wbar=run2._C['wbar'], n1_limit=run2._C['deadline'])
out['base_check_from_published_certificates'] = INPUTS['congested']['base_check']
out['model_error_repair_1pct'] = run4.certify_eps('0.65', 0.01, 8)
out['model_error_repair_2pct'] = run4.certify_eps('0.65', 0.02, 16, 4)
out['model_error_backup_1pct'] = run4.certify_eps('backup', 0.01, 8)
out['seconds_total'] = round(time.time() - t, 1)
json.dump(out, open(os.path.join(HERE, 'final_results.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
