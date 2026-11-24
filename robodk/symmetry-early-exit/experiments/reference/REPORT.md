# Report of the full laptop run of 18 to 19 November 2026

Results folder: `results/laptop-i9-16cpu-32gb/`. "Reference" below is the first run of the same scripts, on a
shared cloud machine (`results/cloud-xeon-2cpu/`).

**In short.** Nothing failed. The deterministic tables are confirmed on a second machine. The timings
that alternate the two variants inside each repetition can be quoted as ratios with their intervals.
Two steps that time each variant in its own block were spoiled by machine noise; three repeats of
those steps the next morning give consistent values. The machine was never idle, so every absolute
time is indicative.

Run: the laptop, an Intel Core i9-9880H at 2.30 GHz with 16 logical CPUs and 32 GB, macOS 26.7.3, Python 3.13.12, Apple
clang 21.0.0, the ten library versions of `requirements-reference.txt`. One core, not pinned, on mains
power. Started 18 November 23:56:46, finished 19 November 05:36:52 (5 h 40 min).

## 1. Did anything fail?

No.

- `run.log` lists the 13 steps as done and ends with `finished`. There is no `FAILED` line.
- No log contains a traceback, an error or a warning.
- The three steps whose failures the script would not flag were read by hand:
  - `note_cases`: the seven cases, the three M3 cases and the mirrored pair print the expected values
    (50, 50, 4/3, 25/18, 4/3, 5/2, 16/7; 280/3 with no axis). Identical to the smoke run.
  - `grid_bias`: the file is byte-identical to the reference.
  - `cbench`: 1,200 rows, 0 certificate disagreements, largest difference 5.7e-14.
- Exact tests: 7 of 7 passed, 1,500 examples each.
- No script was changed for the run.

## 2. W2 table, both eligibility columns

20,000 ticks per run. "As shipped" reads the rules pyfuzzylite fired (threshold 1e-5); "exact firing"
sets the threshold to 0. Brackets give the range over set-point intervals. The last column is the
replay of the recorded inputs through pyfuzzylite as shipped: 1,000 ticks, 30 alternating repetitions.

| Controller, output | Sensor | Eligible, as shipped | Eligible, exact firing | Reference, 12,000 ticks (as shipped / exact) | Replay speed-up [95% interval] |
| --- | --- | --- | --- | --- | --- |
| tank2, valve | ideal | 27.2% | 27.1% (0–76%) | 22.7% / 22.6% | 1.23x [1.21, 1.24] |
| tank2, valve | adc12 | 3.0% | 3.0% (0–9%) | 2.5% / 2.5% | 1.03x [1.02, 1.04] |
| tank2, valve | adc12_noise | 3.5% | 3.5% (0–11%) | 2.8% / 2.8% | 1.02x [0.98, 1.03] |
| tank2, valve | adc10 | 2.8% | 2.8% (0–8%) | 2.3% / 2.3% | 1.02x [1.02, 1.02] |
| tank, valve | ideal | 0.0% | 0.0% | 0.0% / 0.0% | 1.01x [1.00, 1.03] |
| tank, valve | adc12 | 0.0% | 0.0% | 0.0% / 0.0% | 1.00x [0.99, 1.00] |
| tank, valve | adc12_noise | 0.0% | 0.0% | 0.0% / 0.0% | 1.00x [1.00, 1.01] |
| tank, valve | adc10 | 0.0% | 0.0% | 0.0% / 0.0% | 1.00x [1.00, 1.00] |
| shower, cold | ideal | 19.3% | 0.5% (0–5%) | 18.6% / 0.4% | 1.11x [1.10, 1.11] |
| shower, hot | ideal | 18.9% | 0.0% (0–0%) | 18.2% / 0.0% | same replay as cold |
| shower, cold | adc12 | 44.9% | 44.8% (16–63%) | 44.9% / 44.9% | 1.36x [1.36, 1.37] |
| shower, hot | adc12 | 44.4% | 44.4% (16–63%) | 44.5% / 44.5% | same replay as cold |
| shower, cold | adc12_noise | 7.7% | 7.7% (2–13%) | 7.8% / 7.8% | 1.04x [1.04, 1.07] |
| shower, hot | adc12_noise | 7.3% | 7.3% (2–11%) | 7.4% / 7.4% | same replay as cold |
| shower, cold | adc10 | 55.2% | 55.2% (32–72%) | 55.2% / 55.2% | 1.58x [1.57, 1.58] |
| shower, hot | adc10 | 54.8% | 54.8% (32–72%) | 54.9% / 54.9% | same replay as cold |

