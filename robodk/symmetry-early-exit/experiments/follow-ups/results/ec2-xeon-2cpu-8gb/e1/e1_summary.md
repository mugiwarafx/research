# E1: sampled sum, early exit and direct formula

Machine: ec2-xeon-2cpu-8gb, Intel(R) Xeon(R) Platinum 8259CL CPU @ 2.50GHz, Amazon EC2 t3.large, 2 logical CPUs, pinned to [1], Python 3.13.12, Linux-7.0.0-1010-aws-x86_64-with-glibc2.43. Started 2026-11-19 20:43:28 +0000.
Quiet check before timing: readings of the busy share over 5.0 s windows [0.002], limit 0.05, quiet = True.
Libraries: {'pyfuzzylite': '7.1.1', 'numpy': '2.3.5', 'scipy': '1.18.1', 'scikit-learn': '1.9.1', 'mne': '1.13.2'}.
Parameters: {'TANK2_INPUTS': 1000, 'SUBJECTS': [1, 2, 3, 4, 5, 6, 7, 8, 9], 'TICKS': 300, 'REPEATS': 24, 'LEAN_PASSES': 20, 'SEED': 20261118, 'CORE_SHARES': [0.0, 0.25, 0.5, 0.75], 'STYLE': 'interior', 'REL_TOL': 1e-09, 'bootstrap_resamples': 10000, 'firing_threshold': 1e-05}.

Times are wall-clock medians over the repeats, per inference. Intervals are 95% bootstrap intervals over repeats; for the governor, the tables give the median over subjects and, in brackets, the lowest and highest subject.

## tank2 as shipped, pyfuzzylite, uniform inputs

1000 inputs, 24 repeats. Required checks passed: True. Exits: 65.0% of the inferences. Active output terms per inference: {'1': 650, '2': 347, '3': 3}.

| Variant | Time per inference (us): median [quartiles] (lowest to highest) | Speed-up over sampled [95% interval] | Largest gap to sampled (share of range) |
| --- | --- | --- | --- |
| sampled | 2666.0 [2598.0, 2709.4] (2543.7 to 2807.9) | 1 |  |
| exit | 1244.6 [1214.7, 1296.2] (1188.8 to 1364.1) | 2.14x [2.06, 2.19] | 3.3e-16 |
| direct | 15.5 [15.2, 16.0] (15.1 to 19.0) | 171.94x [167.92, 175.72] | 3.9e-16 |

Direct formula against the early exit: 80.27x [78.24, 83.58]. Direct formula against the exact continuous centroid: largest gap 2.2e-16 of the range. Blocks in which the process was off the CPU for more than 2% of the time: 0 of 72.

## W3 governor, interior layout, decoder output of data set 2b

Subjects timed: [1, 2, 3, 4, 5, 6, 7, 8, 9]; 300 ticks each, 24 repeats. Decode stage: 1636 [1572, 1777] us.
Cells that failed a required output check: none.

### pyfuzzylite (midpoint rule, 200 intervals), all subjects

| Core share | Eligible ticks | Sampled (us) | Early exit (us) | Direct (us) | Exit speed-up | Direct speed-up | Direct over exit | Fuzzy share of tick | Exit tick saving | Direct tick saving | Continuous-form tick saving |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 0.0% [0.0, 6.3] | 6245.1 [6092.5, 6466.2] | 6224.0 [6078.2, 6390.0] | 82.4 [81.2, 89.6] | 1.00x [0.98, 1.06] | 75.55x [72.16, 77.95] | 75.29x [67.85, 76.38] | 79.4% [78.4, 79.9] | 0.3% [-1.7, 4.7] | 78.3% [77.4, 78.8] | 78.4% [77.4, 78.8] |
| 0.25 | 8.3% [4.3, 100.0] | 4856.2 [2335.0, 5150.4] | 4683.3 [78.1, 4973.5] | 79.1 [75.7, 86.6] | 1.04x [1.02, 29.89] | 60.10x [30.86, 64.11] | 57.75x [1.03, 60.91] | 75.3% [57.4, 75.7] | 2.8% [1.6, 55.5] | 74.0% [55.6, 74.5] | 74.1% [55.5, 74.5] |
| 0.50 | 27.7% [20.7, 100.0] | 3826.8 [2292.1, 3944.4] | 3205.6 [74.2, 3524.6] | 77.7 [75.1, 81.8] | 1.22x [1.12, 30.88] | 49.45x [30.54, 50.76] | 39.24x [0.99, 45.36] | 70.1% [57.0, 70.9] | 12.2% [7.5, 55.1] | 68.7% [55.1, 69.4] | 68.6% [55.1, 69.5] |
| 0.75 | 61.0% [52.7, 100.0] | 3003.6 [2260.2, 3143.7] | 1617.5 [73.4, 1934.6] | 75.0 [74.4, 77.6] | 1.88x [1.62, 30.80] | 39.70x [30.26, 40.67] | 21.16x [0.98, 25.03] | 64.1% [56.6, 65.9] | 29.5% [25.3, 54.8] | 62.5% [54.7, 64.3] | 62.5% [54.8, 64.3] |

