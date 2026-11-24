# Protocol: a third controller, on recorded robot data

Written on 23 November 2026, before any exit rate, gain or statistic of the robot recordings was
computed. Read before writing it: the column list of the data set (`UR5TestResult_header.txt`), the
NIST page that lists its files and gives the sampling rate, and the size of the one recording already
downloaded. No value of any recording was read.

A section is frozen once its script has run in full. Later changes go to the last section,
"Deviations", with the reason and whether they could alter a result.

## Question

The note has two controllers. tank2 is published, but its inputs are drawn uniformly. The governor
runs on recorded data, but its inputs are the outputs of an EEG classifier. In both, the output terms
do not overlap, so both have a direct formula, and the direct formula was faster than the early exit
in every timed case. This experiment adds a fuzzy PD controller fed with the recorded tracking errors
of an industrial robot arm, and asks two questions:

1. **Exit rate.** How often does the early exit apply on recorded robot inputs, per joint, core share
   and operating condition?
2. **Speed where the simple direct formula does not apply.** With output terms that overlap, how does
   the early exit compare with sampling and with a closed form that corrects for the overlap?

## Data

NIST, *Degradation Measurement of Robot Arm Position Accuracy*, DOI 10.18434/M31962, public. A
Universal Robots UR5 runs a planned grid movement, and its controller state is logged at 125 Hz. There
are 18 recordings: half and full speed with payloads of 1.6 lb and 4.5 lb, and a cold start at half and
full speed with 4.5 lb, three tests each. The files go to `inputs/replication/nist-ur5/`, with their
SHA-256 in `SHA256SUMS`. Git tracks only that list.

| Role | Recordings (`UR5TestResult_…csv`) |
| --- | --- |
| Calibration | `HalfSpeed_payload1.6lb_1` |
| Primary test | `HalfSpeed_payload1.6lb_2`, `HalfSpeed_payload1.6lb_3` |
| Secondary | the other 15 |

The calibration recording only sets the input gains. No exit rate is reported on it.

**Signals, per joint J1 to J6 and per row.**

- Error e = target joint position − actual joint position, in rad (columns
  `ROBOT_TARGET_JOINT_POSITIONS` and `ROBOT_ACTUAL_JOINT_POSITIONS`).
- Change in error ė = target joint velocity − actual joint velocity, in rad/s (columns
  `ROBOT_TARGET_JOINT_VELOCITIES` and `ROBOT_ACTUAL_JOINT_VELOCITIES`).

Both are recorded by the robot. Nothing is differentiated or filtered. Each row is one controller
tick. Rows with a value that is not finite in these four columns are dropped and counted.

**Moving joints.** A joint whose target position spans less than 1 degree (0.01745 rad) in a recording
is static in that recording. Static joints are reported on their own rows and left out of every median.

## The controller

A fuzzy PD controller built with the recipe of Passino and Yurkovich (1998, Section 2.2: Figure 2.9 and
Table 2.1), one instance per joint. Nothing in it is chosen from the robot data except the two input
gains, which follow the rule below.

- **Inputs.** eₙ = clip(g₀·e, −1, 1) and ėₙ = clip(g₁·ė, −1, 1). Each has five terms, NB, NS, Z, PS
  and PB (negative big to positive big), centred on −1, −0.5, 0, 0.5 and 1. They form a partition: the
  degrees add up to 1 at every input. The two outer terms stay at 1 beyond the range. The shapes come
  from `experiments/reference/lean_engine.py`, function `input_partition`, unchanged. At core share 0
  they are the triangles of Passino's Figure 2.9. Core shares 0.25, 0.5 and 0.75 give flat tops on that
  fraction of the range, as for the governor.
- **Rules.** Passino's Table 2.1: for error index i and change index j, each from −2 (NB) to 2 (PB),
  the output index is −(i + j), held between −2 and 2. That makes 25 rules.
