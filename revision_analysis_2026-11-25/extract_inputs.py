"""One-time provenance step: copy the plan coefficients, states and published base-check results needed by this
package from the original study records into inputs.json. After this, no script needs the original code or records.

Usage: python extract_inputs.py /path/to/original/Code   (records unpacked under benchmarks/)
"""
import json, os, sys, glob

def main(repo):
    B = lambda *p: os.path.join(repo, 'benchmarks', *p)
    out = dict(units='state in 100 vehicles, time in hours, rates in 100 veh/h',
               state_order_x=['n1', 'n2', 'n11', 'n22', 'n10', 'n20', 'z'],
               source='Eslami and Yu study records, release paper-2026-11-17')
    prop = json.load(open(B('congested_recovery_2026-11-10', 'results', 'proposal_planning.json')))
    proto = json.load(open(B('reviewer_strengthening_2026-11-11', 'arrival_extension_protocol.json')))
    job = next(j for j in proto['jobs'] if j['id'] == 'arrival_w600_lambda1.0')
    out['congested'] = dict(x0=job['center'], half_widths=job['width'], wbar=job['w']/100, deadline=job['deadline']/100,
                            block_end_h=[1/12, 1.0], forecast=dict(amp=job['amplitude'], dur=job['event_duration']),
                            proposal=prop['commands'], backup=job['commands'], repair_weight=0.65)
    base = {}
    for lam, key in (('0.65', 'repair'), ('1.0', 'backup')):
        c = json.load(open(B('reviewer_strengthening_2026-11-11', 'full_certificates', f'arrival_w600_lambda{lam}.json')))['certificate']
        tts = sum((s['right_h'] - s['left_h'])*((100 - s['continuous_constraint_margins_lower'][9]) + (100 - s['continuous_constraint_margins_lower'][10])
                  + (20 - s['continuous_constraint_margins_lower'][11])) for s in c['interval_steps'])
        base[key] = dict(n1_deadline_upper_veh=round(100*c['service_check_results'][0]['upper'], 1),
                         queue_upper_veh=round(100*(20 - c['continuous_constraint_margins_lower']['exterior_queue_upper']), 1),
                         tts_upper_from_interval_margins_vehh=round(100*tts, 1))
    out['congested']['base_check'] = base
    anchor = json.load(open(B('reusable_perimeter_suite_2026-09-26', 'anchor.json')))
    grid = []
    for f in sorted(glob.glob(B('reusable_perimeter_suite_2026-09-26', 'results', 'full_scenario', '*.json'))):
        d = json.load(open(f)); ct = d['contract']; pol = d['policies'].get('full_scenario_mpc')
        if pol is None: continue
        sv = pol['certificate'].get('service_check_results') or []
        grid.append(dict(id=ct['id'], p=ct['weight'], d_veh=ct['width_vehicles'], wbar_vehh=ct['residual_veh_h'], eta_veh=ct['deadline_vehicles'],
                         amp=ct['amplitude'], dur=ct['duration_h'], commands=pol['commands'],
                         base_signed_certified=bool(pol['certificate'].get('accepted')),
                         base_n1_upper_veh=round(100*sv[0]['upper'], 1) if sv and sv[0].get('upper') is not None else None))
    out['minute20'] = dict(t0=1/3, x0=anchor['center'], block_end_h=[1/3 + 1/12, 1.0], grid=grid)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'inputs.json'), 'w'), indent=1)
    print('wrote inputs.json with', len(grid), 'grid cases')

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('PERIMETER_REPO', '..'))