The shares differ from the reference only because the run is longer. The first 12,000 ticks reproduce
the reference exactly: all 272 comparable set-point intervals are bit-identical, in both columns.

tank2 with the ideal sensor scores either 0% or about 75% in a set-point interval, and the 75% falls
on the intervals that follow a downward step. Its overall share therefore follows the schedule: 22.6%
over 12,000 ticks, 27.1% over 20,000, and 30% over one full cycle of the five set-points.

The replay uses the engine as shipped. shower with the ideal sensor exits on 18% of its replayed
defuzzifications, which matches the 19.3% column and not the 0.5% one.

## 3. W3 eligibility table

Identical to the reference in every rounded cell.

| Subject | Held-out accuracy | 0.00 interior | 0.00 edge | 0.25 interior | 0.25 edge | 0.50 interior | 0.50 edge | 0.75 interior | 0.75 edge |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.61 | 0.0% | 0.0% | 8.6% | 8.6% | 29.0% | 28.6% | 59.9% | 58.3% |
| 2 | 0.60 | 0.0% | 0.0% | 10.2% | 10.2% | 38.2% | 38.2% | 71.6% | 71.6% |
| 3 | 0.51 | 0.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 4 | 0.99 | 4.1% | 0.0% | 11.9% | 4.0% | 32.8% | 16.2% | 62.8% | 35.6% |
| 5 | 0.87 | 0.7% | 0.0% | 8.1% | 6.3% | 28.7% | 24.9% | 59.6% | 51.5% |
| 6 | 0.60 | 0.1% | 0.0% | 7.4% | 6.9% | 27.2% | 25.7% | 58.7% | 55.1% |
| 7 | 0.61 | 0.0% | 0.0% | 5.6% | 5.6% | 23.2% | 23.2% | 54.9% | 54.7% |
| 8 | 0.86 | 0.0% | 0.0% | 8.7% | 8.7% | 30.7% | 30.2% | 61.1% | 59.4% |
| 9 | 0.85 | 0.3% | 0.0% | 8.8% | 7.7% | 31.4% | 28.3% | 62.4% | 56.5% |
| median, all subjects | 0.61 | 0.0% | 0.0% | 8.7% | 7.7% | 30.7% | 28.3% | 61.1% | 56.5% |
| **median, varying output** | 0.73 | 0.1% | 0.0% | 8.7% | 7.3% | 29.8% | 27.0% | 60.5% | 55.8% |
| **range, varying output** |  | 0.0–4.1% | 0.0–0.0% | 5.6–11.9% | 4.0–10.2% | 23.2–38.2% | 16.2–38.2% | 54.9–71.6% | 35.6–71.6% |

"Varying output" leaves out subject 3. 292,292 ticks in all. Certificate cross-check against the two
engines: 0 disagreements in 28,800 tick-design checks.

## 4. W3 tick timing

Median over the nine subjects, 300 timed ticks each, 30 repetitions. Times in microseconds. Tick saving
is the share of the whole tick that the early exit removes.

| Design | Eligible (timed ticks) | Decode | NumPy engine | NumPy share of tick | NumPy tick saving | pyfuzzylite | pyfuzzylite share of tick | pyfuzzylite tick saving | Same, eight varying subjects: median [range] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 interior | 0.0% | 1492 | 15.5 | 1.0% | -0.0% | 7463 | 83.4% | 0.1% | 0.1% [-0.2, 5.0] |
| 0.00 edge | 0.0% | 1492 | 15.4 | 1.0% | -0.0% | 7521 | 83.6% | -0.2% | -0.3% [-1.2, 0.1] |
| 0.25 interior | 8.3% | 1492 | 14.2 | 1.0% | -0.0% | 5925 | 80.3% | 2.9% | 2.7% [1.5, 7.2] |
| 0.25 edge | 6.7% | 1492 | 14.0 | 0.9% | -0.0% | 5917 | 80.0% | 2.4% | 2.2% [1.0, 4.4] |
| 0.50 interior | 27.7% | 1492 | 13.0 | 0.9% | 0.1% | 4602 | 75.5% | 11.6% | 11.2% [9.9, 20.2] |
| 0.50 edge | 24.7% | 1492 | 12.7 | 0.9% | 0.1% | 4642 | 75.8% | 10.4% | 10.4% [4.2, 13.9] |
| 0.75 interior | 61.0% | 1492 | 11.6 | 0.8% | 0.2% | 3508 | 71.0% | 32.5% | 31.3% [27.0, 40.6] |
| 0.75 edge | 54.7% | 1492 | 11.5 | 0.8% | 0.2% | 3524 | 71.0% | 28.5% | 28.3% [13.9, 34.6] |

