# E4: EEG replication of the W3 eligibility (QUICK smoke run, not a result)

Machine: laptop-i9-16cpu-32gb, Python 3.13.12. Started 2026-11-20 00:18:38 -0300. Libraries: {'pyfuzzylite': '7.1.1', 'numpy': '2.3.5', 'scipy': '1.18.1', 'scikit-learn': '1.9.1', 'mne': '1.13.2'}. Nothing is timed.
Parameters: {'SEED': 20261118, 'BANDS': [[8.0, 13.0], [13.0, 30.0]], 'TRAIN_OFFSETS_S': [1.5, 2.0, 2.5, 3.0, 3.5], 'SMOOTH_TICKS': 20, 'GRAZ_IMAGERY_S': 4.0, 'PHYSIONET_IMAGERY_S': 4.1, 'GUARD_S': 3, 'FLAT_SPREAD': 0.05, 'CHECK_SUBJECTS_2B': [1], 'GRAZ_SUBJECTS': [1], 'PHYSIONET_SUBJECTS': [1], 'CHECK_TICKS': 40, 'cross_check_firing_threshold': 0.0}.

## Step 0: the pipeline against w3_bci.py on data set 2b

Passed: True. subject 1: 33,218 ticks (33,218 in w3_bci.py), largest difference 0.0e+00.

## Primary: Graz data set 2a (fit on session T, replay session E)

Eligible share of the replayed ticks, by participant and design (input core share and output layout):

| Participant | Held-out accuracy (trials) | Ticks | 0.00 interior | 0.00 edge | 0.25 interior | 0.25 edge | 0.50 interior | 0.50 edge | 0.75 interior | 0.75 edge |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A01 | 0.52 (141) | 23,257 | 0.0% | 0.0% | 66.4% | 66.4% | 99.4% | 99.4% | 100.0% | 100.0% |
| median, all participants |  |  | 0.0% | 0.0% | 66.4% | 66.4% | 99.4% | 99.4% | 100.0% | 100.0% |
| **median, varying output** |  |  | 0.0% | 0.0% | 66.4% | 66.4% | 99.4% | 99.4% | 100.0% | 100.0% |
| **range, varying output** |  |  | 0.0–0.0% | 0.0–0.0% | 66.4–66.4% | 66.4–66.4% | 99.4–99.4% | 99.4–99.4% | 100.0–100.0% | 100.0–100.0% |
| original W3: median, varying output |  |  | 0.1% | 0.0% | 8.7% | 7.3% | 29.8% | 27.0% | 60.5% | 55.8% |
| original W3: range, varying output |  |  | 0.0–4.1% | 0.0–0.0% | 5.6–11.9% | 4.0–10.2% | 23.2–38.2% | 16.2–38.2% | 54.9–71.6% | 35.6–71.6% |
| median inside the original range? |  |  | yes | yes | no | no | no | no | no | no |

Participants whose confidence stays within 0.05 between its 5th and 95th percentile, left out of the varying-output rows: none.
Certificate cross-check against the two engines: 0 disagreements in 320 tick-design checks.

During left or right imagery and outside it, median over participants:

| Ticks | 0.00 interior | 0.00 edge | 0.25 interior | 0.25 edge | 0.50 interior | 0.50 edge | 0.75 interior | 0.75 edge |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| left or right imagery | 0.0% | 0.0% | 66.4% | 66.4% | 99.5% | 99.5% | 100.0% | 100.0% |
| all other ticks | 0.0% | 0.0% | 66.4% | 66.4% | 99.3% | 99.3% | 100.0% | 100.0% |

Per participant: A01 690 training rows, 0 ticks left out, replaced samples {'T': 0, 'E': 0}, channels by name.

## Secondary: PhysioNet EEG Motor Movement/Imagery (fit on runs 4 and 8, replay run 12)

Eligible share of the replayed ticks, by participant and design (input core share and output layout):

| Participant | Held-out accuracy (trials) | Ticks | 0.00 interior | 0.00 edge | 0.25 interior | 0.25 edge | 0.50 interior | 0.50 edge | 0.75 interior | 0.75 edge |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S001 | 0.67 (15) | 1,220 | 0.0% | 0.0% | 9.8% | 9.8% | 31.6% | 31.6% | 60.2% | 60.2% |
| median, all participants |  |  | 0.0% | 0.0% | 9.8% | 9.8% | 31.6% | 31.6% | 60.2% | 60.2% |
| **median, varying output** |  |  | 0.0% | 0.0% | 9.8% | 9.8% | 31.6% | 31.6% | 60.2% | 60.2% |
| **range, varying output** |  |  | 0.0–0.0% | 0.0–0.0% | 9.8–9.8% | 9.8–9.8% | 31.6–31.6% | 31.6–31.6% | 60.2–60.2% | 60.2–60.2% |
| original W3: median, varying output |  |  | 0.1% | 0.0% | 8.7% | 7.3% | 29.8% | 27.0% | 60.5% | 55.8% |
| original W3: range, varying output |  |  | 0.0–4.1% | 0.0–0.0% | 5.6–11.9% | 4.0–10.2% | 23.2–38.2% | 16.2–38.2% | 54.9–71.6% | 35.6–71.6% |
| median inside the original range? |  |  | yes | yes | yes | yes | yes | yes | yes | yes |

Participants whose confidence stays within 0.05 between its 5th and 95th percentile, left out of the varying-output rows: none.
Certificate cross-check against the two engines: 0 disagreements in 320 tick-design checks.

During left or right imagery and outside it, median over participants:

| Ticks | 0.00 interior | 0.00 edge | 0.25 interior | 0.25 edge | 0.50 interior | 0.50 edge | 0.75 interior | 0.75 edge |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| left or right imagery | 0.0% | 0.0% | 9.8% | 9.8% | 29.3% | 29.3% | 56.6% | 56.6% |
| all other ticks | 0.0% | 0.0% | 9.9% | 9.9% | 34.0% | 34.0% | 64.0% | 64.0% |

Per participant: S001 150 training rows, 0 ticks left out, replaced samples {'4': 0, '8': 0, '12': 0}, channels C3, Cz, C4 by name.
