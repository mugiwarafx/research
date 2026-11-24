# UR5 Phase 2: timing

Machine: ec2-xeon-2cpu-8gb, Intel(R) Xeon(R) Platinum 8259CL CPU @ 2.50GHz, Amazon EC2 t3.large, 2 logical CPUs, pinned to [1], Python 3.13.12. Started 2026-11-24 02:48:43 +0000.
Quiet check before timing: readings [0.003], limit 0.05, quiet = True.
Libraries: {'pyfuzzylite': '7.1.1', 'numpy': '2.3.5'}. Parameters: {'ROWS': 300, 'REPEATS': 24, 'LEAN_PASSES': 20, 'RANDOM_VECTORS': 2000, 'JOINTS': [], 'SEED': 20261118, 'CHECK_SEED': 20261123, 'TIMED_RECORDING': 'HalfSpeed_payload1.6lb_2', 'REL_TOL': 1e-09, 'EXACT_TOL': 1e-12, 'NODES': 241, 'RESOLUTION': 240, 'firing_threshold': 0.0, 'bootstrap_resamples': 10000}. The orders of the variants are in phase2.json.
Timed rows: 300 consecutive rows of HalfSpeed_payload1.6lb_2 from row 3570 of 7441, normalised with the P99 gains of HalfSpeed_payload1.6lb_1.

Closed forms of the sampled sums against brute force: passed = True ({'m=20': {'nodes': 3.552713678800501e-15, 'midpoints': 3.552713678800501e-15}, 'm=40': {'nodes': 7.105427357601002e-15, 'midpoints': 7.105427357601002e-15}}).
Closed forms on 2000 random activation vectors per layout (largest gap, share of the range): passed = True ({'passino': {'vectors': 2000, 'nodes_vs_numpy_engine': 1.7763568394002506e-16, 'midpoints_vs_midpoint_rule': 1.924386576016938e-15, 'continuous_vs_exact': 1.1842378929335003e-16}, 'interior': {'vectors': 2000, 'nodes_vs_numpy_engine': 1.7763568394002506e-16, 'midpoints_vs_midpoint_rule': 1.1250259982868252e-15, 'continuous_vs_exact': 5.921189464667501e-17}}).

Joints timed: ['J1', 'J2', 'J3', 'J4', 'J5'], 300 rows each. Cells that failed a required output check: none.

Tables: median over joints, lowest and highest joint in brackets. Times are per inference, in microseconds. "Closed form over exit" above 1 means the closed form is faster than the early exit.

## passino layout, pyfuzzylite, Centroid 240

| Core share | Exit share | Sampled | Exit | Overlap | Overlap_cont | Exit speed-up | Overlap speed-up | Closed form over exit | Cells with interval of closed over exit above 1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 1.0% [0.0, 9.7] | 7418.6 [7177.1, 7762.9] | 7453.7 [6678.4, 7904.8] | 89.0 [84.9, 90.9] | 87.4 [84.1, 87.8] | 1.01x [0.98, 1.07] | 84.55x [81.68, 87.34] | 83.70x [76.01, 88.48] | 5 of 5 |
| 0.25 | 14.3% [12.7, 20.0] | 5736.3 [5554.2, 5843.5] | 5265.6 [5008.6, 5405.4] | 83.2 [81.9, 87.5] | 82.0 [79.2, 86.5] | 1.09x [1.06, 1.15] | 67.55x [66.82, 69.52] | 62.23x [58.56, 64.98] | 5 of 5 |
| 0.50 | 36.7% [33.0, 40.3] | 4434.3 [4151.1, 4632.6] | 3494.8 [3103.1, 3657.7] | 83.9 [80.8, 85.9] | 83.3 [79.1, 84.2] | 1.29x [1.26, 1.34] | 52.82x [51.38, 55.24] | 41.33x [38.41, 43.62] | 5 of 5 |
| 0.75 | 65.3% [60.3, 75.3] | 3483.8 [3164.9, 3713.5] | 1728.2 [1199.2, 2031.9] | 80.2 [78.1, 83.7] | 80.6 [77.4, 81.4] | 2.02x [1.83, 2.64] | 44.21x [40.25, 44.85] | 21.09x [15.25, 24.28] | 5 of 5 |

## passino layout, NumPy engine, 241 points

| Core share | Exit share | Sampled | Exit | Overlap | Overlap_cont | Exit speed-up | Overlap speed-up | Closed form over exit | Cells with interval of closed over exit above 1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 1.0% [0.0, 9.7] | 19.5 [16.8, 20.5] | 19.8 [16.9, 20.7] | 6.8 [6.6, 7.2] | 5.8 [5.6, 5.9] | 1.00x [0.94, 1.00] | 2.85x [2.53, 2.86] | 2.85x [2.54, 3.03] | 5 of 5 |
| 0.25 | 14.3% [12.7, 20.0] | 17.9 [16.6, 18.3] | 16.9 [15.4, 17.2] | 6.2 [6.0, 6.4] | 5.3 [5.1, 5.4] | 1.07x [1.03, 1.08] | 2.84x [2.70, 2.94] | 2.73x [2.50, 2.77] | 5 of 5 |
| 0.50 | 36.7% [33.0, 40.3] | 16.4 [14.8, 16.6] | 13.8 [12.6, 14.7] | 5.7 [5.5, 5.9] | 5.1 [4.7, 5.1] | 1.17x [1.11, 1.20] | 2.85x [2.53, 2.96] | 2.47x [2.16, 2.56] | 5 of 5 |
| 0.75 | 65.3% [60.3, 75.3] | 14.2 [13.3, 14.9] | 9.6 [8.5, 10.5] | 5.1 [5.0, 5.2] | 4.7 [4.6, 4.8] | 1.44x [1.41, 1.67] | 2.82x [2.58, 2.90] | 1.84x [1.69, 2.02] | 5 of 5 |

