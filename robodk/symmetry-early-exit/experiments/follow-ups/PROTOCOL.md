# Protocol for the server run of the centroid paper

Written on 19 November 2026, before any of these experiments ran on the server.
It covers four separate experiments on an Amazon EC2 instance that was already running.
The original pass (`symexit-experiments/`, results of 18 to 19 November) and the manuscript are the
reference: no file of the package changes, and every new script lives in `server-run/`.

Each experiment has its own script, its own results folder and its own section in the final report.
A section below is frozen once its script has run in full on the server. Any later change goes to the
last section, "Deviations", with the reason and whether it could alter a result.

## The machine and its rules

- **What it is.** An EC2 instance, x86_64, 2 logical CPUs, 7.6 GiB of memory, 16 GB of free disk,
  up for 92 days when read on 19 November. An earlier use of the machine recorded it as a
  `t3.large`; each script records the product name it sees.
- **It is a burstable instance.** The plan of the original pass asked for a compute-optimised instance
  and "never a burstable T instance". This run uses what exists, so three limits apply and are reported:
  - A `t3.large` earns 36 CPU credits per hour and holds at most 864. One CPU at 100% spends 60 per
    hour, so about 24 more than it earns. If the balance runs out, a standard-mode instance is
    throttled to 30% per CPU and an unlimited-mode instance is billed for the surplus.
    `CPUCreditBalance` and the credit mode are read before the long pass (E2). Below 300 credits the pass
    waits. ([AWS, burstable instances](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-credits-baseline-concepts.html))
  - The two logical CPUs are two threads of one core. Pinning to CPU 1 does not isolate the run from
    work on CPU 0.
  - Steal time shows when the host takes the CPU away. Every timed script records it.
- **It is shared** with other services. The run therefore:
  - works only inside one new research directory (`ROOT` below), with its caches inside it;
  - installs nothing system-wide, edits no service and stops none;
  - does not use `robodk_probe.py`, RoboDK or any station (`ROBODK=0`);
  - runs one timed job at a time: every timed script takes the lock `ROOT/timed.lock` and refuses to
    start while another holds it;
  - does not reuse the macOS environment: `env_setup.sh` builds a new one from
    `requirements-reference.txt` (Python 3.13 and the ten library versions of the reference run).
- **Absolute times are indicative** on this machine, as they were on the Mac. Ratios taken inside one
  repeat are the quotable quantity.

## Rules common to the timed experiments

- **Block.** One pass over the fixed inputs with one variant. Wall-clock time (`perf_counter`) divided
  by the number of inferences. CPU time of the process is recorded next to it.
- **Repeat.** All variants of a cell run back to back inside one repeat. Their order changes with the
  repeat: the 24 orders of four variants are each used once in 24 repeats, the 6 orders of three
  variants four times each. The list of orders is shuffled once with seed 20261118 and saved.
- **Statistic.** Ratio of medians over the repeats, with a 95% percentile bootstrap interval that
  resamples whole repeats (10,000 resamples, seed 20261118). This is the method of the package's
  `summarize.py` with more resamples. The distribution of each variant is reported as lowest, lower
  quartile, median, upper quartile and highest.
- **No repeat is dropped.** A block in which the process was off the CPU for more than 2% of the time
  is counted and reported; the main figures keep it.
- **Outputs are compared before timing**, on exactly the inputs that are timed. Required agreement:
  1e-9 of the output range, and the same inputs must give a finite output. A cell that fails is timed
  but left out of every table and listed as failed.
- **The machine is recorded**: CPU model, product name, sibling threads, clock source, library
  versions, the pinned CPU. Before timing, the script waits until the rest of the machine uses less
  than 5% of the CPUs over a 5 s window, for at most 10 minutes, then starts and records what it saw.
  For every repeat it records the busy and steal share of each CPU, the load average, the share of
  the wall time the process was on a CPU, and the other processes that used most CPU time (names only).
- **One thread** for the numeric libraries in the new scripts (`OMP_NUM_THREADS=1` and its siblings).
  E2 runs the package as it is.
- **Quick runs** (`--quick`, `QUICK=1`) check that a script works on the machine. Their numbers are
  not results and go to folders named `quick`.

## E1. Sampled sum, early exit and direct formula

**Question.** For the two headline workloads, how does the early exit compare with a direct formula
that needs only the firing height of each output term, when all three are timed together?

**Script.** `e1_three_variants.py`. Results in `out/e1-<stamp>/` (`e1.json`, `e1_summary.md`).

**Variants.**

