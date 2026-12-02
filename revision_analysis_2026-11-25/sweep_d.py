import os
HERE = os.path.dirname(os.path.abspath(__file__))

import sys, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run2
rows = []
for name in ['0.65', 'backup']:
    for sc in [1, 2, 4, 6, 8, 12, 16]:
        r = run2.run(name, 6.0, 0, 0, sc)
        rows.append(dict(plan=name, d_regional=25*sc, d_queue=10*sc, certified=r['accepted'], reason=r['reason'],
                         n1_60=r['n1_deadline_upper'], queue=r['max_queue_upper'], tts=r['tts_upper_vehh']))
        print(json.dumps(rows[-1]), flush=True)
json.dump(rows, open(os.path.join(HERE, 'out_sweep_d.json'), 'w'), indent=1)
