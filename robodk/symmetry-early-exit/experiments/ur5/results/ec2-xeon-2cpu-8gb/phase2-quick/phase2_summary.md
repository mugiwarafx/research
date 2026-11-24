# UR5 Phase 2: timing (QUICK smoke run, not a result)

Machine: ec2-xeon-2cpu-8gb, Intel(R) Xeon(R) Platinum 8259CL CPU @ 2.50GHz, Amazon EC2 t3.large, 2 logical CPUs, pinned to [1], Python 3.13.12. Started 2026-11-24 02:43:54 +0000.
Quiet check before timing: readings [0.006], limit 0.05, quiet = True.
Libraries: {'pyfuzzylite': '7.1.1', 'numpy': '2.3.5'}. Parameters: {'ROWS': 60, 'REPEATS': 3, 'LEAN_PASSES': 5, 'RANDOM_VECTORS': 200, 'JOINTS': ['J1'], 'SEED': 20261118, 'CHECK_SEED': 20261123, 'TIMED_RECORDING': 'HalfSpeed_payload1.6lb_2', 'REL_TOL': 1e-09, 'EXACT_TOL': 1e-12, 'NODES': 241, 'RESOLUTION': 240, 'firing_threshold': 0.0, 'bootstrap_resamples': 10000}. The orders of the variants are in phase2.json.
Timed rows: 60 consecutive rows of HalfSpeed_payload1.6lb_2 from row 3690 of 7441, normalised with the P99 gains of HalfSpeed_payload1.6lb_1.

Closed forms of the sampled sums against brute force: passed = True ({'m=20': {'nodes': 3.552713678800501e-15, 'midpoints': 3.552713678800501e-15}, 'm=40': {'nodes': 7.105427357601002e-15, 'midpoints': 7.105427357601002e-15}}).
Closed forms on 200 random activation vectors per layout (largest gap, share of the range): passed = True ({'passino': {'vectors': 200, 'nodes_vs_numpy_engine': 1.1842378929335003e-16, 'midpoints_vs_midpoint_rule': 1.924386576016938e-15, 'continuous_vs_exact': 5.921189464667501e-17}, 'interior': {'vectors': 200, 'nodes_vs_numpy_engine': 1.1842378929335003e-16, 'midpoints_vs_midpoint_rule': 5.921189464667501e-16, 'continuous_vs_exact': 5.921189464667501e-17}}).

Joints timed: ['J1'], 60 rows each. Cells that failed a required output check: none.

Tables: median over joints, lowest and highest joint in brackets. Times are per inference, in microseconds. "Closed form over exit" above 1 means the closed form is faster than the early exit.

## passino layout, pyfuzzylite, Centroid 240

| Core share | Exit share | Sampled | Exit | Overlap | Overlap_cont | Exit speed-up | Overlap speed-up | Closed form over exit | Cells with interval of closed over exit above 1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 0.0% [0.0, 0.0] | 7738.0 [7738.0, 7738.0] | 7753.4 [7753.4, 7753.4] | 94.9 [94.9, 94.9] | 84.5 [84.5, 84.5] | 1.00x [1.00, 1.00] | 81.50x [81.50, 81.50] | 81.67x [81.67, 81.67] | 0 of 1 |
| 0.25 | 10.0% [10.0, 10.0] | 6199.9 [6199.9, 6199.9] | 5959.0 [5959.0, 5959.0] | 86.5 [86.5, 86.5] | 80.9 [80.9, 80.9] | 1.04x [1.04, 1.04] | 71.69x [71.69, 71.69] | 68.90x [68.90, 68.90] | 0 of 1 |
| 0.50 | 40.0% [40.0, 40.0] | 4761.0 [4761.0, 4761.0] | 3693.9 [3693.9, 3693.9] | 89.9 [89.9, 89.9] | 82.1 [82.1, 82.1] | 1.29x [1.29, 1.29] | 52.96x [52.96, 52.96] | 41.09x [41.09, 41.09] | 0 of 1 |
| 0.75 | 68.3% [68.3, 68.3] | 3566.4 [3566.4, 3566.4] | 1732.7 [1732.7, 1732.7] | 80.4 [80.4, 80.4] | 91.0 [91.0, 91.0] | 2.06x [2.06, 2.06] | 44.36x [44.36, 44.36] | 21.55x [21.55, 21.55] | 0 of 1 |

## passino layout, NumPy engine, 241 points

| Core share | Exit share | Sampled | Exit | Overlap | Overlap_cont | Exit speed-up | Overlap speed-up | Closed form over exit | Cells with interval of closed over exit above 1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 0.0% [0.0, 0.0] | 25.7 [25.7, 25.7] | 20.9 [20.9, 20.9] | 6.8 [6.8, 6.8] | 6.0 [6.0, 6.0] | 1.23x [1.23, 1.23] | 3.77x [3.77, 3.77] | 3.06x [3.06, 3.06] | 0 of 1 |
| 0.25 | 10.0% [10.0, 10.0] | 18.6 [18.6, 18.6] | 19.1 [19.1, 19.1] | 6.6 [6.6, 6.6] | 5.4 [5.4, 5.4] | 0.98x [0.98, 0.98] | 2.83x [2.83, 2.83] | 2.91x [2.91, 2.91] | 0 of 1 |
| 0.50 | 40.0% [40.0, 40.0] | 20.3 [20.3, 20.3] | 14.4 [14.4, 14.4] | 5.6 [5.6, 5.6] | 5.0 [5.0, 5.0] | 1.41x [1.41, 1.41] | 3.64x [3.64, 3.64] | 2.57x [2.57, 2.57] | 0 of 1 |
| 0.75 | 68.3% [68.3, 68.3] | 13.9 [13.9, 13.9] | 10.2 [10.2, 10.2] | 5.3 [5.3, 5.3] | 4.7 [4.7, 4.7] | 1.36x [1.36, 1.36] | 2.61x [2.61, 2.61] | 1.91x [1.91, 1.91] | 0 of 1 |