- **Output.** Range −30 to 30, five triangles centred on −20, −10, 0, 10 and 20, in two layouts:
  - **Passino layout** (primary): half-width 10, as in Figure 2.9. Neighbouring terms overlap. Every
    term lies inside the range, so all five are certified for the early exit.
  - **Interior layout** (control): half-width 5. The terms touch at their feet and do not overlap, so
    the direct formula of the note applies.
- **Operators.** AND, implication and aggregation are minimum, minimum and maximum; the output is the
  centroid. Passino's own defuzzifier, equation (2.1), adds the areas of the clipped terms and needs no
  sampling, so it is not used: the early exit is meant for an engine that samples the maximum.
- **Gains, fixed now.** For each joint, g₀ = 1 / P99(|e|) and g₁ = 1 / P99(|ė|) over all rows of the
  calibration recording, where P99 is the 99th percentile. Sensitivity: the same with P95 and with
  P99.9, reported next to the primary values and never in their place. A joint whose P99 is 0 is
  reported and left out.

That gives eight designs per joint: four core shares times two layouts.

**Engines and sample grids.** Chosen so that every output centre meets the grid condition of the note,
2(c − y₀)/Δ an integer:

- The NumPy engine of the note (`lean_engine.LeanMamdani` with the table above): 241 points from −30 to
  30, Δ = 0.25.
- pyfuzzylite 7.1.1: `Centroid 240`, cell midpoints, Δ = 0.25.
- For an untimed check only: pyfuzzylite `Centroid 200`, Δ = 0.3. On this grid only the centre 0 meets
  the condition.

## What the definitions already imply

Written before any data were read. These are checks for the scripts, not results.

- Whether the early exit applies does not depend on the layout. In both layouts all five output terms
  are certified, so the early exit applies exactly when every fired rule points to one term.
- In normalised inputs the exit region is the governor's at the same core share, because the rule table
  is the governor's with the sign flipped.
- At core share 0 the early exit applies, apart from sets of zero area, only when |eₙ| and |ėₙ| are both
  at least 0.5 and have the same sign. There every fired rule points to PB, or every one to NB.
- In the Passino layout at most two neighbouring output terms are above zero at any point, so
  max(A, B) = A + B − min(A, B). The centroid is therefore Σ cₖSₖ − Σ mₖOₖ over Σ Sₖ − Σ Oₖ, where Sₖ
  is the area of clipped term k, Oₖ the area of the overlap of terms k and k + 1, and mₖ the midpoint
  between their centres. The overlap is min(αₖ, αₖ₊₁, ramp up, ramp down), which is symmetric about
  mₖ; with h = min(αₖ, αₖ₊₁, 0.5) its exact area is 10·h·(1 − h), and a clipped term has exact area
  10·(2α − α²). This is the modified transformation function method of Van Broekhoven (2007, Section
  3.2.4) for this partition. The same identity holds for the engine's sampled sums, because every centre
  and every midpoint lies on both aligned grids. A closed form therefore exists for this layout too, and
  the early exit is expected to lose against it, as it lost against the direct formula in E1.

## Phase 1: exit rates, no timing

Script `ur5_exit_rates.py`. It can run on any machine; on the shared laptop it goes through the shared
CPU queue.

**Reported.**

- **Primary.** The exit rate per moving joint and design over all rows of the two primary test
  recordings, and its median over moving joints. The exit rate is the fraction of rows that take the
  early exit.
- **Secondary A, one controller for every condition.** The calibration gains, applied unchanged to each
  of the other 15 recordings.
- **Secondary B, one controller per condition.** For each condition, gains from its test 1 and exit
  rates on its tests 2 and 3.
- **Context.** The gains with their P95 and P99.9 alternatives, the share of rows with an input clipped
  at ±1, the number of rows per recording, and the 5th, 50th and 95th percentiles of |eₙ| and |ėₙ| over
  the test rows.