## interior layout, pyfuzzylite, Centroid 240

| Core share | Exit share | Sampled | Exit | Direct | Exit speed-up | Direct speed-up | Closed form over exit | Cells with interval of closed over exit above 1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 1.0% [0.0, 9.7] | 7346.2 [7242.4, 7735.0] | 7317.2 [6764.6, 7565.2] | 86.7 [84.5, 90.1] | 1.02x [0.99, 1.07] | 85.68x [83.51, 86.96] | 83.40x [80.03, 88.06] | 5 of 5 |
| 0.25 | 14.3% [12.7, 20.0] | 5703.7 [5451.0, 5788.1] | 5242.2 [4923.4, 5289.3] | 85.7 [84.5, 88.1] | 1.09x [1.07, 1.14] | 66.02x [63.29, 67.90] | 59.53x [57.77, 62.40] | 5 of 5 |
| 0.50 | 36.7% [33.0, 40.3] | 4318.4 [4166.7, 4541.5] | 3397.3 [3113.8, 3693.0] | 81.3 [79.0, 83.4] | 1.26x [1.23, 1.34] | 53.11x [52.27, 54.57] | 41.33x [39.42, 44.38] | 5 of 5 |
| 0.75 | 65.3% [60.3, 75.3] | 3436.0 [3113.0, 3550.1] | 1652.6 [1183.1, 1917.1] | 78.9 [78.3, 82.5] | 2.06x [1.85, 2.63] | 42.67x [39.75, 45.14] | 20.52x [15.11, 24.39] | 5 of 5 |

## interior layout, NumPy engine, 241 points

| Core share | Exit share | Sampled | Exit | Direct | Exit speed-up | Direct speed-up | Closed form over exit | Cells with interval of closed over exit above 1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 1.0% [0.0, 9.7] | 19.6 [18.1, 21.0] | 20.4 [17.1, 22.1] | 6.1 [6.0, 6.2] | 0.95x [0.95, 1.06] | 3.22x [3.02, 3.43] | 3.32x [2.84, 3.60] | 5 of 5 |
| 0.25 | 14.3% [12.7, 20.0] | 17.5 [16.6, 18.4] | 16.9 [14.7, 17.2] | 5.7 [5.4, 5.7] | 1.06x [1.01, 1.13] | 3.09x [2.99, 3.32] | 2.97x [2.65, 3.14] | 5 of 5 |
| 0.50 | 36.7% [33.0, 40.3] | 15.9 [14.2, 16.3] | 13.9 [12.3, 14.6] | 5.2 [5.1, 5.6] | 1.16x [1.11, 1.20] | 2.99x [2.74, 3.06] | 2.59x [2.37, 2.72] | 5 of 5 |
| 0.75 | 65.3% [60.3, 75.3] | 14.0 [13.2, 14.7] | 9.9 [8.5, 10.0] | 4.9 [4.7, 5.0] | 1.46x [1.39, 1.58] | 2.85x [2.69, 2.97] | 1.99x [1.80, 2.06] | 5 of 5 |

## Largest output gaps over all joints (share of the output range)

| Layout | Core share | Engine | Exit vs sampled | Closed form vs sampled | Continuous closed form vs sampled |
| --- | --- | --- | --- | --- | --- |
| passino | 0.00 | pyfuzzylite | 4.1e-16 | 1.6e-15 | 1.9e-05 |
| passino | 0.00 | numpy | 1.2e-16 | 1.8e-16 | 2.3e-05 |
| passino | 0.25 | pyfuzzylite | 3.6e-16 | 1.5e-15 | 1.7e-05 |
| passino | 0.25 | numpy | 5.9e-17 | 1.5e-16 | 2.0e-05 |
| passino | 0.50 | pyfuzzylite | 3.6e-16 | 1.4e-15 | 1.4e-05 |
| passino | 0.50 | numpy | 5.9e-17 | 1.8e-16 | 1.6e-05 |
| passino | 0.75 | pyfuzzylite | 4.7e-16 | 1.1e-15 | 1.1e-05 |
| passino | 0.75 | numpy | 5.9e-17 | 1.2e-16 | 2.2e-05 |
| interior | 0.00 | pyfuzzylite | 2.4e-16 | 1.0e-15 | — |
| interior | 0.00 | numpy | 1.2e-16 | 1.8e-16 | — |
| interior | 0.25 | pyfuzzylite | 2.4e-16 | 9.5e-16 | — |
| interior | 0.25 | numpy | 5.9e-17 | 1.2e-16 | — |
| interior | 0.50 | pyfuzzylite | 2.4e-16 | 1.2e-15 | — |
| interior | 0.50 | numpy | 5.9e-17 | 1.2e-16 | — |
| interior | 0.75 | pyfuzzylite | 1.8e-16 | 8.3e-16 | — |
| interior | 0.75 | numpy | 1.2e-16 | 1.2e-16 | — |

Continuous closed form against exact arithmetic on the timed rows: largest gap 1.2e-16 of the range.

## What else the machine did during the timed repeats

- 120 repeats. Share of the wall time this process was on a CPU: median 100.0%, lowest 99.8%.
- cpu: busy median 50.3%, highest 54.7%; steal median 2.56%, highest 5.43%.
- cpu0: busy median 0.6%, highest 9.4%; steal median 0.08%, highest 0.27%.
- cpu1: busy median 100.0%, highest 100.0%; steal median 5.05%, highest 10.63%.
- Blocks in which the process was off the CPU for more than 2% of the time: 5 of 6720.
