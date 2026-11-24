# E3: exits with two or more different output terms

Machine: laptop-i9-16cpu-32gb, unknown CPU, None None, Python 3.13.12. Started 2026-11-20 00:35:20 -0300. Libraries: {'pyfuzzylite': '7.1.1', 'numpy': '2.3.5', 'scipy': '1.18.1', 'scikit-learn': '1.9.1', 'mne': '1.13.2'}.
Parameters: {'SEED': 20261118, 'CORE_SHARES': [0.0, 0.25, 0.5, 0.75], 'N_UNIFORM': 200000, 'CHECK_PER_KIND': 200, 'TIMED_INPUTS': 300, 'REPEATS': 24, 'SUBJECTS': [1, 2, 3, 4, 5, 6, 7, 8, 9], 'EXPANSIONS': [[0, 0], [0, 1], [0, 2], [0, 3], [0, 4], [1, 0], [1, 1], [1, 2], [1, 3], [1, 4], [2, 0], [2, 1], [2, 2], [2, 3], [2, 4], [3, 0], [3, 1], [3, 2], [3, 3], [3, 4], [4, 0], [4, 1], [4, 2], [4, 3], [4, 4]], 'RESOLUTION': 200, 'REL_TOL': 1e-09, 'firing_threshold': 0.0}.

A test construction, not a published controller: the W3 governor with one coarse rule replaced by the fine rules of its subspace, for each of the 25 rules. Core share 0 is the published method's own setting; the other core shares are our extension. Rules fire above an activation of zero.

## Uniform inputs (200,000 per rule base)

Share of inputs, median over the expansions with the lowest and highest expansion in brackets.

| Input core share | W3 governor, no expansion: exits | Exit with one output term | Exit with two or more different terms | Expansions with a multi-term exit | Largest multi-term share and its expansion |
| --- | --- | --- | --- | --- | --- |
| 0.00 | 0.000% | 0.000% [0.000, 0.000] | 0.000% [0.000, 0.000] | 0 of 25 | 0.000% at rule (0, 0) |
| 0.25 | 3.712% | 3.492% [2.952, 3.712] | 0.022% [0.000, 0.056] | 13 of 25 | 0.056% at rule (2, 2) |
| 0.50 | 14.829% | 13.958% [11.841, 14.829] | 0.088% [0.000, 0.209] | 13 of 25 | 0.209% at rule (3, 2) |
| 0.75 | 33.417% | 31.809% [27.416, 33.417] | 0.349% [0.000, 1.114] | 19 of 25 | 1.114% at rule (2, 2) |

## Decoder output of data set 2b, all evaluation ticks of the subjects run

Share of inputs, median over the expansions with the lowest and highest expansion in brackets.

| Input core share | W3 governor, no expansion: exits | Exit with one output term | Exit with two or more different terms | Expansions with a multi-term exit | Largest multi-term share and its expansion |
| --- | --- | --- | --- | --- | --- |
| 0.00 | 0.000% | 0.000% [0.000, 0.000] | 0.000% [0.000, 0.000] | 0 of 25 | 0.000% at rule (0, 0) |
| 0.25 | 17.587% | 17.504% [14.550, 17.587] | 0.002% [0.000, 0.164] | 13 of 25 | 0.164% at rule (2, 1) |
| 0.50 | 34.948% | 34.681% [22.856, 34.948] | 0.010% [0.000, 0.599] | 13 of 25 | 0.599% at rule (3, 1) |
| 0.75 | 60.116% | 59.687% [38.326, 60.116] | 0.099% [0.000, 2.347] | 19 of 25 | 2.347% at rule (2, 2) |

## Decoder output, without subject(s) [3]

Share of inputs, median over the expansions with the lowest and highest expansion in brackets.

| Input core share | W3 governor, no expansion: exits | Exit with one output term | Exit with two or more different terms | Expansions with a multi-term exit | Largest multi-term share and its expansion |
| --- | --- | --- | --- | --- | --- |
| 0.00 | 0.000% | 0.000% [0.000, 0.000] | 0.000% [0.000, 0.000] | 0 of 25 | 0.000% at rule (0, 0) |
| 0.25 | 7.202% | 7.108% [3.782, 7.202] | 0.003% [0.000, 0.184] | 13 of 25 | 0.184% at rule (2, 1) |
| 0.50 | 26.750% | 26.450% [13.135, 26.750] | 0.011% [0.000, 0.674] | 13 of 25 | 0.674% at rule (3, 1) |
| 0.75 | 55.090% | 54.606% [30.554, 55.090] | 0.112% [0.000, 2.642] | 19 of 25 | 2.642% at rule (2, 2) |

## Which terms fire together in the multi-term exits (uniform inputs)

- Core share 0.00: none.
- Core share 0.25: Z+F4 (407), PS+F6 (309), NS+F2 (274).
- Core share 0.50: Z+F4 (1,562), PS+F6 (1,215), NS+F2 (1,159).
- Core share 0.75: Z+F4 (9,006), PS+F6 (6,809), NS+F2 (6,461).

## Checks

- 42,345 inputs checked one by one in 100 rule bases; rule bases that pass every required check: 100 of 100.
- Certificate disagreements: 0 against `symexit.shared_axis`, 0 against the early exit inside pyfuzzylite.
- Largest gap of the axis to the exact continuous centroid: 1.4e-16 of the range; to pyfuzzylite's sampled output: 8.2e-16; early exit against sampled inside pyfuzzylite: 8.2e-16.
- Where there is no exit, pyfuzzylite's sampled output is within 7.2e-05 of the range of the exact continuous centroid (its own discretisation error).
- The vectorised certificate against `lean_engine.eligible_mask` on the governor without expansion: 0 disagreements; multi-term exits there: 0 core shares (expected 0).

## Timed cell

Rule (2, 2) expanded, core share 0.75, pyfuzzylite, 24 repeats. Early exit against sampled on the timed inputs: largest gap 5.0e-16 of the range (required check passed: True).

| Inputs | Number | Sampled (us): median [quartiles] | Early exit (us): median [quartiles] | Speed-up [95% interval] | Blocks preempted inside the guest |
| --- | --- | --- | --- | --- | --- |
| no_exit | 300 | 10726.2 [10428.2, 11499.3] | 10489.9 [10326.2, 10965.1] | 1.02x [0.99, 1.06] | 48 |
| one_term | 300 | 6948.9 [6705.5, 8352.5] | 283.1 [232.3, 295.4] | 24.54x [24.02, 29.20] | 48 |
| two_or_more_terms | 300 | 10853.1 [10665.0, 11728.8] | 286.6 [233.9, 321.6] | 37.86x [35.82, 46.29] | 48 |

Conditional cost model on uniform inputs for this rule base: the shared-axis certificate gives 1.2799x over the sampled engine, and a rule that exits only with one output term gives 1.2608x. A failed check costs a factor of 0.9780.
