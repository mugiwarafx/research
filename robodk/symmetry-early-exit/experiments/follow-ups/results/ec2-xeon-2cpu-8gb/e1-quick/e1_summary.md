# E1: sampled sum, early exit and direct formula (QUICK smoke run, not a result)

Machine: ec2-xeon-2cpu-8gb, Intel(R) Xeon(R) Platinum 8259CL CPU @ 2.50GHz, Amazon EC2 t3.large, 2 logical CPUs, pinned to [1], Python 3.13.12, Linux-7.0.0-1010-aws-x86_64-with-glibc2.43. Started 2026-11-19 20:42:12 +0000.
Quiet check before timing: readings of the busy share over 5.0 s windows [0.015], limit 0.05, quiet = True.
Libraries: {'pyfuzzylite': '7.1.1', 'numpy': '2.3.5', 'scipy': '1.18.1', 'scikit-learn': '1.9.1', 'mne': '1.13.2'}.
Parameters: {'TANK2_INPUTS': 100, 'SUBJECTS': [1, 4], 'TICKS': 60, 'REPEATS': 3, 'LEAN_PASSES': 5, 'SEED': 20261118, 'CORE_SHARES': [0.0, 0.25, 0.5, 0.75], 'STYLE': 'interior', 'REL_TOL': 1e-09, 'bootstrap_resamples': 10000, 'firing_threshold': 1e-05}.

Times are wall-clock medians over the repeats, per inference. Intervals are 95% bootstrap intervals over repeats; for the governor, the tables give the median over subjects and, in brackets, the lowest and highest subject.

## tank2 as shipped, pyfuzzylite, uniform inputs

100 inputs, 3 repeats. Required checks passed: True. Exits: 64.0% of the inferences. Active output terms per inference: {'1': 64, '2': 36}.

| Variant | Time per inference (us): median [quartiles] (lowest to highest) | Speed-up over sampled [95% interval] | Largest gap to sampled (share of range) |
| --- | --- | --- | --- |
| sampled | 2665.2 [2652.6, 2706.6] (2640.0 to 2748.1) | 1 |  |
| exit | 1278.0 [1246.7, 1284.8] (1215.5 to 1291.7) | 2.09x | 2.8e-16 |
| direct | 16.7 [16.7, 17.8] (16.6 to 18.9) | 159.13x | 2.8e-16 |

Direct formula against the early exit: 76.30x. Direct formula against the exact continuous centroid: largest gap 1.1e-16 of the range. Blocks in which the process was off the CPU for more than 2% of the time: 0 of 9.

## W3 governor, interior layout, decoder output of data set 2b

Subjects timed: [1, 4]; 60 ticks each, 3 repeats. Decode stage: 1608 [1568, 1648] us.
Cells that failed a required output check: none.

### pyfuzzylite (midpoint rule, 200 intervals), all subjects

| Core share | Eligible ticks | Sampled (us) | Early exit (us) | Direct (us) | Exit speed-up | Direct speed-up | Direct over exit | Fuzzy share of tick | Exit tick saving | Direct tick saving | Continuous-form tick saving |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 0.0% [0.0, 0.0] | 6487.6 [6383.1, 6592.1] | 6393.8 [6374.6, 6413.0] | 86.8 [84.5, 89.1] | 1.01x [1.00, 1.03] | 74.83x [71.60, 78.05] | 73.72x [71.51, 75.93] | 80.1% [80.0, 80.3] | 1.1% [0.1, 2.2] | 79.1% [79.0, 79.2] | 78.9% [78.8, 79.0] |
| 0.25 | 6.7% [0.0, 13.3] | 5082.3 [4931.1, 5233.5] | 4985.8 [4467.2, 5504.4] | 87.0 [83.1, 90.9] | 1.03x [0.95, 1.10] | 58.62x [54.22, 63.01] | 57.70x [49.12, 66.27] | 76.0% [75.9, 76.1] | 1.6% [-3.9, 7.1] | 74.7% [74.5, 74.8] | 74.8% [74.6, 74.9] |
| 0.50 | 17.5% [6.7, 28.3] | 4141.3 [3921.2, 4361.4] | 3833.0 [3291.1, 4374.9] | 79.4 [78.4, 80.4] | 1.09x [1.00, 1.19] | 52.19x [48.79, 55.60] | 48.36x [40.95, 55.77] | 72.0% [71.4, 72.6] | 5.6% [-0.2, 11.5] | 70.6% [70.0, 71.3] | 70.6% [69.9, 71.2] |
| 0.75 | 52.5% [51.7, 53.3] | 3095.9 [3025.6, 3166.2] | 1893.9 [1802.0, 1985.8] | 79.2 [77.4, 81.0] | 1.64x [1.59, 1.68] | 39.15x [37.36, 40.93] | 23.96x [22.25, 25.67] | 65.8% [65.8, 65.9] | 25.6% [24.5, 26.6] | 64.1% [64.1, 64.2] | 64.1% [64.1, 64.2] |

