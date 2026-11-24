# The joint controller on recorded UR5 inputs: report

The plan and its rules are in [PROTOCOL.md](PROTOCOL.md), fixed before any recording was read. The note took these results in on 24 November 2026; the section "What this
added to the note" says where.

The joint controller is the third controller of the study. It is a fuzzy proportional-derivative
controller built from the recipe of Passino and Yurkovich: two inputs (the tracking error of a robot
joint and the change of that error), 25 rules, five output terms. Its inputs come from recordings of
a UR5 arm published by NIST: 18 recordings sampled at 125 Hz. The gains were set from one recording
and the rates measured on others. The robot ran under its own controller, so everything here is open
loop.

Two things vary. The **core share** is the fraction of each input term that is flat at membership 1:
0 gives textbook triangles, and 0.25, 0.5 and 0.75 give wider flat tops. The **layout** of the output
terms is either the textbook one, in which each term overlaps its two neighbours (called `passino`
in the files), or one in which the terms do not overlap (`interior`).

| Phase | What it measures | Where and when | State |
| --- | --- | --- | --- |
| 1 | How often the early exit applies | The laptop, 23 November | Done, every required check passed |
| 2 | Time per inference of sampling, the early exit and a closed form | An Amazon EC2 t3.large instance, 24 November, 02:48 to 03:45 UTC | Done, exit status 0, every required check passed |

What each phase found, in one line:

- **Phase 1**: with textbook input terms the early exit almost never applies (0.6% of the samples);
  the rate rises with the flat tops, to 70.7% at core share 0.75.
- **Phase 2**: a closed form reproduces the engine's sampled centroid in both layouts, with
  overlapping terms too, and it is faster than the early exit in all 80 cells.

## Phase 1. Exit rates

**Result.** The exit rate is the fraction of samples at which every fired rule points to one output
term, so that the result is that term's axis. On the two test recordings, with the gains of the
calibration recording, the median over the five moving joints was:

| Core share | 0 | 0.25 | 0.5 | 0.75 |
| --- | --- | --- | --- | --- |
| Exit rate, gains from the 99th percentile | 0.6% | 17.6% | 41.6% | 70.7% |
| Gains from the 95th percentile | 3.5% | 18.3% | 40.5% | 67.8% |
| Gains from the 99.9th percentile | 0.1% | 22.1% | 49.8% | 76.4% |

The rate does not depend on the layout, because the exit condition looks only at which rules fire.

- **Joints.** At core share 0.5 the five joints range from 38.8% to 46.9%. The sixth joint does not
  move in any recording (its target spans less than 1 degree) and is left out of every median.
- **Other recordings, same gains.** Half-speed recordings with the heavier payload or a cold start
  give 39.8 to 42.5% at core share 0.5. Full-speed recordings give 44.8 to 49.2%, and 4.4 to 6.0% at
  core share 0.
- **Each condition with its own gains.** Half speed gives 41.6 to 43.2% at core share 0.5 and full
  speed 51.7 to 58.4%.

**Checks.** On 40,800 rows per design, the exit decision computed directly from the inputs agreed
with both engines on every row. Every early exit was within 6 × 10⁻¹⁶ of the output range of the
sampled centroid on the grids that satisfy the grid condition. On a grid that does not (200 samples),
the gap reached 0.009 of a grid step.

## Phase 2. Timing

**Result.** In both layouts a closed form gave the engine's sampled centroid without sampling, and it
was the faster exact method everywhere. For the layout without overlap it is the direct formula of the
earlier experiments. For the layout with overlap it adds one correction per pair of neighbouring
terms, after Van Broekhoven (2007, Section 3.2.4). The ratio of the closed form to the early exit had
its 95% interval above 1 in all 80 cells (5 joints × 4 core shares × 2 layouts × 2 engines). The
lowest interval bound was 14.3 with pyfuzzylite and 1.60 with the NumPy engine.

The early exit itself behaved as before: its gain over sampling follows the exit rate, from nothing
at core share 0 to about 2 times at core share 0.75 with pyfuzzylite.

Each figure is the median over the five joints, with the lowest and highest joint in brackets.

**pyfuzzylite, 240 samples.**