The first nine columns are `SUMMARY.md` as written. The last column is computed here from
`w3_bci.json`, because `SUMMARY.md` takes the timing medians over all nine subjects while the
eligibility rows leave subject 3 out. Decode time ranges from 1,362 to 1,617 microseconds across
subjects.

## 5. Speed-ups with intervals

**pyfuzzylite, uniform inputs** (1,000 inputs, 30 alternating repetitions):

| Controller | Without (ms) | With (ms) | Speed-up [95% interval] | Exits | Reference |
| --- | --- | --- | --- | --- | --- |
| tank2 | 3.17 | 1.48 | 2.15x [2.13, 2.18] | 65.0% | 2.12x |
| SimpleDimmer | 3.49 | 2.21 | 1.58x [1.57, 1.64] | 48.1% | 1.56x |
| shower | 8.50 | 6.58 | 1.29x [1.27, 1.31] | 30.2% | 1.28x |
| tip calculator | 9.02 | 8.10 | 1.11x [1.10, 1.14] | 13.4% | 1.06x |
| tipper | 5.12 | 5.12 | 1.00x [0.99, 1.01] | 0.0% | 0.98x |

**W2 replays**: last column of the table in section 2.

**W3 fuzzy stage alone** (median over the nine subjects, designs in the order of section 4):
pyfuzzylite 1.00x, 1.00x, 1.04x, 1.03x, 1.18x, 1.16x, 1.88x, 1.67x; NumPy engine 0.96x, 0.96x, 0.99x,
0.99x, 1.11x, 1.09x, 1.42x, 1.35x.

**W4, NumPy engine** (4,000 cases, 30 repetitions):

| Eligible share p | Measured [95% interval] | Conditional model | Flat model |
| --- | --- | --- | --- |
| 0.0 | 0.97x [0.96, 0.98] | 0.96x | 1.00x |
| 0.1 | 1.01x [1.00, 1.02] | 1.01x | 1.07x |
| 0.2 | 1.06x [1.05, 1.07] | 1.07x | 1.16x |
| 0.3 | 1.12x [1.11, 1.13] | 1.13x | 1.25x |
| 0.4 | 1.21x [1.20, 1.21] | 1.21x | 1.36x |
| 0.5 | 1.30x [1.28, 1.31] | 1.30x | 1.48x |
| 0.6 | 1.41x [1.40, 1.42] | 1.42x | 1.62x |
| 0.7 | 1.56x [1.55, 1.57] | 1.57x | 1.79x |
| 0.8 | 1.77x [1.76, 1.79] | 1.77x | 1.98x |
| 0.9 | 2.03x [2.00, 2.04] | 2.05x | 2.19x |
| 1.0 | 2.48x [2.45, 2.49] | 2.46x | 2.44x |

The conditional model stays within 1.1% of the measurement at every p. The flat model is up to 15% too
high. A failed check costs 3.0% [2.6%, 3.6%], and the model breaks even at p = 0.08. The intervals in
this table are computed here with the method of `summarize.py`; `SUMMARY.md` prints none for W4.

**W4, pyfuzzylite** and **scikit-fuzzy**: the overnight values are not usable. See sections 6 and 7.

**C microbenchmark** (Apple clang, `-O2`, one pass, no intervals): the check costs 8.5 to 9.7 ns. It
skips 142 to 174 ns of sampled centroid with a 101-point table, or 41 to 226 ns of closed-form
centroid. A full 25-rule inference takes 207.5 ns, 81% of it defuzzification.