### pyfuzzylite (midpoint rule, 200 intervals), without subject(s) [3]

| Core share | Eligible ticks | Sampled (us) | Early exit (us) | Direct (us) | Exit speed-up | Direct speed-up | Direct over exit | Fuzzy share of tick | Exit tick saving | Direct tick saving | Continuous-form tick saving |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 0.0% [0.0, 0.0] | 6487.6 [6383.1, 6592.1] | 6393.8 [6374.6, 6413.0] | 86.8 [84.5, 89.1] | 1.01x [1.00, 1.03] | 74.83x [71.60, 78.05] | 73.72x [71.51, 75.93] | 80.1% [80.0, 80.3] | 1.1% [0.1, 2.2] | 79.1% [79.0, 79.2] | 78.9% [78.8, 79.0] |
| 0.25 | 6.7% [0.0, 13.3] | 5082.3 [4931.1, 5233.5] | 4985.8 [4467.2, 5504.4] | 87.0 [83.1, 90.9] | 1.03x [0.95, 1.10] | 58.62x [54.22, 63.01] | 57.70x [49.12, 66.27] | 76.0% [75.9, 76.1] | 1.6% [-3.9, 7.1] | 74.7% [74.5, 74.8] | 74.8% [74.6, 74.9] |
| 0.50 | 17.5% [6.7, 28.3] | 4141.3 [3921.2, 4361.4] | 3833.0 [3291.1, 4374.9] | 79.4 [78.4, 80.4] | 1.09x [1.00, 1.19] | 52.19x [48.79, 55.60] | 48.36x [40.95, 55.77] | 72.0% [71.4, 72.6] | 5.6% [-0.2, 11.5] | 70.6% [70.0, 71.3] | 70.6% [69.9, 71.2] |
| 0.75 | 52.5% [51.7, 53.3] | 3095.9 [3025.6, 3166.2] | 1893.9 [1802.0, 1985.8] | 79.2 [77.4, 81.0] | 1.64x [1.59, 1.68] | 39.15x [37.36, 40.93] | 23.96x [22.25, 25.67] | 65.8% [65.8, 65.9] | 25.6% [24.5, 26.6] | 64.1% [64.1, 64.2] | 64.1% [64.1, 64.2] |

### NumPy engine (201 nodes), all subjects

| Core share | Eligible ticks | Sampled (us) | Early exit (us) | Direct (us) | Exit speed-up | Direct speed-up | Direct over exit | Fuzzy share of tick | Exit tick saving | Direct tick saving | Continuous-form tick saving |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 0.0% [0.0, 0.0] | 22.1 [21.1, 23.1] | 23.1 [20.5, 25.7] | 5.8 [5.7, 5.8] | 0.96x [0.90, 1.03] | 3.83x [3.62, 4.05] | 4.01x [3.52, 4.51] | 1.4% [1.3, 1.4] | -0.1% [-0.2, 0.0] | 1.0% [1.0, 1.0] | 1.0% [1.0, 1.1] |
| 0.25 | 6.7% [0.0, 13.3] | 19.5 [16.1, 22.8] | 17.5 [15.9, 19.1] | 5.4 [5.3, 5.5] | 1.11x [1.01, 1.20] | 3.61x [3.04, 4.18] | 3.24x [3.00, 3.48] | 1.2% [1.0, 1.4] | 0.1% [0.0, 0.2] | 0.9% [0.7, 1.0] | 0.9% [0.7, 1.1] |
| 0.50 | 17.5% [6.7, 28.3] | 16.6 [15.1, 18.2] | 16.1 [13.5, 18.7] | 5.2 [5.0, 5.3] | 1.04x [0.98, 1.11] | 3.21x [2.99, 3.44] | 3.10x [2.69, 3.52] | 1.0% [1.0, 1.1] | 0.0% [-0.0, 0.1] | 0.7% [0.6, 0.8] | 0.7% [0.7, 0.8] |
| 0.75 | 52.5% [51.7, 53.3] | 14.7 [13.5, 15.8] | 11.0 [10.3, 11.7] | 5.0 [5.0, 5.1] | 1.33x [1.31, 1.35] | 2.92x [2.71, 3.13] | 2.19x [2.07, 2.31] | 0.9% [0.9, 1.0] | 0.2% [0.2, 0.2] | 0.6% [0.5, 0.6] | 0.6% [0.6, 0.7] |

### NumPy engine (201 nodes), without subject(s) [3]