| Layout | Core share | Exit rate on the timed rows | Sampling, ms | Early exit over sampling | Closed form over sampling | Closed form over early exit |
| --- | --- | --- | --- | --- | --- | --- |
| Overlap | 0 | 1.0% | 7.42 | 1.01× [0.98, 1.07] | 84.6× [81.7, 87.3] | 83.7× [76.0, 88.5] |
| Overlap | 0.25 | 14.3% | 5.74 | 1.09× [1.06, 1.15] | 67.6× [66.8, 69.5] | 62.2× [58.6, 65.0] |
| Overlap | 0.5 | 36.7% | 4.43 | 1.29× [1.26, 1.34] | 52.8× [51.4, 55.2] | 41.3× [38.4, 43.6] |
| Overlap | 0.75 | 65.3% | 3.48 | 2.02× [1.83, 2.64] | 44.2× [40.3, 44.9] | 21.1× [15.3, 24.3] |
| No overlap | 0 | 1.0% | 7.35 | 1.02× [0.99, 1.07] | 85.7× [83.5, 87.0] | 83.4× [80.0, 88.1] |
| No overlap | 0.25 | 14.3% | 5.70 | 1.09× [1.07, 1.14] | 66.0× [63.3, 67.9] | 59.5× [57.8, 62.4] |
| No overlap | 0.5 | 36.7% | 4.32 | 1.26× [1.23, 1.34] | 53.1× [52.3, 54.6] | 41.3× [39.4, 44.4] |
| No overlap | 0.75 | 65.3% | 3.44 | 2.06× [1.85, 2.63] | 42.7× [39.8, 45.1] | 20.5× [15.1, 24.4] |

**NumPy engine, 241 samples.**

| Layout | Core share | Sampling, µs | Early exit over sampling | Closed form over sampling | Closed form over early exit |
| --- | --- | --- | --- | --- | --- |
| Overlap | 0 | 19.5 | 1.00× [0.94, 1.00] | 2.85× [2.53, 2.86] | 2.85× [2.54, 3.03] |
| Overlap | 0.25 | 17.9 | 1.07× [1.03, 1.08] | 2.84× [2.70, 2.94] | 2.73× [2.50, 2.77] |
| Overlap | 0.5 | 16.4 | 1.17× [1.11, 1.20] | 2.85× [2.53, 2.96] | 2.47× [2.16, 2.56] |
| Overlap | 0.75 | 14.2 | 1.44× [1.41, 1.67] | 2.82× [2.58, 2.90] | 1.84× [1.69, 2.02] |
| No overlap | 0 | 19.6 | 0.95× [0.95, 1.06] | 3.22× [3.02, 3.43] | 3.32× [2.84, 3.60] |
| No overlap | 0.25 | 17.5 | 1.06× [1.01, 1.13] | 3.09× [2.99, 3.32] | 2.97× [2.65, 3.14] |
| No overlap | 0.5 | 15.9 | 1.16× [1.11, 1.20] | 2.99× [2.74, 3.06] | 2.59× [2.37, 2.72] |
| No overlap | 0.75 | 14.0 | 1.46× [1.39, 1.58] | 2.85× [2.69, 2.97] | 1.99× [1.80, 2.06] |

**What the protocol said these results would mean, written before the run.**

- *Layout with overlap.* "If the interval of the speed-up of `overlap` over `exit` lies above 1 in a
  cell, the closed form is the faster exact method there even with overlapping terms, and the early
  exit's speed-up holds only against sampling." This is the case in all 40 cells.
- *Layout without overlap.* "The expected result is the pattern of E1: `direct` faster than `exit`."
  This is the case in all 40 cells. The ratios with pyfuzzylite, 21 to 83 times, are close to those
  of the left–right EEG controller in E1, 22 to 75 times.
- No cell failed an output check.

**The early exit against sampling, cell by cell.** At core shares 0.5 and 0.75 its interval lies
above 1 in all 20 cells of each engine. At 0.25 it does in all 10 cells with pyfuzzylite and in 5 of
10 with the NumPy engine. At core share 0, where at most 9.7% of the timed rows exit, it lies above 1
in 3 of 10 cells with pyfuzzylite and in none with the NumPy engine, where one cell lies below 1: the
check then costs about what it saves.

**Checks before timing.** All passed.

- The closed forms of the sampled sums agreed with brute-force sums on 100,001 clipping heights.
- On 2,000 random activation vectors per layout, the closed forms were within 2 × 10⁻¹⁵ of the output
  range of the sampled centroid, and the continuous version within 2 × 10⁻¹⁶ of the centroid in exact
  arithmetic.
- On the 300 timed rows of every joint, the early exit was within 5 × 10⁻¹⁶ of the range of the
  sampled centroid and the closed form within 2 × 10⁻¹⁵.

**The continuous centroid.** The same closed form with exact areas gives the continuous centroid. It
differs from the sampled centroid by up to 2.3 × 10⁻⁵ of the range, which is the engine's own
discretisation error. It costs about the same as the sampled version with pyfuzzylite and is 10 to
18% faster with the NumPy engine.

**Why the two engines differ so much.** pyfuzzylite evaluates the output at each of the 240 samples
in Python, so sampling takes milliseconds and a closed form removes almost all of it. The NumPy
engine samples with array operations in about 15 to 20 µs, so there is less to remove.

## Limits

**Of the machine.** Phase 2 ran on the Amazon EC2 t3.large instance of the earlier experiments (Intel
Xeon Platinum 8259CL at 2.5 GHz), with what was already there: no new instance and no change of
setting.

