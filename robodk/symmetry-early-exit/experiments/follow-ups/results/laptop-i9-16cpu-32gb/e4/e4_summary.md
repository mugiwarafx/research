# E4: EEG replication of the W3 eligibility

Machine: laptop-i9-16cpu-32gb, Python 3.13.12. Started 2026-11-20 00:20:12 -0300. Libraries: {'pyfuzzylite': '7.1.1', 'numpy': '2.3.5', 'scipy': '1.18.1', 'scikit-learn': '1.9.1', 'mne': '1.13.2'}. Nothing is timed.
Parameters: {'SEED': 20261118, 'BANDS': [[8.0, 13.0], [13.0, 30.0]], 'TRAIN_OFFSETS_S': [1.5, 2.0, 2.5, 3.0, 3.5], 'SMOOTH_TICKS': 20, 'GRAZ_IMAGERY_S': 4.0, 'PHYSIONET_IMAGERY_S': 4.1, 'GUARD_S': 3, 'FLAT_SPREAD': 0.05, 'CHECK_SUBJECTS_2B': [1, 4], 'GRAZ_SUBJECTS': [1, 2, 3, 4, 5, 6, 7, 8, 9], 'PHYSIONET_SUBJECTS': [1, 2, 3], 'CHECK_TICKS': 400, 'cross_check_firing_threshold': 0.0}.

## Step 0: the pipeline against w3_bci.py on data set 2b

Passed: True. subject 1: 33,218 ticks (33,218 in w3_bci.py), largest difference 0.0e+00; subject 4: 32,933 ticks (32,933 in w3_bci.py), largest difference 0.0e+00.

## Primary: Graz data set 2a (fit on session T, replay session E)

Eligible share of the replayed ticks, by participant and design (input core share and output layout):

| Participant | Held-out accuracy (trials) | Ticks | 0.00 interior | 0.00 edge | 0.25 interior | 0.25 edge | 0.50 interior | 0.50 edge | 0.75 interior | 0.75 edge |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A01 | 0.52 (141) | 23,257 | 0.0% | 0.0% | 66.4% | 66.4% | 99.4% | 99.4% | 100.0% | 100.0% |
| A02 | 0.50 (142) | 23,256 | 0.0% | 0.0% | 43.1% | 43.1% | 83.6% | 83.6% | 98.6% | 98.6% |
| A03 | 0.87 (137) | 23,257 | 2.4% | 0.0% | 9.6% | 5.2% | 28.0% | 20.3% | 58.3% | 44.3% |
| A04 | 0.49 (116) | 23,256 | 0.0% | 0.0% | 99.9% | 99.9% | 100.0% | 100.0% | 100.0% | 100.0% |
| A05 | 0.47 (135) | 23,256 | 0.0% | 0.0% | 40.1% | 40.1% | 98.5% | 98.5% | 100.0% | 100.0% |
| A06 | 0.59 (108) | 23,256 | 0.0% | 0.0% | 10.0% | 10.0% | 33.3% | 33.3% | 64.1% | 64.0% |
| A07 | 0.58 (140) | 23,256 | 0.0% | 0.0% | 19.6% | 19.6% | 77.2% | 77.2% | 98.7% | 98.7% |
| A08 | 0.68 (134) | 23,256 | 0.0% | 0.0% | 20.1% | 20.1% | 58.5% | 58.5% | 87.4% | 87.4% |
| A09 | 0.82 (130) | 23,256 | 0.1% | 0.0% | 12.5% | 12.0% | 39.7% | 38.1% | 68.6% | 64.9% |
| median, all participants |  |  | 0.0% | 0.0% | 20.1% | 20.1% | 77.2% | 77.2% | 98.6% | 98.6% |
| **median, varying output** |  |  | 0.0% | 0.0% | 19.9% | 19.9% | 67.8% | 67.8% | 93.0% | 93.0% |
| **range, varying output** |  |  | 0.0–2.4% | 0.0–0.0% | 9.6–66.4% | 5.2–66.4% | 28.0–99.4% | 20.3–99.4% | 58.3–100.0% | 44.3–100.0% |
| original W3: median, varying output |  |  | 0.1% | 0.0% | 8.7% | 7.3% | 29.8% | 27.0% | 60.5% | 55.8% |
| original W3: range, varying output |  |  | 0.0–4.1% | 0.0–0.0% | 5.6–11.9% | 4.0–10.2% | 23.2–38.2% | 16.2–38.2% | 54.9–71.6% | 35.6–71.6% |
| median inside the original range? |  |  | yes | yes | no | no | no | no | no | no |

Participants whose confidence stays within 0.05 between its 5th and 95th percentile, left out of the varying-output rows: ['A04'].
Certificate cross-check against the two engines: 0 disagreements in 28,800 tick-design checks.