| Name | What runs |
| --- | --- |
| `sampled` | The engine as shipped: the output curve is sampled and summed on every inference |
| `exit` | The paper's certificate, then the sampled sum when it fails (`EarlyExitCentroid`, `LeanMamdani.infer(early_exit=True)`) |
| `direct` | A closed form of the engine's own sampled sum, on every inference |
| `direct_cont` | Governor only: the continuous centroid, with weights 2a − a² |

The direct formulas are those checked in `closing/direct_formulas.txt`:

- tank2 (product implication): y = Σ cᵢaᵢ / Σ aᵢ.
- Governor in the NumPy engine (201 nodes): y = Σ cᵢS(aᵢ) / Σ S(aᵢ), with
  S(a) = a(2K + 1) + (m − K)(m − K − 1)/m, K = ⌊m(1 − a)⌋, m = 20.
- Governor in pyfuzzylite (200 midpoints): S(a) = 2aK′ + (m − K′)²/m, K′ = ⌊m(1 − a) + ½⌋.

Before use, the script checks the design-time conditions on the engine it loads: output terms are
triangles, symmetric, of equal width, inside the universe, with supports that do not overlap, and peaks
on grid points; implication and aggregation as expected. With no fired rule the direct defuzzifier
calls the engine's own.

**Workloads and inputs.**

- **tank2 as shipped**, pyfuzzylite 7.1.1: the 1,000 uniform inputs of `fuzzylite_speedup.py` (same
  generator and seed). Three variants.
- **W3 governor, interior layout**, input core shares 0, 0.25, 0.5 and 0.75, in pyfuzzylite and in the
  NumPy engine: the ticks `w3_bci.py` times, for all nine subjects. That is 300 ticks of the first
  evaluation session after the warm-up, with the decoder fitted on the labelled sessions. Four
  variants. A NumPy-engine block passes over the 300 ticks 20 times, because one pass lasts 4 ms.
- **Decode stage**: one block per repeat (300 ticks through `StreamingDecoder` after its warm-up),
  first in even repeats and last in odd ones, to compute shares of the whole tick.

The edge layout is not in E1: its output terms overlap, so the direct formula above does not apply.

**Sizes.** 24 repeats everywhere. About 50 minutes in all.

**Required output checks.** `exit` against `sampled`, and `direct` against `sampled`, in both engines.
In the NumPy engine also `direct_cont` against the exact continuous centroid
(`symexit.centroid_exact`). Reported without a threshold: `direct_cont` against `sampled`, and
`sampled` against the exact continuous centroid, which is the engine's own discretisation error.

**Reported.** Per cell: time per inference of each variant, speed-up over `sampled`, `direct` over
`exit`, share of the tick removed by each variant, exit share, number of active output terms. For the
governor: the median over subjects with the lowest and highest subject, for all nine subjects and
without subject 3, whose decoder output barely moves (as in `REPORT-20261119.md`).

**What it can change.** Decided before the run:

- If the interval of `direct` over `exit` lies above 1 in a cell, the direct formula is the faster
  exact method there, and the paper's speed-up for that cell holds only against a sampled defuzzifier.
- If it lies below 1, the early exit keeps an advantage in that cell even against the direct formula.
- If `direct` fails its output check in a cell, it is not a valid baseline there, and the cell says so.

## E2. The original pass again, on the server

**Question.** Do the deterministic tables reproduce on a third machine, and what do the timings look
like on one pinned CPU of a Linux server?

**Script.** `e2_original_pass.sh` runs `symexit-experiments/run_overnight.sh` unchanged, with
`SKIP_SETUP=1`, `ROBODK=0`, the 45 recordings of data set 2b and the full sizes. The package pins its
timed steps to CPU 1 with `taskset` on Linux. Results in `out/e2-original-<host>-<stamp>/`, with one
line per minute in `load.jsonl`. Expected length: 3 to 6 hours.

**Compared with the Mac run** (`results-laptop-i9-16cpu-32gb-20261118/`), in this order:

- Failures: `run.log`, and by hand the three steps the script does not flag (`note_cases`,
  `grid_bias`, `cbench`).
- Deterministic tables: W1 eligible shares in both firing modes (expected identical to the last
  digit), W2 over 20,000 ticks, W3 eligibility (differences of a tick or two are reported, not tuned),
  0 disagreements in the cross-check.
- Timings: every ratio with its interval next to the Mac's. Two intervals that overlap agree. The two
  block-timed steps (`skfuzzy`, `w4_fuzzylite`) are judged with the calm criteria written in
  `CHANGES.md` on 19 November, unchanged.