- **It is a burstable instance, and its two logical CPUs are the two threads of one core.** The run
  was pinned to one of them. The other was idle most of the time (busy 0.6% in the median repeat,
  9.4% at most), but pinning does not isolate the run from it.
- **The host took the CPU away part of the time.** On the pinned CPU this steal time was 5.1% in the
  median repeat and 10.6% at most. The process itself was on the CPU for 100.0% of the wall time in
  the median repeat and 99.8% at least; in 5 of 6,720 timed blocks it was off the CPU for more than 2%
  of the block.
- **What this does to the figures.** Absolute times are those of this machine and include the steal
  time. The ratios compare variants timed in rotating order within the same repeat, and their
  intervals are computed over the 24 repeats, so they carry this noise. No repeat was dropped.
- **CPU credits.** The balance was 864, the maximum, before the run, and 844 at its lowest. No surplus
  credit was used, and the credit mode was left as it was.
- **The machine was quiet at the start**: load 0.00, no other timed job, 0.3% of the machine in use
  over the 5 seconds before timing.

**Of the experiment**, as stated in the protocol before any data was read.

- **Open loop.** The exit rate says how often this controller could exit on the recorded errors, not
  how the robot would move with this controller in the loop.
- **One robot and one motion program**, at two speeds and with two payloads.
- **Our choices.** The controller is a textbook recipe, and the rule that sets its gains is ours. The
  exit rate at core share 0.5 moves from 40.5% to 49.8% across the three gain rules tried.
- **Five joints, not six**, because the sixth does not move. Phase 2 therefore has 80 cells, not 96.
- **The timed rows** are 300 consecutive samples from the middle of one recording. Their exit rates
  (1.0%, 14.3%, 36.7% and 65.3%) are close to those of the whole test recordings.

## What this added to the note

The note (`paper/NOTE.md`) was restructured around its three controllers on 24 November 2026, after
Phase 2, and took in the following. The wording is the note's; this list only says where each result
went.

1. **A third controller on robot data** (Table 1 and section 2). It supports both findings of the
   note. The exit rate is set by the design and its inputs: almost none with textbook terms, more with
   flat tops. Where a closed form of the sampled centroid exists, it is the faster exact method.
2. **Overlap does not protect the early exit** (section 1, "Direct formula"; section 3, "Joint
   controller"). The note used to say that the direct formulas need output terms that do not overlap.
   It now says that they need symmetric output terms of equal width whose axes satisfy the grid
   condition, and that with overlap between neighbouring terms the formula subtracts the contribution
   of each overlap. The sentence "An analytic method exists for that case; we did not time it" is gone,
   because this experiment timed it.
3. **The timings** (section 3, "Joint controller", and Figure 4): the closed form within 2 × 10⁻¹⁵ of
   the range of the sampled centroid, 21 to 84 times faster than the early exit with pyfuzzylite and
   1.8 to 3.3 times with the NumPy engine, in all 80 cells; the early exit 1.0 to 2.1 times faster than
   sampling with pyfuzzylite, and level with it at core share 0.
4. **The exit rates** (section 3, "Exit rate", and the caption of Figure 3): 0.6% and 41.6% at core
   shares 0 and 0.5 on the two test recordings, 4.4 to 6.0% and 44.8 to 49.2% on the nine full-speed
   recordings with the same gains.
5. **The limits of the machine** (section 2, "Engines and machines"): the steal time of this run and
   of E1, and that absolute times are indicative.
6. **The 200-sample grid** (section 2, "Engines and machines"): only the axis at 0 satisfies the grid
   condition there, and the early exit was up to 0.009 of a grid step from the sampled centroid.
7. **Three references**: Van Broekhoven's thesis, Passino and Yurkovich's textbook and the NIST data
   set.

The note calls the closed form of both layouts a direct formula; the result files call it `overlap`
for the layout with overlap and `direct` for the layout without.

## Files

- Phase 1: `results/laptop-i9-16cpu-32gb/phase1/` (`phase1.json`, `phase1_summary.md` and its `run.log`).
- Phase 2: `results/ec2-xeon-2cpu-8gb/`, copied back from the instance. The run is `phase2/` (`phase2.json`,
  `phase2_summary.md`, its `run.log`, start and end times in `marks`, and `exit_code`). `env/` is the
  environment, and `phase2-quick/` the smoke run, which is not a result.
- The 12 files of that folder were compared with their SHA-256 on the instance after the copy; all
  match.
- `scripts-as-run.sha256` lists the 36 files as they were copied to the instance for Phase 2.
- [`../results-as-recorded.sha256`](../results-as-recorded.sha256) has the SHA-256 of every result
  file as its run left it. Host names, paths and the names of other programs were replaced in some
  of them afterwards, as the main [`README.md`](../../README.md) describes; no measurement changed.