## 6. Differences from the reference run

Deterministic results:

- **W1**: none. Every deterministic field of the 19 rows is identical to the last digit, in both
  firing modes.
- **W2**: none over the common 12,000 ticks. The overall shares change with the longer run (section 2).
- **W3**: 208 of 216 eligible shares are bit-identical. The other 8 belong to subject 2 (designs 0.50
  and 0.75): one or two ticks of 29,011 change, at most 0.007 points in an overall share. Subject 2's
  confidence quantiles differ by 1.2e-5; the other subjects differ by 8e-9 at most. Library versions
  are equal, so this is floating point on a different platform. No rounded cell and no quoted median
  changes. Nothing was tuned.
- The cross-check covers 28,800 checks instead of 21,600, because the full run checks 400 ticks per
  design. Both find 0 disagreements.

Timings:

- Python workloads run 1.3 to 1.7 times slower here than on the cloud machine (tank2 in pyfuzzylite:
  3.17 ms against 2.16 ms; the NumPy engine: 14.9 against 8.8 microseconds). The C code runs faster
  (207.5 ns against 340.6 ns for a full inference).
- Speed-up ratios agree with the reference wherever the reference had enough repetitions.
- W2 replays that read above 1.00x in the reference without eligible ticks were noise at 3
  repetitions: tank with the noisy sensor now reads 1.00x [1.00, 1.01], not 1.06x.
- W3 tick savings at low eligibility drop. The reference timed subjects 1 and 4 with 3 repetitions
  (2.9%, 5.7%, 18.1%, 35.0%); nine subjects with 30 repetitions give 0.1%, 2.9%, 11.6%, 32.5%.
- scikit-fuzzy speed-ups read 0.87x, 1.21x and 1.05x overnight. Two of them are impossible: the
  measured shares allow at most 1.03x, 1.04x and 1.11x.
- W4 with pyfuzzylite departs from the conditional model by up to 21% overnight (p = 0.4), against
  12% in the reference.

## 7. Which timings can be quoted

The machine was never idle. Over the run the one-minute load average had a median of 2.17 (1.0 of it is
the run), stayed between 1.41 and 5.01, and was above 3 for 10% of the minutes. The load log of the run, which is
not in the repository, lists the five busiest processes every five minutes: background software was
present in most snapshots, and other work sessions, a browser tab, an editor, file indexing and a
contacts sync appeared at times. Processes other than the run took a median of 25% of a core in a
snapshot and 140% or more in one snapshot out of ten.

The effect is visible in the data as phases of a minute or so in which everything runs 20% to 40%
slower. A step that alternates the two variants inside each repetition cancels such a phase. A step
that times each variant in its own block does not.

| Step | Window | Load: median, max | How the two variants are timed | Verdict |
| --- | --- | --- | --- | --- |
| `cbench` | 23:59:52, 8 s | 2.7 | one pass, no repetitions | Indicative only |
| `w1_corpus` (defuzzification share) | 00:00–00:21 | 2.7, 4.7 | a share inside one process | Usable to the nearest point or two |
| `pyfuzzylite` | 00:42–01:09 | 2.0, 2.9 | alternating, 30 repetitions | **Quotable** as ratios with intervals |
| `skfuzzy` | 01:09–01:15 | 3.5, 5.0 | separate blocks | Speed-ups **not quotable**; shares usable |
| `w2_loop` | 01:15–03:07 | 2.2, 5.0 | alternating, 30 repetitions | **Quotable** as ratios with intervals |
| `w3_bci` | 03:39–05:31 | 2.1, 3.4 | fuzzy stage alternating; decode in one block per subject | **Quotable** as medians over subjects with ranges; shares of the tick good to about 2 points |
| `w4_lean` | 05:31–05:32 | 2.1, 2.2 | separate blocks, 37 s in all | **Quotable**: every plain time is within 1.1% of the prediction |
| `w4_fuzzylite` | 05:32–05:36 | 2.3, 2.7 | separate blocks, 9 repetitions | **Not quotable** |

Evidence for the two rejected steps:

- `skfuzzy`: inside one block the per-repeat times go from 6.2 to 8.3 and back to 5.7 ms.
- `w4_fuzzylite`: the plain blocks at p = 0.2, 0.3 and 0.4 ran 28% to 36% slower than the reference
  timings of the same step predict, and those reference timings disagree with each other by 7% where
  the reference run shows no difference.

Absolute times are indicative everywhere. Inside a step the same measurement drifts by 8% to 27%
between repetitions.

### Repeat of the two rejected steps

Both steps were repeated three times on 19 November between 05:53 and 06:20, with the same
commands and parameters, into `results/laptop-i9-16cpu-32gb-repeats/`. The
overnight results are untouched. The load was the same as overnight (median 2.2).

scikit-fuzzy, shower, speed-up with the early exit [95% interval]:

| Universe points | Defuzzification share | Largest possible speed-up | Overnight | Repeat 1 | Repeat 2 | Repeat 3 |
| --- | --- | --- | --- | --- | --- | --- |
| 101 | 10.7–11.1% | 1.03x | 0.87x | 1.00x [0.99, 1.01] | 1.02x [0.99, 1.06] | 1.00x [0.98, 1.03] |
| 201 | 13.7–14.0% | 1.04x | 1.21x | 1.02x [0.98, 1.06] | 1.03x [1.03, 1.06] | 1.04x [1.03, 1.08] |
| 1001 | 32.3–32.6% | 1.11x | 1.05x | 1.09x [1.05, 1.11] | 1.10x [1.08, 1.12] | 1.09x [1.07, 1.11] |

W4 with pyfuzzylite, measured speed-up against the two models (median of the three repeats, with the
lowest and highest measurement):

| Eligible share p | Measured (lowest–highest) | Conditional model | Flat model |
| --- | --- | --- | --- |
| 0.0 | 1.01x (0.99–1.01) | 1.00x | 1.00x |
| 0.1 | 1.09x (1.07–1.10) | 1.07x | 1.11x |
| 0.2 | 1.16x (1.16–1.18) | 1.16x | 1.25x |
| 0.3 | 1.25x (1.23–1.28) | 1.27x | 1.42x |
| 0.4 | 1.42x (1.41–1.50) | 1.42x | 1.65x |
| 0.5 | 1.63x (1.62–1.64) | 1.63x | 1.96x |
| 0.6 | 1.96x (1.88–1.97) | 1.94x | 2.43x |
| 0.7 | 2.50x (2.42–2.56) | 2.44x | 3.19x |
| 0.8 | 3.64x (3.52–3.70) | 3.41x | 4.62x |
| 0.9 | 6.25x (6.11–6.36) | 6.08x | 8.39x |
| 1.0 | 43.8x (43.5–45.2) | 44.5x | 43.9x |

In the three repeats the conditional model stays within 9% of the measurement at every p, and the
median gap of a repeat is 0.7% to 2.3%. The largest gaps are at p = 0.8 (8.6% and 8.1% in two repeats).
The flat model is up to 37% too high.

The calm criteria were written in `RUN-NOTES.md` before the repeats were read, and they did not all pass:

- W4: the reference timings are calm in all three repeats (0.2%, 0.2% and 0.6% apart, against 7.1%
  overnight). All 11 mixtures are calm in repeats 1 and 3; in repeat 2 four of them miss the 5% limit
  by up to 3 points.
- scikit-fuzzy: 8 of the 9 rows miss the limit of 1.10 between the slowest and fastest repetition, with
  values of 1.09 to 1.19 (overnight: up to 1.46). The limit was too strict for this machine: its
  ordinary jitter is 5% to 8% per repetition. The three repeats agree with each other to within 0.03,
  and none exceeds the largest possible speed-up by more than 0.002. The overnight values did neither.

So the repeats are consistent but not clean by the stricter test. Treat them as supplementary. A robust
fix is to alternate the two variants in `skfuzzy_cycle.py` and `w4_sweep.py`, as the other scripts do.
That changes the scripts, so it was not done.

## 8. Not covered

- `run_overnight.sh` does not flag a failure in `note_cases`, `grid_bias` or the last stage of
  `cbench`. Their logs were read by hand instead.
- The RoboDK probe (`robodk_probe.py`) was not run.
- The two block-timed steps (`skfuzzy` and `w4_fuzzylite`) are reported from their repeats. The
  scripts were not changed to alternate the two variants.