**Checks, required.**

- Whether the early exit is taken, computed in vector form, agrees with both engines on 400 random rows
  per joint, design and recording (seed 20261123). pyfuzzylite fires above an activation of zero, as in
  E4. Any disagreement stops the phase.
- On those rows, the early exit and the sampled centroid agree to within 10⁻⁹ of the range on both
  aligned grids.

**Reported without a threshold.** The largest gap between the early exit and the sampled centroid on
the `Centroid 200` grid, in output units and in grid steps.

## Phase 2: timing

Script `ur5_timing.py`. Machine, fixed on 23 November: the Amazon EC2 t3.large instance of
E1 to E4, under the same credit checks. The time slot is agreed before it runs. The section "Rules
common to the timed experiments" of `experiments/follow-ups/PROTOCOL.md` applies unchanged: blocks,
rotating orders of the variants, 24 repeats, the ratio of medians with a 95% bootstrap interval over
repeats (10,000 resamples), no repeat dropped, outputs compared before timing, machine and load
recorded, one thread for the numeric libraries.

**Variants.**

| Name | What runs | Layouts |
| --- | --- | --- |
| `sampled` | The engine as shipped: the output is sampled and summed on every inference | both |
| `exit` | The symmetry check, then sampling when it fails | both |
| `overlap` | The closed form of the engine's sampled sum, corrected for each overlapping pair | Passino |
| `overlap_cont` | The same with exact areas: the continuous centroid | Passino |
| `direct` | Σ cᵢ S(aᵢ) / Σ S(aᵢ), the closed form of the sampled sum, with m = 20 | interior |

`overlap` and `overlap_cont` use the identity in "What the definitions already imply", the modified
transformation function method of Van Broekhoven (2007, Section 3.2.4). On the thesis's own benchmark
it was the fastest exact method, about 2.5 times as fast as the slope-based method of Section 3.2.3 with
the minimum (Table 3.4), so it is the comparator here and the slope-based method is not timed. Both are
written as pyfuzzylite defuzzifiers and as methods of the NumPy engine. The sampled sums of a clipped
term and of an overlap are written in closed form for each grid and checked against brute-force sums,
as S(a) was. Required before any timing: `overlap` agrees with `sampled` to within 10⁻⁹ of the range,
and `overlap_cont` agrees with `symexit.centroid_exact`, in exact arithmetic, to within 10⁻¹² of the
range on 2,000 random activation vectors. The gap between `overlap_cont` and `sampled` is the engine's
own discretisation error. It is reported, not required.

**Inputs.** For each moving joint, 300 consecutive rows from the middle of `HalfSpeed_payload1.6lb_2`,
normalised with the calibration gains. A NumPy-engine block passes over them 20 times. The cells are 6
joints × 4 core shares × 2 layouts × 2 engines.

**What it can change, decided now.**

- **Passino layout.** If the interval of the speed-up of `overlap` over `exit` lies above 1 in a cell,
  the closed form is the faster exact method there even with overlapping terms, and the early exit's
  speed-up holds only against sampling. If it lies below 1, the cell is a case in which the early exit
  beats the fastest exact method we know for this layout, and the report says so plainly.
- **Interior layout.** The expected result is the pattern of E1: `direct` faster than `exit`. If it is
  not, the report says so.
- A cell that fails an output check is reported as failed and used nowhere.

## Limits, stated now

- **Open loop.** The UR5 was driven by its own controller. The exit rate says how often our controller
  could exit on these errors, not how the robot would behave with our controller in the loop.
- **One robot and one motion program.**
- **Our choices.** The design is a textbook recipe; the gains follow the rule above, which is ours.

## Files