| Core share | Eligible ticks | Sampled (us) | Early exit (us) | Direct (us) | Exit speed-up | Direct speed-up | Direct over exit | Fuzzy share of tick | Exit tick saving | Direct tick saving | Continuous-form tick saving |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 0.0% [0.0, 0.0] | 22.1 [21.1, 23.1] | 23.1 [20.5, 25.7] | 5.8 [5.7, 5.8] | 0.96x [0.90, 1.03] | 3.83x [3.62, 4.05] | 4.01x [3.52, 4.51] | 1.4% [1.3, 1.4] | -0.1% [-0.2, 0.0] | 1.0% [1.0, 1.0] | 1.0% [1.0, 1.1] |
| 0.25 | 6.7% [0.0, 13.3] | 19.5 [16.1, 22.8] | 17.5 [15.9, 19.1] | 5.4 [5.3, 5.5] | 1.11x [1.01, 1.20] | 3.61x [3.04, 4.18] | 3.24x [3.00, 3.48] | 1.2% [1.0, 1.4] | 0.1% [0.0, 0.2] | 0.9% [0.7, 1.0] | 0.9% [0.7, 1.1] |
| 0.50 | 17.5% [6.7, 28.3] | 16.6 [15.1, 18.2] | 16.1 [13.5, 18.7] | 5.2 [5.0, 5.3] | 1.04x [0.98, 1.11] | 3.21x [2.99, 3.44] | 3.10x [2.69, 3.52] | 1.0% [1.0, 1.1] | 0.0% [-0.0, 0.1] | 0.7% [0.6, 0.8] | 0.7% [0.7, 0.8] |
| 0.75 | 52.5% [51.7, 53.3] | 14.7 [13.5, 15.8] | 11.0 [10.3, 11.7] | 5.0 [5.0, 5.1] | 1.33x [1.31, 1.35] | 2.92x [2.71, 3.13] | 2.19x [2.07, 2.31] | 0.9% [0.9, 1.0] | 0.2% [0.2, 0.2] | 0.6% [0.5, 0.6] | 0.6% [0.6, 0.7] |

### Largest output gaps over all subjects (share of the output range)

| Core share | Engine | Exit vs sampled | Direct vs sampled | Continuous form vs sampled | Continuous form vs exact continuous centroid | Sampled vs exact continuous centroid |
| --- | --- | --- | --- | --- | --- | --- |
| 0.00 | pyfuzzylite | 0.0e+00 | 4.6e-16 | 1.5e-04 | not computed | not computed |
| 0.00 | lean | 0.0e+00 | 7.1e-17 | 2.4e-04 | 1.1e-16 | 2.4e-04 |
| 0.25 | pyfuzzylite | 0.0e+00 | 5.3e-16 | 9.8e-05 | not computed | not computed |
| 0.25 | lean | 0.0e+00 | 1.4e-16 | 1.1e-04 | 1.1e-16 | 1.1e-04 |
| 0.50 | pyfuzzylite | 7.1e-17 | 7.1e-16 | 1.4e-04 | not computed | not computed |
| 0.50 | lean | 0.0e+00 | 1.4e-16 | 1.5e-04 | 7.1e-17 | 1.5e-04 |
| 0.75 | pyfuzzylite | 7.1e-17 | 2.7e-16 | 1.1e-04 | not computed | not computed |
| 0.75 | lean | 0.0e+00 | 1.4e-16 | 1.1e-04 | 7.1e-17 | 1.1e-04 |

### Per subject, pyfuzzylite: share of the tick removed [95% interval]

| Subject | 0.00 exit | 0.00 direct | 0.25 exit | 0.25 direct | 0.50 exit | 0.50 direct | 0.75 exit | 0.75 direct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.1% | 79.2% | 7.1% | 74.5% | 11.5% | 70.0% | 26.6% | 64.1% |
| 4 | 2.2% | 79.0% | -3.9% | 74.8% | -0.2% | 71.3% | 24.5% | 64.2% |

Blocks in which the process was off the CPU for more than 2% of the time: 0 of 192.

## What else the machine did during the timed repeats

- 9 repeats recorded. Share of the wall time this process was on a CPU: median 100.0%, lowest 100.0%.
- cpu: busy median 50.2%, highest 50.9%; steal median 1.89%, highest 2.95%.
- cpu0: busy median 0.4%, highest 1.8%; steal median 0.00%, highest 0.23%.
- cpu1 (pinned): busy median 100.0%, highest 100.0%; steal median 2.68%, highest 5.89%.
- One-minute load average at the end of each repeat: median 0.32, highest 0.55.
- Other processes used 8.1 s of CPU during 29 s of timed repeats. Busiest: process-09 2.1 s, process-08 2.1 s, process-05 1.0 s, process-03 1.0 s, process-06 0.8 s.
