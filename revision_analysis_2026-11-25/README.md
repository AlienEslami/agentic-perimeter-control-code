# Revision analysis code (2026-11-25)

This folder is a self-contained implementation of the model, verification and simulations behind the new results in the manuscript submitted to Transportation Research Part B on 2 December 2026:

- Section 6.4, "Tightness, model error and limits of certification"
- Appendix C, "Numerical Implementation of the Verification Method" (refined check)
- Appendix E, "Continuation Beyond Plan End Time" (computable terminal box)
- Appendix G, "Additional Numerical Results" (refined check on the regional-priority settings)

It re-implements the following from the equations in the manuscript:

- the two-region MFD model with an exterior queue
- the signed-generator check with the Remark 3 refinements
- constant model-parameter error (Proposition 4)
- the terminal-box test (Proposition 8)
- the 640 matched simulations

It does not import or run the original study code. It reproduces that study's sampled results exactly. For example, for the repaired congested plan: largest Region-1 count at minute 60 = 1790.0, largest queue = 1973.4, largest total time spent = 7519.8 veh-h, and 320/640 runs meet both requirements for the proposal.

## Inputs

`inputs.json` contains everything the scripts need:

- plan coefficients
- initial states and bounds
- the 80 regional-priority settings
- the published base-check bounds used for comparison in Table 5

`extract_inputs.py` created it once from the original study records, and it is kept only for provenance. No other script reads those records.

## Requirements

Python 3.11 or later and `numpy`. Run every script from this folder, for example `python final_results.py`.

## Scripts

| Script | What it does | Output | Manuscript |
|---|---|---|---|
| `ia.py`, `model.py`, `model_aug.py`, `sim.py` | Outward-rounded interval arithmetic; seven-state model; model with parameters (s1, s2, sd); vectorized RK4 simulator | - | Sec. 2.2 |
| `verify2.py`, `verify3.py` | Signed-generator check with the Remark 3 refinements (`verify3` supports the parameter-augmented model and start times other than 0) | - | Prop. 3, Prop. 4, Remark 3, App. C |
| `matched.py` | 128 initial-box corners x 5 arrival-error profiles | - | Sec. 6.1 |
| `run2.py`, `run3.py`, `run4.py` | Congested two-region case: nominal check, and constant model-parameter error with sub-box splitting | stdout | Table 5, Sec. 6.4 |
| `final_results.py` | Recomputes Table 5 and the model-error results in one run (about 4 minutes) | `final_results.json` | Table 5, Sec. 6.4 |
| `soundness.py` | 3000 extra simulations per plan, checked against per-minute bounds | `out_soundness.json` | Sec. 6.4 |
| `model_error.py` | Simulated worst cases for perturbed plants, plus a time-varying-error check | `out_model_error.json` | Sec. 6.4 |
| `sweep_d.py`, `split_d.py` | Initial-error scaling: certification and sampled feasibility | `out_sweep_d.json`, `out_split_d.json` | Sec. 6.4 |
| `recheck_grid.py` | Refined check and matched simulations for the 80 full-scenario proposals | `out_recheck_grid.json` | Sec. 6.4, App. G |
| `terminal_box.py` | Weighted invariant box for the terminal input | `out_terminal.json` | App. E |
| `terminal_transition_attempt.py` | Attempted certification of the minute-60 set's transition into the box (inconclusive, as stated in App. E) | appends to `out_terminal.json` | App. E |

## How rigorous it is

Acceptance quantities are rounded outward in two ways:

- one-ulp `nextafter` widening of every interval operation
- explicit gamma_n bounds for floating-point matrix products, plus tail bounds for every truncated Taylor series

Soundness has been checked empirically. In 3000 extra simulations per plan, no state left its certified bound. The rounding has not yet had an independent audit.

## Units

Internally, states use units of 100 vehicles and time is in hours. Reported values are in vehicles and veh-h.
