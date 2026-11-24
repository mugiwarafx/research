# Notes on the laptop run (18 to 19 November 2026)

The scripts of this folder ran as they were. No design, seed, threshold or sample size was changed
for the run, and no script was edited. This file records how the run was set up, how it ended, and
the criteria for the repeats of two of its steps, which were written before those repeats were read.

**Edits made later, for publication (24 November 2026).** Comments were edited in `w3_bci.py`,
`check_note_cases.py`, `robodk_probe.py` and `run_overnight.sh`. In `run_overnight.sh` one default folder for the
recordings, a path that existed only on the laptop, was taken out of the list the script searches
when `DATA_DIR` is not set. Nothing else that is executed changed.
[`scripts-as-run.sha256`](scripts-as-run.sha256) lists the SHA-256 of every script as it ran.

## Environment choices

| Choice | Reason | Could it alter a result? |
| --- | --- | --- |
| `.venv` created with Homebrew Python 3.13.12 | It is the interpreter `run_overnight.sh` picks by default; the reference run (`results/cloud-xeon-2cpu/`, on a shared cloud machine) used 3.13.18 | No |
| Installed the exact versions of `requirements-reference.txt` instead of letting pip resolve the lower bounds of `requirements.txt` | All ten have wheels for Intel macOS on CPython 3.13, so library versions are not a source of difference from the reference run. `run_overnight.sh` then finds every requirement satisfied and installs nothing | No. It removes a possible difference. To get the "newest versions" behaviour, delete `.venv` and run the script again |
| C step compiled with Apple clang 21.0.0 and the script's own flags | `cbench/bench.c` built unchanged and without warnings | C timings are not comparable with the reference run (gcc 13.3); the cross-check values are |
| Nothing is pinned to a core | There is no `taskset` on macOS; the script notices and carries on | Timings are noisier than a pinned run |

## Smoke test (`QUICK=1`), 18 November 2026, 22:30 to 22:45

Ended with `finished`, exit 0, no `FAILED` line. Its results folder is not in the repository.

- Exact tests: 7 of 7 passed (200 examples each in quick mode).
- `grid_bias.txt` is identical to `results/cloud-xeon-2cpu/grid_bias.txt`.
- C cross-check: 1,200 rows, 0 certificate disagreements, largest difference 5.7e-14.
- W3, subjects 1 and 4: same tick counts and held-out accuracies as the reference run, and the eight
  eligible shares of each subject equal those of the reference run to ten decimals. Confidence quantiles
  differ by at most 2.2e-9. Cross-check: 0 disagreements.
- W1 and W2 use fewer samples in quick mode (200 inputs, 1,500 ticks), so their shares are not
  comparable with the reference run; the full run is.
- The machine was busy (load average 4.4 to 5.8 on 16 logical CPUs), so the smoke timings are not
  quotable. They were about 1.5 times slower than on the cloud machine.

## Full run, started 18 November 2026 at 23:56:46

| Choice | Reason | Could it alter a result? |
| --- | --- | --- |
| `QUICK=0`, `ROBODK=0` | The full run, without the RoboDK probe | No. These are the script's defaults |
| `SKIP_SETUP=1`, with `.venv` active in the launching shell | The environment was already built and checked, so the script's setup block (create `.venv`, upgrade pip, install `requirements.txt`) was skipped | No. `pip_freeze.txt` of the run lists the ten packages of `requirements-reference.txt` at exactly those versions, and `env.json` shows Python 3.13.12 |
| `OUT` set to one folder | Fixed by the launcher, so the folder does not change at midnight | No |

- The run was started detached by a small launcher that set `DATA_DIR` and `OUT` and wrote a load log
  (the load average every minute and the five busiest process names every five minutes). Neither is
  in the repository, because the load log lists the other programs that were running on the machine.
- `env.json` records the CPU: Intel Core i9-9880H at 2.30 GHz.
- The machine was not quiet at the start: load average 4.27 when the run began, and 2.3 to 4.5 during
  the first four minutes.

### How the full run ended

It finished on 19 November at 05:36:52 after 5 h 40 min, with `finished`, no `FAILED` line and no
warning or traceback in any log.

The machine was never idle. The one-minute load average stayed between 1.4 and 5.0 (median 2.2, of
which 1.0 is the run itself). The load log shows background software in most snapshots and, at times,
other work sessions, a browser tab and system indexing. Two steps that time each method in its own
block, instead of alternating them, were visibly disturbed:

- `skfuzzy`: the per-repeat times drift by up to 46% inside a block, and two of the three speed-ups
  (0.87x and 1.21x) fall outside the range the measured shares allow (1.00x to 1.04x).
- `w4_fuzzylite`: the plain blocks at p = 0.2, 0.3 and 0.4 ran 28% to 36% slower than the four
  reference timings of the same run predict, so the measured speed-ups at p = 0.3 and 0.4 are artefacts.

## Repeat of the two disturbed steps, 19 November 2026 (supplementary, nothing replaced)

`skfuzzy` and `w4_fuzzylite` were repeated three times each, with the same commands and
parameters as `run_overnight.sh` (`--inputs 300 --repeats 30`, and `--engine pyfuzzylite --cases 300
--repeats 9`), alternating the two steps. Output goes to `results/laptop-i9-16cpu-32gb-repeats/run1`
to `run3`; the overnight results are untouched.

Criteria written down before the repeats were read, so that "calm" is not decided by the result:

- scikit-fuzzy, per universe size: calm when the largest per-repeat time is at most 1.10 times the
  smallest, in both blocks.
- W4 pyfuzzylite: the four reference timings are calm when the early-exit time on ineligible cases is
  within 3% of the plain time on the same cases; a mixture is calm when its plain time is within 5% of
  the value those reference timings predict.

All three repeats are reported, calm or not.

Outcome (19 November, 05:53 to 06:20, load average 1.5 to 2.9 with a median of 2.2):

- W4 pyfuzzylite: the reference timings are calm in all three repeats (0.2%, 0.2% and 0.6% apart,
  against 7.1% overnight). All 11 mixtures are calm in repeats 1 and 3; four miss the 5% limit by up to
  3 points in repeat 2. The conditional model stays within 9% of the measurement at every p.
- scikit-fuzzy: 8 of the 9 rows miss the 1.10 limit, with values of 1.09 to 1.19 (overnight: up to
  1.46). The limit was too strict: ordinary jitter on this machine is 5% to 8% per repetition. The
  speed-ups of the three repeats agree to within 0.03 (1.00x to 1.02x, 1.02x to 1.04x, 1.09x to 1.10x)
  and respect the ceiling the measured shares allow, which the overnight values did not.

The repeats are therefore consistent but not clean by the stricter test. They are supplementary; the
tables are in `REPORT.md`.

## Observations (nothing changed)

- `run_step` pipes three steps through `tee` without `pipefail` (`note_cases`, `grid_bias`, and the
  last stage of `cbench`). A Python failure there would not be marked `FAILED`. Their logs were read by
  hand after the smoke run and after the full run.
- The default results folder carries the date, so a restart after midnight would begin a new folder
  instead of resuming. The launcher fixed `OUT` for that reason.