The C step needs a compiler. Without one the step fails, the pass goes on, and the report says so.

## E3. Two different active terms with the same centre

**Question.** Does the shared-axis certificate fire with two or more different output terms, beyond
the single-term rule, in a rule base built the hierarchical way under maximum aggregation and the
centroid? How often, and is the exit exact there?

**Published controller: not evaluable, and why.** Cordón, Herrera and Zwir (2002) publish a method.
Their two applications are models of electrical-network data, not controllers. Their rule bases are
learned from data sets that are not in the paper, and no rule base is printed in full. They use the
minimum for implication and "the Center of Gravity weighted by the matching degree" as defuzzifier,
which works rule by rule, so their published systems never form the maximum envelope this paper is
about. No published controller with maximum aggregation, centroid and co-centred terms was found
in a search of the literature.

**Test construction, ours, and labelled as such.** Script `e3_cocentred.py`. It applies the published
layer rule to the W3 governor:

- Coarse layer: the W3 governor. Five input terms per input on [−1, 1], the 5 × 5 table
  k = clamp(i + j − 2), five output triangles at −100, −50, 0, 50, 100 with half-width 50 (the
  paper's edge layout, which is the uniform triangular partition the method prescribes).
- Fine layer, by the method: every modal point is kept and one term is added between neighbours. Nine
  input terms with half the spacing, nine output triangles at multiples of 25 with half-width 25.
  Fine rules follow the same law at double resolution, k′ = clamp(i′ + j′ − 4, 0, 8), so the fine
  rule at (2i, 2j) points to the fine term with the centre of the coarse consequent.
- A hierarchical rule base expands one coarse rule (i, j): that rule is removed and replaced by the
  fine rules at (2i − 1 … 2i + 1) × (2j − 1 … 2j + 1) inside the table. The other 24 coarse rules stay.
  All 25 single-rule expansions are evaluated; none is selected.
- Input core share 0 is the method's own setting (triangles). Core shares 0.25, 0.5 and 0.75 are our
  extension, with the same core share in the fine layer. They are the W3 designs and are reported apart.
- Minimum implication, maximum aggregation, centroid. Outer output terms are cut by the universe and
  are not certified, as in the paper.

**Inputs.** 200,000 uniform inputs on [−1, 1]² (seed 20261118), and every evaluation tick of the nine
subjects of data set 2b (the W3 control signal), pooled, with and without subject 3. Rules fire above
an activation of zero, the paper's definition (`abs_tolerance = 0` in pyfuzzylite).

**Measured, without timing.** For each of the 100 rule bases (25 expansions × 4 core shares) and each
input set: the share of inputs with no exit, with an exit on one output term, and with an exit on two
or more different terms. Reported as median, lowest and highest over the 25 expansions, per core share.

**Exactness.** For up to 200 inputs of each kind per rule base: the axis against the exact continuous
centroid (`symexit.centroid_exact`) and against pyfuzzylite's sampled output for the same rule base
written as FuzzyLite text. Required: 1e-9 of the range.

**Timed, one cell.** The rule base and core share with the largest share of multi-term exits under
uniform inputs (ties: lowest core share, then lowest rule index). pyfuzzylite, `sampled` against
`exit`, on three sets of its uniform inputs, up to 300 each: no exit, exit with one term, exit with two
or more terms. 24 repeats; the order of the sets rotates and the order of the two variants alternates.
This gives the conditional costs of the paper's cost model, from which the script predicts the speed-up
of the shared-axis certificate and of a rule that exits only with one term. If no rule base has a
multi-term exit, nothing is timed and that is the result.

**What it can change.** A positive share with exact exits shows the generalised check has an instance
in a constructed hierarchical controller, and says how much the single-term rule would miss. A zero
share at core share 0 means the published construction does not produce the case for inputs of
positive measure. Neither is evidence about published controllers.

## E4. EEG replication of the W3 eligibility

**Question.** Does the eligible share of the fixed W3 governor designs replicate on decoder output
from recordings that the paper did not use? Only the input distribution changes.

**Script.** `e4_eeg_replication.py`. No timing. Governor designs, certificate and decoder ingredients
are those of `w3_bci.py`, unchanged: C3, Cz and C4, causal Butterworth band-pass of order 4 at 8–13 Hz
and 13–30 Hz, log band power over the last second, one decision every 0.1 s, standard scaling, RBF
support vector machine with sigmoid calibration (five unshuffled folds inside the training data),
confidence from the last 2 s, rate clipped to [−1, 1], eight designs.

**Step 0, pipeline check.** The script's own pipeline is written with the sampling rate as a parameter.
It first runs on data set 2b and must reproduce the eligible shares of `w3_bci.py` for subjects 1 and 4
to 1e-9. If it does not, E4 stops.

**Primary: Graz data set 2a**, nine participants. Chosen as primary before any outcome was computed,
for three reasons: nine participants instead of three, a separate evaluation session recorded on
another day, and the same sampling rate, so every constant of the pipeline stays as it is.

- Training and calibration: session T only, left-hand and right-hand trials that the organisers did
  not reject. Decision times 1.5, 2.0, 2.5, 3.0 and 3.5 s after the cue.
- Test: session E, replayed from 3 s before its first trial to 9 s after its last. It is never used
  for fitting. Its labels (organisers' files) are used only to report accuracy on left and right trials.
- Channels `EEG-C3`, `EEG-Cz`, `EEG-C4` as recorded (monopolar, left mastoid reference). Data set 2b
  is bipolar; no re-referencing is applied, and this difference is part of what the replication tests.
- Session E also contains feet and tongue trials. The primary share counts every tick of the replay,
  as W3 does. Shares during left or right imagery and outside it are reported next to it.
- Samples that are not finite are set to zero before filtering and counted per file. A tick is left
  out when such a sample lies in the 3 s before it.

**Secondary: PhysioNet EEG Motor Movement/Imagery**, participants S001 to S003, runs 4, 8 and 12
(imagined left or right fist). An independent acquisition at 160 Hz; three participants are a
compatibility check, not a population estimate.

- Training and calibration: runs 4 and 8. Test: run 12, replayed whole after the warm-up.
- Channels C3, Cz, C4. All windows keep their length in seconds (tick 16 samples, window 160).
- T1 is the left fist and T2 the right fist. Imagery lasts from the cue for 4.1 s.

**Reported, per data set.** The W3 table: held-out accuracy and eligible share per participant and
design, the median over participants, and the median and range without participants whose confidence
stays within 0.05 between its 5th and 95th percentile (the rule of `summarize.py`). The certificate is
cross-checked against both engines on 400 random ticks per participant and design, with pyfuzzylite
firing above an activation of zero.

**Replication criterion, fixed now.** For the interior layout, the original medians over the eight
varying subjects are 0.1%, 8.7%, 29.8% and 60.5% for core shares 0, 0.25, 0.5 and 0.75, with ranges
0.0–4.1%, 5.6–11.9%, 23.2–38.2% and 54.9–71.6%. A data set replicates a core share when its own median
over varying participants falls inside the original range. The report gives the four verdicts per data
set and layout, and says so plainly when they differ.

**What it can change.** Only the generality of the W3 eligibility figures. It says nothing about
speed-ups.

## Deviations and notes

**19 November, 20:42 UTC. Environment and first runs.** Python 3.13.12 with the ten
reference versions, all `ok`. The machine reports itself as an Amazon EC2 `t3.large` with an Intel Xeon
Platinum 8259CL; its two logical CPUs are siblings of one core. Credit mode unlimited, balance 864.
A quick W1–W4 pass of the package and the E1 quick run both ended with exit 0; in the E1 quick run
tank2 and all 16 governor cells passed their output checks. The full E1 run started at 20:43 UTC with
the files as first delivered. **E1 is frozen from that moment**: `e1_three_variants.py` has not been
edited since.

**Two flaws in what E1 records, found by an independent code review while E1 was running.** Neither
touches a time or an output.

1. The line "Other processes used … s of CPU" and the list of busiest processes are too high. A process
   whose name changed between two snapshots was counted with its whole lifetime, and kernel workers
   change their name all the time. The busy and steal shares per CPU are correct and are what the
   report uses. `srv_common.py` now identifies a process by its start time; E1 ran with the earlier
   version.
2. "Blocks in which the process was off the CPU" cannot show time stolen by the host: on this machine
   stolen time counts as CPU time of the process. The quick run shows 0 such blocks next to a median
   steal of 2.7% on the pinned CPU. The report uses the steal share recorded for every repeat.

**Changes before E2, E3 and E4 ran** (none of them had run):

- `e3_cocentred.py`: the summary reports steal on the pinned CPU and leaves out the timed table when
  the cell fails its output check, as the rules above require.
- `e4_eeg_replication.py`: the certificate cross-check runs pyfuzzylite with the firing threshold at
  zero, the paper's definition, so that a rule firing between 0 and 1e-5 cannot count as a
  disagreement. The 2a archives are unpacked through a temporary file.
- `e2_original_pass.sh`: the lock is taken before the results folder is made, and a resumed pass keeps
  its first machine record. `env.sh` refuses to run outside bash. `env_setup.sh` removes a venv that
  failed half-way.

**A limit of E4 stated before it ran.** The reader may deliver the breaks between the runs of a 2a
recording as finite values. Then no sample is replaced and the breaks pass through the filters, which
is also how `w3_bci.py` treats data set 2b. This is left as it is, so that the pipeline stays the one
of W3. A count of zero replaced samples does not mean the recording has no gaps.

**20 November. E3 and E4 also run on the Mac of the reference run.** Written before either experiment
had run anywhere. The server
runs of E3 and E4 stay queued as planned; the Mac runs are added, they replace nothing.

- **Same scripts.** `e3_cocentred.py`, `e4_eeg_replication.py` and `srv_common.py` are not edited for
  the Mac. The wrapper `mac_e3_e4.sh` runs E4 and then E3, each as a quick run first, in the virtual
  environment of the reference run. Results go to `server-run/results/mac/`.
- **What macOS cannot give.** No pinning, no busy or steal share per CPU, no load average inside the
  scripts, and no wait for a quiet machine: these read Linux files. The scripts still record, for
  every repeat, the share of the wall time the process was on a CPU, and on a Mac that share does show
  preemption. The wrapper logs the load average every 20 s and the five busiest processes every minute.
- **How the two machines are reported**, fixed now:
  - Both runs of each experiment are reported, whatever they show. Neither is chosen over the other.
  - Counts on the uniform inputs of E3 are expected identical to the last digit. Counts on decoder
    output (E3 and E4) may differ by a few ticks, as W3 did between machines; a difference is reported
    in ticks and not tuned.
  - A replication verdict of E4 that differs between the machines is reported as differing.
  - The timed cell of E3 is shown for both machines side by side. Two intervals that overlap agree,
    the criterion of E2.
  - If one machine does not complete an experiment, the report says so and gives the other machine's
    figures under that machine's name.

**20 November, after every experiment had run. New folder layout for the repository.** The folders
were renamed; nothing was run again and no result changed. `symexit-experiments/`
became `experiments/reference/`, `server-run/` (this folder) became `experiments/follow-ups/`, and
`closing/` became `experiments/checks/`; the note went to `paper/`. The sections above, the logs and
the JSON results keep the old names. Only paths were edited in the scripts that had run, so that they
still find the package and the data:

- `e1_three_variants.py`, `e3_cocentred.py`, `e4_eeg_replication.py`: `ROOT` is now two folders above
  the script instead of one, and the default package path is `ROOT/experiments/reference`. Every
  other default (`inputs/…`, `timed.lock`, `.cache/…`) therefore points where it pointed before. One
  line of the E1 docstring names the new package folder.
- `env.sh`: the same change of `ROOT` for bash, and its self-check names the new path.
- `env_setup.sh`, `e2_original_pass.sh`, `mac_e3_e4.sh`: folder names in paths and comments.
- `experiments/checks/axes_scan.py` and `direct_formulas.py`: the package path and the comments.

`srv_common.py` did not change. The SHA-256 of every one of these files as it ran is in
`scripts-as-run.sha256`, with its old path; those of E3, E4 and `srv_common.py` equal the values that
`mac_e3_e4.sh` printed before the laptop run.

**24 November 2026. Edited for publication.** The names of people and of internal tools, the address
of the server and one sentence about how the Mac came to be used were taken out of this file, the host
name of the Mac in one folder name was replaced by `laptop-i9-16cpu-32gb`, and three
references to working documents that are not in the repository were replaced by what those documents
said. Nothing else changed: no design,
seed, threshold, size or criterion. The SHA-256 of the file before this edit is
`5fcae4c73f77a2656da6114df927470e580076e08b76da04f74807587641a86c`.

The same day the comments at the top of the scripts of this folder and of `experiments/checks/` were
shortened. `mac_e3_e4.sh` became `laptop_e3_e4.sh`; it finds its `ROOT` from its own location instead
of a path of the Mac, and writes to the new results folder. Nothing that is executed changed
otherwise. The result folders were moved to `results/<machine>/<run>/` without changing any file;
the main [`README.md`](../../README.md) maps the names used above to the present ones. After the move, host names,
paths and the names of other programs were replaced in the result files, as that `README.md`
describes; no measurement changed.

Names used in this file: the server is the Amazon EC2 instance, the Mac is the laptop, the package is
`experiments/reference/` and its "original pass" the benchmark in it, and the paper or the manuscript
is the draft that the note in `paper/` replaced.