### pyfuzzylite (midpoint rule, 200 intervals), without subject(s) [3]

| Core share | Eligible ticks | Sampled (us) | Early exit (us) | Direct (us) | Exit speed-up | Direct speed-up | Direct over exit | Fuzzy share of tick | Exit tick saving | Direct tick saving | Continuous-form tick saving |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 0.0% [0.0, 6.3] | 6239.9 [6092.5, 6466.2] | 6205.3 [6078.2, 6390.0] | 82.2 [81.2, 89.6] | 1.00x [0.98, 1.06] | 75.40x [72.16, 76.51] | 75.22x [67.85, 76.14] | 79.4% [78.4, 79.9] | 0.2% [-1.7, 4.7] | 78.4% [77.4, 78.8] | 78.4% [77.4, 78.8] |
| 0.25 | 7.8% [4.3, 11.7] | 4882.9 [4682.2, 5150.4] | 4715.3 [4455.4, 4973.5] | 79.7 [78.0, 86.6] | 1.04x [1.02, 1.10] | 60.72x [58.61, 64.11] | 58.47x [53.40, 60.91] | 75.3% [73.2, 75.7] | 2.8% [1.6, 7.0] | 74.1% [72.0, 74.5] | 74.1% [72.0, 74.5] |
| 0.50 | 26.2% [20.7, 37.3] | 3867.0 [3536.1, 3944.4] | 3235.9 [2910.2, 3524.6] | 77.9 [76.1, 81.8] | 1.20x [1.12, 1.34] | 49.47x [45.33, 50.76] | 40.52x [37.22, 45.36] | 70.2% [68.7, 70.9] | 11.6% [7.5, 17.7] | 68.8% [67.3, 69.4] | 68.7% [67.3, 69.5] |
| 0.75 | 59.3% [52.7, 69.3] | 3019.4 [2772.6, 3143.7] | 1660.2 [1333.5, 1934.6] | 75.3 [74.4, 77.6] | 1.81x [1.62, 2.35] | 39.86x [37.10, 40.67] | 22.00x [17.18, 25.03] | 64.6% [63.1, 65.9] | 28.5% [25.3, 37.5] | 63.0% [61.5, 64.3] | 63.0% [61.5, 64.3] |

### NumPy engine (201 nodes), all subjects

| Core share | Eligible ticks | Sampled (us) | Early exit (us) | Direct (us) | Exit speed-up | Direct speed-up | Direct over exit | Fuzzy share of tick | Exit tick saving | Direct tick saving | Continuous-form tick saving |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 0.0% [0.0, 6.3] | 18.5 [16.9, 21.1] | 18.8 [17.2, 20.6] | 5.8 [5.7, 5.9] | 0.99x [0.96, 1.02] | 3.20x [2.86, 3.58] | 3.28x [2.90, 3.50] | 1.1% [1.0, 1.2] | -0.0% [-0.0, 0.0] | 0.8% [0.6, 0.9] | 0.8% [0.7, 0.9] |
| 0.25 | 8.3% [4.3, 100.0] | 16.7 [11.8, 17.5] | 16.7 [4.2, 17.6] | 5.3 [4.5, 5.9] | 1.00x [0.96, 2.81] | 3.04x [2.65, 3.22] | 3.11x [0.94, 3.20] | 1.0% [0.7, 1.1] | 0.0% [-0.0, 0.4] | 0.7% [0.4, 0.7] | 0.7% [0.4, 0.8] |
| 0.50 | 27.7% [20.7, 100.0] | 15.0 [11.0, 15.9] | 13.6 [4.1, 14.9] | 5.1 [4.6, 5.3] | 1.11x [1.06, 2.69] | 2.99x [2.40, 3.11] | 2.68x [0.89, 2.93] | 0.9% [0.6, 1.0] | 0.1% [0.1, 0.4] | 0.6% [0.4, 0.6] | 0.6% [0.4, 0.7] |
| 0.75 | 61.0% [52.7, 100.0] | 13.2 [11.0, 14.3] | 9.4 [4.1, 11.0] | 4.7 [4.4, 4.9] | 1.36x [1.29, 2.69] | 2.86x [2.49, 2.94] | 2.02x [0.92, 2.27] | 0.8% [0.6, 0.9] | 0.2% [0.2, 0.4] | 0.5% [0.4, 0.6] | 0.6% [0.4, 0.6] |