During left or right imagery and outside it, median over participants:

| Ticks | 0.00 interior | 0.00 edge | 0.25 interior | 0.25 edge | 0.50 interior | 0.50 edge | 0.75 interior | 0.75 edge |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| left or right imagery | 0.0% | 0.0% | 20.5% | 20.5% | 72.9% | 72.9% | 97.8% | 97.8% |
| all other ticks | 0.0% | 0.0% | 20.9% | 20.9% | 78.6% | 78.6% | 98.5% | 98.5% |

Per participant: A01 690 training rows, 0 ticks left out, replaced samples {'T': 0, 'E': 0}, channels by name; A02 680 training rows, 0 ticks left out, replaced samples {'T': 0, 'E': 0}, channels by name; A03 685 training rows, 0 ticks left out, replaced samples {'T': 0, 'E': 0}, channels by name; A04 645 training rows, 0 ticks left out, replaced samples {'T': 0, 'E': 0}, channels by name; A05 645 training rows, 0 ticks left out, replaced samples {'T': 0, 'E': 0}, channels by name; A06 565 training rows, 0 ticks left out, replaced samples {'T': 0, 'E': 0}, channels by name; A07 665 training rows, 0 ticks left out, replaced samples {'T': 0, 'E': 0}, channels by name; A08 660 training rows, 0 ticks left out, replaced samples {'T': 0, 'E': 0}, channels by name; A09 580 training rows, 0 ticks left out, replaced samples {'T': 0, 'E': 0}, channels by name.

## Secondary: PhysioNet EEG Motor Movement/Imagery (fit on runs 4 and 8, replay run 12)

Eligible share of the replayed ticks, by participant and design (input core share and output layout):

| Participant | Held-out accuracy (trials) | Ticks | 0.00 interior | 0.00 edge | 0.25 interior | 0.25 edge | 0.50 interior | 0.50 edge | 0.75 interior | 0.75 edge |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S001 | 0.67 (15) | 1,220 | 0.0% | 0.0% | 9.8% | 9.8% | 31.6% | 31.6% | 60.2% | 60.2% |
| S002 | 0.67 (15) | 1,200 | 0.0% | 0.0% | 10.9% | 10.9% | 34.0% | 34.0% | 64.4% | 64.4% |
| S003 | 0.67 (15) | 1,220 | 0.0% | 0.0% | 76.4% | 76.4% | 100.0% | 100.0% | 100.0% | 100.0% |
| median, all participants |  |  | 0.0% | 0.0% | 10.9% | 10.9% | 34.0% | 34.0% | 64.4% | 64.4% |
| **median, varying output** |  |  | 0.0% | 0.0% | 10.9% | 10.9% | 34.0% | 34.0% | 64.4% | 64.4% |
| **range, varying output** |  |  | 0.0–0.0% | 0.0–0.0% | 9.8–76.4% | 9.8–76.4% | 31.6–100.0% | 31.6–100.0% | 60.2–100.0% | 60.2–100.0% |
| original W3: median, varying output |  |  | 0.1% | 0.0% | 8.7% | 7.3% | 29.8% | 27.0% | 60.5% | 55.8% |
| original W3: range, varying output |  |  | 0.0–4.1% | 0.0–0.0% | 5.6–11.9% | 4.0–10.2% | 23.2–38.2% | 16.2–38.2% | 54.9–71.6% | 35.6–71.6% |
| median inside the original range? |  |  | yes | yes | yes | no | yes | yes | yes | yes |

Participants whose confidence stays within 0.05 between its 5th and 95th percentile, left out of the varying-output rows: none.
Certificate cross-check against the two engines: 0 disagreements in 9,600 tick-design checks.

During left or right imagery and outside it, median over participants:

| Ticks | 0.00 interior | 0.00 edge | 0.25 interior | 0.25 edge | 0.50 interior | 0.50 edge | 0.75 interior | 0.75 edge |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| left or right imagery | 0.0% | 0.0% | 12.7% | 12.7% | 34.5% | 34.5% | 66.3% | 66.3% |
| all other ticks | 0.0% | 0.0% | 9.9% | 9.9% | 34.0% | 34.0% | 64.0% | 64.0% |

Per participant: S001 150 training rows, 0 ticks left out, replaced samples {'4': 0, '8': 0, '12': 0}, channels C3, Cz, C4 by name; S002 150 training rows, 0 ticks left out, replaced samples {'4': 0, '8': 0, '12': 0}, channels C3, Cz, C4 by name; S003 150 training rows, 0 ticks left out, replaced samples {'4': 0, '8': 0, '12': 0}, channels C3, Cz, C4 by name.
