# E3: exits with two or more different output terms (QUICK smoke run, not a result)

Machine: ec2-xeon-2cpu-8gb, Intel(R) Xeon(R) Platinum 8259CL CPU @ 2.50GHz, Amazon EC2 t3.large, Python 3.13.12. Started 2026-11-20 03:57:16 +0000. Libraries: {'pyfuzzylite': '7.1.1', 'numpy': '2.3.5', 'scipy': '1.18.1', 'scikit-learn': '1.9.1', 'mne': '1.13.2'}.
Parameters: {'SEED': 20261118, 'CORE_SHARES': [0.0, 0.25, 0.5, 0.75], 'N_UNIFORM': 5000, 'CHECK_PER_KIND': 10, 'TIMED_INPUTS': 30, 'REPEATS': 3, 'SUBJECTS': [1, 4], 'EXPANSIONS': [[2, 2], [1, 3], [0, 0]], 'RESOLUTION': 200, 'REL_TOL': 1e-09, 'firing_threshold': 0.0}.

A test construction, not a published controller: the W3 governor with one coarse rule replaced by the fine rules of its subspace, for each of the 25 rules. Core share 0 is the published method's own setting; the other core shares are our extension. Rules fire above an activation of zero.

## Uniform inputs (5,000 per rule base)

Share of inputs, median over the expansions with the lowest and highest expansion in brackets.

| Input core share | W3 governor, no expansion: exits | Exit with one output term | Exit with two or more different terms | Expansions with a multi-term exit | Largest multi-term share and its expansion |
| --- | --- | --- | --- | --- | --- |
| 0.00 | 0.000% | 0.000% [0.000, 0.000] | 0.000% [0.000, 0.000] | 0 of 3 | 0.000% at rule (2, 2) |
| 0.25 | 3.700% | 2.920% [2.880, 3.700] | 0.080% [0.000, 0.100] | 2 of 3 | 0.100% at rule (2, 2) |
| 0.50 | 15.180% | 12.600% [12.320, 15.180] | 0.100% [0.000, 0.320] | 2 of 3 | 0.320% at rule (2, 2) |
| 0.75 | 34.360% | 28.680% [28.320, 34.360] | 1.040% [0.000, 1.160] | 2 of 3 | 1.160% at rule (1, 3) |

## Decoder output of data set 2b, all evaluation ticks of the subjects run

Share of inputs, median over the expansions with the lowest and highest expansion in brackets.

| Input core share | W3 governor, no expansion: exits | Exit with one output term | Exit with two or more different terms | Expansions with a multi-term exit | Largest multi-term share and its expansion |
| --- | --- | --- | --- | --- | --- |
| 0.00 | 0.000% | 0.000% [0.000, 0.000] | 0.000% [0.000, 0.000] | 0 of 3 | 0.000% at rule (2, 2) |
| 0.25 | 6.302% | 5.116% [3.822, 6.302] | 0.032% [0.000, 0.104] | 2 of 3 | 0.104% at rule (1, 3) |
| 0.50 | 22.434% | 18.734% [12.722, 22.434] | 0.154% [0.000, 0.443] | 2 of 3 | 0.443% at rule (1, 3) |
| 0.75 | 47.027% | 39.747% [27.579, 47.027] | 1.441% [0.000, 2.491] | 2 of 3 | 2.491% at rule (2, 2) |

## Decoder output, without subject(s) [3]

Share of inputs, median over the expansions with the lowest and highest expansion in brackets.

| Input core share | W3 governor, no expansion: exits | Exit with one output term | Exit with two or more different terms | Expansions with a multi-term exit | Largest multi-term share and its expansion |
| --- | --- | --- | --- | --- | --- |
| 0.00 | 0.000% | 0.000% [0.000, 0.000] | 0.000% [0.000, 0.000] | 0 of 3 | 0.000% at rule (2, 2) |
| 0.25 | 6.302% | 5.116% [3.822, 6.302] | 0.032% [0.000, 0.104] | 2 of 3 | 0.104% at rule (1, 3) |
| 0.50 | 22.434% | 18.734% [12.722, 22.434] | 0.154% [0.000, 0.443] | 2 of 3 | 0.443% at rule (1, 3) |
| 0.75 | 47.027% | 39.747% [27.579, 47.027] | 1.441% [0.000, 2.491] | 2 of 3 | 2.491% at rule (2, 2) |

## Which terms fire together in the multi-term exits (uniform inputs)

- Core share 0.00: none.
- Core share 0.25: Z+F4 (9).
- Core share 0.50: Z+F4 (21).
- Core share 0.75: Z+F4 (41), NS+F2 (36), PS+F6 (33).

## Checks

- 254 inputs checked one by one in 12 rule bases; rule bases that pass every required check: 12 of 12.
- Certificate disagreements: 0 against `symexit.shared_axis`, 0 against the early exit inside pyfuzzylite.
- Largest gap of the axis to the exact continuous centroid: 3.6e-17 of the range; to pyfuzzylite's sampled output: 5.0e-16; early exit against sampled inside pyfuzzylite: 5.0e-16.
- Where there is no exit, pyfuzzylite's sampled output is within 3.1e-05 of the range of the exact continuous centroid (its own discretisation error).
- The vectorised certificate against `lean_engine.eligible_mask` on the governor without expansion: 0 disagreements; multi-term exits there: 0 core shares (expected 0).

## Timed cell

Rule (1, 3) expanded, core share 0.75, pyfuzzylite, 3 repeats. Early exit against sampled on the timed inputs: largest gap 3.2e-16 of the range (required check passed: True).

| Inputs | Number | Sampled (us): median [quartiles] | Early exit (us): median [quartiles] | Speed-up [95% interval] | Blocks preempted inside the guest |
| --- | --- | --- | --- | --- | --- |
| no_exit | 30 | 3752.4 [3725.9, 3835.7] | 3785.4 [3777.2, 3803.2] | 0.99x | 0 |
| one_term | 30 | 2246.0 [2234.8, 2248.8] | 97.5 [96.6, 98.1] | 23.04x | 0 |
| two_or_more_terms | 30 | 3557.2 [3536.9, 3573.2] | 98.2 [97.9, 98.4] | 36.24x | 0 |

Conditional cost model on uniform inputs for this rule base: the shared-axis certificate gives 1.2317x over the sampled engine, and a rule that exits only with one output term gives 1.2135x. A failed check costs a factor of 1.0088.
Machine during the repeats: the guest gave the process a CPU for 100.0% of the wall time (lowest repeat 100.0%). Steal on cpu1: median 0.00%, highest 1.30%, above 2% in 0 of 3 repeats. Time stolen by the host counts as CPU time of the process, so the preempted-block column cannot show it. Quiet check: {'limit': 0.05, 'window_s': 5.0, 'readings': [0.003], 'quiet': True}.