## interior layout, pyfuzzylite, Centroid 240

| Core share | Exit share | Sampled | Exit | Direct | Exit speed-up | Direct speed-up | Closed form over exit | Cells with interval of closed over exit above 1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 0.0% [0.0, 0.0] | 7942.6 [7942.6, 7942.6] | 7904.3 [7904.3, 7904.3] | 102.7 [102.7, 102.7] | 1.00x [1.00, 1.00] | 77.31x [77.31, 77.31] | 76.93x [76.93, 76.93] | 0 of 1 |
| 0.25 | 10.0% [10.0, 10.0] | 5934.4 [5934.4, 5934.4] | 5532.3 [5532.3, 5532.3] | 98.6 [98.6, 98.6] | 1.07x [1.07, 1.07] | 60.19x [60.19, 60.19] | 56.11x [56.11, 56.11] | 0 of 1 |
| 0.50 | 40.0% [40.0, 40.0] | 4542.9 [4542.9, 4542.9] | 3761.3 [3761.3, 3761.3] | 79.8 [79.8, 79.8] | 1.21x [1.21, 1.21] | 56.91x [56.91, 56.91] | 47.12x [47.12, 47.12] | 0 of 1 |
| 0.75 | 68.3% [68.3, 68.3] | 3288.5 [3288.5, 3288.5] | 1637.2 [1637.2, 1637.2] | 83.1 [83.1, 83.1] | 2.01x [2.01, 2.01] | 39.59x [39.59, 39.59] | 19.71x [19.71, 19.71] | 0 of 1 |

## interior layout, NumPy engine, 241 points

| Core share | Exit share | Sampled | Exit | Direct | Exit speed-up | Direct speed-up | Closed form over exit | Cells with interval of closed over exit above 1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 0.0% [0.0, 0.0] | 18.5 [18.5, 18.5] | 19.4 [19.4, 19.4] | 6.7 [6.7, 6.7] | 0.95x [0.95, 0.95] | 2.77x [2.77, 2.77] | 2.90x [2.90, 2.90] | 0 of 1 |
| 0.25 | 10.0% [10.0, 10.0] | 19.5 [19.5, 19.5] | 18.5 [18.5, 18.5] | 5.7 [5.7, 5.7] | 1.05x [1.05, 1.05] | 3.45x [3.45, 3.45] | 3.28x [3.28, 3.28] | 0 of 1 |
| 0.50 | 40.0% [40.0, 40.0] | 16.0 [16.0, 16.0] | 17.9 [17.9, 17.9] | 5.1 [5.1, 5.1] | 0.89x [0.89, 0.89] | 3.15x [3.15, 3.15] | 3.52x [3.52, 3.52] | 0 of 1 |
| 0.75 | 68.3% [68.3, 68.3] | 13.2 [13.2, 13.2] | 9.1 [9.1, 9.1] | 4.8 [4.8, 4.8] | 1.46x [1.46, 1.46] | 2.76x [2.76, 2.76] | 1.89x [1.89, 1.89] | 0 of 1 |

## Largest output gaps over all joints (share of the output range)

| Layout | Core share | Engine | Exit vs sampled | Closed form vs sampled | Continuous closed form vs sampled |
| --- | --- | --- | --- | --- | --- |
| passino | 0.00 | pyfuzzylite | 0.0e+00 | 4.0e-16 | 1.9e-05 |
| passino | 0.00 | numpy | 0.0e+00 | 8.9e-17 | 2.2e-05 |
| passino | 0.25 | pyfuzzylite | 3.1e-18 | 2.4e-16 | 1.5e-05 |
| passino | 0.25 | numpy | 2.3e-20 | 4.4e-17 | 1.9e-05 |
| passino | 0.50 | pyfuzzylite | 3.1e-18 | 3.6e-16 | 9.5e-06 |
| passino | 0.50 | numpy | 2.3e-20 | 5.9e-17 | 1.2e-05 |
| passino | 0.75 | pyfuzzylite | 3.1e-18 | 1.6e-16 | 8.3e-06 |
| passino | 0.75 | numpy | 2.3e-20 | 1.5e-17 | 1.2e-05 |
| interior | 0.00 | pyfuzzylite | 0.0e+00 | 2.5e-16 | — |
| interior | 0.00 | numpy | 0.0e+00 | 4.4e-17 | — |
| interior | 0.25 | pyfuzzylite | 0.0e+00 | 1.6e-16 | — |
| interior | 0.25 | numpy | 1.9e-19 | 3.0e-17 | — |
| interior | 0.50 | pyfuzzylite | 3.0e-17 | 2.5e-16 | — |
| interior | 0.50 | numpy | 1.9e-19 | 3.0e-17 | — |
| interior | 0.75 | pyfuzzylite | 3.0e-17 | 1.2e-16 | — |
| interior | 0.75 | numpy | 1.9e-19 | 1.5e-17 | — |

Continuous closed form against exact arithmetic on the timed rows: largest gap 4.4e-17 of the range.

## What else the machine did during the timed repeats

- 3 repeats. Share of the wall time this process was on a CPU: median 100.0%, lowest 99.9%.
- cpu: busy median 50.2%, highest 51.0%; steal median 2.91%, highest 3.85%.
- cpu0: busy median 0.3%, highest 2.5%; steal median 0.00%, highest 0.17%.
- cpu1: busy median 100.0%, highest 100.0%; steal median 5.79%, highest 7.70%.
- Blocks in which the process was off the CPU for more than 2% of the time: 0 of 168.