In `experiments/ur5/`: this protocol; `joint_controller.py` (the eight designs, their pyfuzzylite
text, the `overlap`, `overlap_cont` and `direct` defuzzifiers); `test_joint_controller.py`; `ur5_exit_rates.py`;
`ur5_timing.py`; `REPORT.md`, the results of both phases; `run_phase2.sh`, which runs Phase 2 on the instance (checks, tests, quick run, one
detached full run); results in `results/`. Data in `inputs/replication/nist-ur5/`.

## References

- NIST. [Degradation Measurement of Robot Arm Position Accuracy](https://www.nist.gov/el/intelligent-systems-division-73500/degradation-measurement-robot-arm-position-accuracy). DOI 10.18434/M31962.
- K. M. Passino and S. Yurkovich. Fuzzy Control. Addison Wesley Longman (1998). Section 2.2, Figure 2.9,
  Table 2.1 and equation (2.1).
- E. Van Broekhoven. [Monotonicity aspects of linguistic fuzzy models](https://biblio.ugent.be/publication/469506).
  PhD thesis, Ghent University (2007). Chapter 3, Sections 3.2.3 and 3.2.4, Tables 3.2 to 3.4.

## Deviations and notes

**23 November, before anything ran.** The first version named the slope-based method of Section 3.2.3
as the comparator and left Section 3.2.4 out. Reading Section 3.2.4 showed that it is a closed form
for this layout and the faster of the two, so it replaced the slope-based method. Nothing had been
computed; the change makes the comparison harder for the early exit, not easier.

**23 November, first quick run of Phase 1, stopped by the reader.** The tests passed (27 of 27). The
quick run stopped before any check or rate: the recordings are not plain CSV. Each row is written as
a Python tuple of lists, `([t], [J1, …, J6], …)`, with 73 numbers and no header line. To fix the
reader, the structure of the first six and last two lines of the calibration recording was printed:
lengths, separators and the first 40 to 60 characters. Those characters showed the time stamp and
the first target positions of J1 to J3, which are about −27, −80 and 57. These are not radians
(radians cannot exceed 2π), so positions are in degrees, and velocities presumably in degrees per
second; the header gives no unit. Changes, all before any check or rate was computed:

- The reader removes brackets and parentheses before splitting each row.
- The unit of the positions is detected per recording (degrees when some position exceeds 2π in
  magnitude) and must be the same for all; otherwise the run stops.
- "Signals" above says rad and rad/s; read degrees and degrees per second. The gains make every
  exit rate independent of the unit. The static-joint threshold stays at 1 degree, now applied in the
  detected unit (it was coded as 0.01745, which in degrees would have been 0.017 degrees).

Could it alter a result? Only which joints count as static, and in the direction the protocol meant.

**23 November, Phase 1 ran in full on the laptop** (`results/phase1-20261123-1855/`, 18:55 to 20:32,
through the shared CPU queue, one numeric thread, exit 0). **Phase 1 is frozen from that run.** Before
it, and after the quick run, only the layout of the summary changed (blank lines before tables). All
required checks passed: 40,800 rows per design, no disagreement between the vector-form exit decision
and either engine, and every early exit within 6 × 10⁻¹⁶ of the range of the sampled centroid on the
aligned grids. On the `Centroid 200` grid the largest gap was 0.009 of a grid step.

J6 is static in all 18 recordings (its target spans less than 1 degree), so it is left out of every
median, and Phase 2 times J1 to J5: "for each moving joint", as written above. The summary still lists
J6's rates, computed with gains from its tracking noise.

**Phase 2 code, written on 23 November while Phase 1 ran, before any timing.** `joint_controller.py`
gained the closed forms (`s_nodes`, `s_midpoints`, `weights`, `closed_form` and the two wrappers), and
`ur5_timing.py` was written as specified above. The tests grew to 40, all passing, including the closed
forms against both engines and against exact arithmetic. A quick run on the laptop (`--quick`, J1 only,
60 rows, 3 repeats; not a result) passed every check and showed that a pyfuzzylite inference with
sampling takes about 28 ms here, so the full run will take about 3.5 to 4.5 hours.

**23 November, launcher for Phase 2, before any timing.** `run_phase2.sh` was added. It changes no
parameter. It looks at the machine before anything runs (load, CPU use and steal over 5 seconds,
memory, disk, held `timed.lock` files and running timing scripts of every copy). It checks the copied
files against a SHA-256 list, then builds the environment with `env_setup.sh` and runs the 40 tests and
the quick run. Only then does it start one full run, detached from the session, recording the
process ID, the start and end times and the exit code. Only the two recordings Phase 2 reads, and
`SHA256SUMS`, are copied. The credit rule of the follow-up runs applies: the credit mode and
`CPUCreditBalance` are read first, the mode is not changed, and below 300 credits the run waits.
One CPU at 100% for 4.5 hours spends about 110 credits more than the instance earns.

**24 November, 02:48 UTC. Phase 2 started on the instance; it is frozen from that moment.**
The files ran as copied: 36 files, checked on the
instance against their SHA-256 list (the archive's own SHA-256 starts `486e553d`). This note was
written after the copy, so the copy of this file on the instance ends one note earlier.

- **Before the start.** Credit mode unlimited, as on 19 November and not changed; `CPUCreditBalance`
  864, the maximum; no surplus credits; load 0.00; no other timed job and no held lock; 15 GB of disk
  free.
- **Environment.** The instance has only Python 3.14 on its path. The environment is new, built by
  `env_setup.sh` with the private CPython 3.13.12 that E1 to E4 used (it lives in the copy of 19
  November). The ten library versions are the reference ones.
- **Checks.** The 40 tests passed. The quick run (J1, 60 rows, 3 repeats; not a result) ended with
  exit 0 and no failed cell. During it, CPU 1 lost a median of 5.8% of its time to the host (steal).
  The full run records its own figures.
- **Duration.** A pyfuzzylite inference with sampling takes 3 to 8 ms on the instance. The 28 ms
  measured on the laptop came from its low-priority shared queue. The full run therefore takes about
  one hour, not 3.5 to 4.5, and spends about 24 credits more than the instance earns in that time.
- **The run.** `out/ur5-phase2-20261124-0248` in the new copy, pinned to CPU 1, detached from the
  session. At 02:50 UTC the brute-force and random-vector checks had passed, the quiet check read
  0.003, and J1's outputs had been compared on 300 rows with no failed cell.

**24 November, 03:45 UTC. Phase 2 finished with exit status 0** after 56.5 minutes: 120 repeats (5
joints × 24) of about 26 seconds each, none dropped. Every required check passed and no cell failed an
output check. The results were copied back to `results/ec2-symexit-ur5-20261124-VVRO6pHj/` and their
12 files compared with the SHA-256 computed on the instance; all match. The credit balance went from
864 to 844 at its lowest, with no surplus credit. On the pinned CPU the steal time was 5.1% in the
median repeat and 10.6% at most. The results and the limits of the machine are in `REPORT.md`.

**24 November 2026. Edited for publication.** One person's name was taken out of this file in two
places, where it said who approved the machine and the start of Phase 2. The headers of
`ur5_exit_rates.py` and `test_joint_controller.py` now name the folder they are run from in a
general way. Nothing else changed. The result folders named above were moved to
`results/<machine>/<run>/` without changing any file. After the move, host names, paths and the names
of other programs were replaced in the result files, as the main [`README.md`](../../README.md) describes; no
measurement changed. The SHA-256 of this file before the edit is
`c4e2edc1ba67ebaeaafa4ae63d5d91eb10c259d0734174921ae654b8dd32f656`.
[`scripts-as-run.sha256`](scripts-as-run.sha256) lists the 36 files as they were copied to the
instance for Phase 2, this one included as it stood at the copy.

Names used in this file: tank2 is the tank controller of the note, the governor its left–right EEG
controller, and the Passino and interior layouts are those with and without overlap.