### NumPy engine (201 nodes), without subject(s) [3]

| Core share | Eligible ticks | Sampled (us) | Early exit (us) | Direct (us) | Exit speed-up | Direct speed-up | Direct over exit | Fuzzy share of tick | Exit tick saving | Direct tick saving | Continuous-form tick saving |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | 0.0% [0.0, 6.3] | 18.4 [16.9, 19.0] | 18.7 [17.2, 19.0] | 5.7 [5.7, 5.9] | 0.99x [0.96, 1.01] | 3.20x [2.86, 3.26] | 3.23x [2.90, 3.31] | 1.1% [1.0, 1.2] | -0.0% [-0.0, 0.0] | 0.7% [0.6, 0.8] | 0.8% [0.7, 0.8] |
| 0.25 | 7.8% [4.3, 11.7] | 16.8 [15.5, 17.5] | 16.7 [14.8, 17.6] | 5.4 [5.2, 5.9] | 1.00x [0.96, 1.04] | 3.08x [2.80, 3.22] | 3.13x [2.82, 3.20] | 1.0% [0.9, 1.1] | 0.0% [-0.0, 0.0] | 0.7% [0.6, 0.7] | 0.7% [0.6, 0.8] |
| 0.50 | 26.2% [20.7, 37.3] | 15.1 [13.8, 15.9] | 13.7 [12.3, 14.9] | 5.1 [4.9, 5.3] | 1.11x [1.06, 1.17] | 3.01x [2.78, 3.11] | 2.69x [2.47, 2.93] | 0.9% [0.8, 1.0] | 0.1% [0.1, 0.1] | 0.6% [0.5, 0.6] | 0.7% [0.6, 0.7] |
| 0.75 | 59.3% [52.7, 69.3] | 13.3 [12.3, 14.3] | 9.4 [9.0, 11.0] | 4.7 [4.6, 4.9] | 1.35x [1.29, 1.56] | 2.86x [2.63, 2.94] | 2.02x [1.84, 2.27] | 0.8% [0.7, 0.9] | 0.2% [0.2, 0.3] | 0.5% [0.5, 0.6] | 0.6% [0.5, 0.6] |

### Largest output gaps over all subjects (share of the output range)

| Core share | Engine | Exit vs sampled | Direct vs sampled | Continuous form vs sampled | Continuous form vs exact continuous centroid | Sampled vs exact continuous centroid |
| --- | --- | --- | --- | --- | --- | --- |
| 0.00 | pyfuzzylite | 2.1e-16 | 1.1e-15 | 2.2e-04 | not computed | not computed |
| 0.00 | lean | 7.1e-17 | 1.4e-16 | 2.7e-04 | 1.4e-16 | 2.7e-04 |
| 0.25 | pyfuzzylite | 2.1e-16 | 1.3e-15 | 2.0e-04 | not computed | not computed |
| 0.25 | lean | 7.1e-17 | 2.1e-16 | 2.7e-04 | 1.4e-16 | 2.7e-04 |
| 0.50 | pyfuzzylite | 3.6e-16 | 1.4e-15 | 2.4e-04 | not computed | not computed |
| 0.50 | lean | 7.1e-17 | 1.4e-16 | 2.9e-04 | 1.4e-16 | 2.9e-04 |
| 0.75 | pyfuzzylite | 2.1e-16 | 9.9e-16 | 1.6e-04 | not computed | not computed |
| 0.75 | lean | 7.1e-17 | 1.4e-16 | 2.3e-04 | 2.1e-16 | 2.3e-04 |

### Per subject, pyfuzzylite: share of the tick removed [95% interval]

| Subject | 0.00 exit | 0.00 direct | 0.25 exit | 0.25 direct | 0.50 exit | 0.50 direct | 0.75 exit | 0.75 direct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.1% [-1.0, 1.4] | 78.6% [78.3, 79.3] | 2.3% [0.3, 3.8] | 74.4% [73.9, 75.2] | 9.3% [7.4, 11.1] | 68.9% [68.6, 69.8] | 31.0% [30.4, 31.7] | 62.0% [61.6, 62.9] |
| 2 | -0.1% [-1.1, 1.8] | 78.4% [78.1, 78.7] | 2.8% [1.3, 4.8] | 73.5% [73.0, 74.0] | 12.2% [11.0, 13.1] | 67.6% [67.0, 67.9] | 31.1% [30.4, 32.2] | 62.0% [61.4, 62.7] |
| 3 | 1.6% [-1.1, 3.6] | 77.8% [76.4, 78.9] | 55.5% [53.6, 57.1] | 55.6% [53.7, 57.1] | 55.1% [53.5, 57.0] | 55.1% [53.5, 57.0] | 54.8% [53.0, 56.4] | 54.7% [53.0, 56.4] |
| 4 | 4.7% [2.7, 7.3] | 78.3% [77.2, 79.1] | 7.0% [4.3, 9.2] | 74.0% [72.7, 74.8] | 17.7% [15.6, 20.3] | 68.7% [67.2, 69.6] | 37.5% [35.0, 38.9] | 63.6% [61.4, 64.9] |
| 5 | 0.1% [-2.1, 1.8] | 78.3% [76.7, 79.1] | 1.7% [-1.0, 3.8] | 74.5% [72.9, 75.4] | 7.5% [6.5, 8.9] | 69.3% [67.2, 70.4] | 25.3% [23.3, 27.2] | 64.2% [61.9, 65.5] |
| 6 | 1.7% [-0.6, 3.2] | 78.8% [78.2, 79.2] | 2.7% [0.9, 4.4] | 74.3% [73.4, 74.9] | 10.1% [9.0, 11.3] | 69.4% [68.6, 70.0] | 26.4% [25.4, 26.9] | 64.3% [63.2, 64.9] |
| 7 | 0.9% [-1.7, 3.6] | 77.4% [76.6, 78.4] | 1.6% [-0.0, 4.2] | 72.0% [71.0, 73.3] | 12.3% [9.6, 13.6] | 67.3% [66.3, 68.5] | 29.5% [26.6, 31.6] | 61.5% [60.2, 62.7] |
| 8 | -1.7% [-2.9, 0.2] | 78.4% [78.0, 78.9] | 4.5% [3.7, 5.6] | 73.8% [73.4, 74.4] | 13.5% [12.0, 14.5] | 68.8% [68.3, 69.4] | 27.5% [26.2, 28.0] | 63.5% [62.9, 64.1] |
| 9 | 0.3% [-1.6, 2.9] | 77.7% [77.2, 78.4] | 3.8% [1.3, 6.1] | 74.2% [73.7, 74.9] | 10.9% [6.5, 12.3] | 68.6% [68.0, 69.6] | 27.2% [26.5, 28.8] | 62.5% [61.8, 63.6] |

Blocks in which the process was off the CPU for more than 2% of the time: 1 of 6912.

## What else the machine did during the timed repeats

- 240 repeats recorded. Share of the wall time this process was on a CPU: median 100.0%, lowest 99.7%.
- cpu: busy median 50.2%, highest 54.8%; steal median 1.28%, highest 6.31%.
- cpu0: busy median 0.4%, highest 9.7%; steal median 0.07%, highest 0.31%.
- cpu1 (pinned): busy median 100.0%, highest 100.0%; steal median 2.53%, highest 12.27%.
- One-minute load average at the end of each repeat: median 1.00, highest 1.08.
- Other processes used 94.3 s of CPU during 3039 s of timed repeats. Busiest: process-01 22.0 s, process-02 12.5 s, process-03 10.2 s, process-04 7.3 s, process-05 5.9 s.
