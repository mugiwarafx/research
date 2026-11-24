# The original benchmark

The first benchmark of the symmetry early exit: the symmetry check (called the certificate in the
code), tests in exact arithmetic and four workloads, W1 to W4. Everything runs on one CPU core; no
GPU is used anywhere.

[`REPORT.md`](REPORT.md) reports the full run on the laptop, and [`RUN-NOTES.md`](RUN-NOTES.md) says
how that run was set up.

## Files

| File | Purpose |
| --- | --- |
| **The check** | |
| `symexit.py` | The certificate (`shared_axis`), an exact centroid for clipped or scaled trapezoids under max or sum aggregation, sampled baselines. Works with floats or `Fraction` |
| `flcommon.py` | The certificate for FuzzyLite terms and an early-exit subclass of pyfuzzylite's centroid |
| `lean_engine.py` | A lean two-input Mamdani engine in NumPy and the eight designs of the governor (input core share × output layout) |
| **Tests and checks** | |
| `test_symexit.py` | Property-based differential tests in exact rational arithmetic (claims M1, M2, M3, M5 and the on-grid half of M4, listed below) |
| `check_note_cases.py`, `grid_bias.py` | Worked cases in exact arithmetic, and claim M4 (sampled centroid against the axis, on and off the grid) |
| `cbench/bench.c`, `cbench/crosscheck.py` | C microbenchmark (sampled, pre-sampled table, closed-form centroid, the check alone) and its cross-check against Python and rational arithmetic |
| **Workloads** | |
| `corpus_scan.py` | **W1.** Eligible share on the Mamdani example controllers shipped with pyfuzzylite, uniform inputs |
| `fuzzylite_speedup.py`, `skfuzzy_cycle.py` | Effect of the early exit inside pyfuzzylite and inside scikit-fuzzy |
| `w2_closed_loop.py` | **W2.** tank2, tank and shower closing a loop on a small plant, four sensor models; eligibility over time and replay timing |
| `w3_bci.py` | **W3.** BCI Competition IV 2b recordings → causal band-power SVM decoder → the governor; eligibility per subject and design, cross-check against two engines, timing of one control tick |
| `w4_sweep.py` | **W4.** Synthetic sweep of the eligible share to validate the cost model (lean engine and pyfuzzylite) |
| `robodk_probe.py` | Optional: round-trip time of a RoboDK API call (needs RoboDK running). It was not run for this study |
| **Running** | |
| `run_overnight.sh` | Runs every step and writes one results folder |
| `summarize.py` | Builds `SUMMARY.md` with 95% bootstrap intervals from a results folder |
| `requirements.txt`, `requirements-reference.txt` | Lower bounds, and the exact versions of the runs reported here |
| `scripts-as-run.sha256` | The SHA-256 of every script as it ran |

## Results

| Folder | Machine | Run |
| --- | --- | --- |
| `results/cloud-xeon-2cpu/` | The cloud machine | The reference run: the first run, 18 November 2026. The later runs are compared with it |
| `results/laptop-i9-16cpu-32gb/` | The laptop | The full run, 18 to 19 November 2026, reported in `REPORT.md` |
| `results/laptop-i9-16cpu-32gb-repeats/` | The laptop | Three repeats (`run1` to `run3`) of two of its steps, 19 November 2026 |

Each folder has `SUMMARY.md`, `summary.json`, the raw JSON of every step and a record of the machine.
The main [`README.md`](../../README.md) describes the machines.

## Run

```bash
QUICK=1 bash run_overnight.sh     # smoke run, about 10 minutes
bash run_overnight.sh             # full run, 3 to 6 hours on one core
```

The script creates `.venv`, installs `requirements.txt`, runs every step, and writes a new folder
`results-<host>-<date>/` next to the scripts. Set `DATA_DIR` to the folder holding the BCI Competition
IV 2b recordings (`B0101T.gdf` ... `B0905E.gdf`) for the BCI workload; without it that step is skipped.
A finished step is not repeated when the script is restarted with the same `OUT`.

## The five claims

The code and the reports call them M1 to M5. The output range is [L, U], B(y) is the pointwise
maximum of the clipped or scaled output terms of the fired rules, and y* is its centroid.

- **M1. A symmetric output has its centroid on the axis.** If B(c + t) = B(c − t) for every t and B
  has positive area, then y* = c.
- **M2. Inference preserves a shared axis.** Clipping and scaling act on membership values point by
  point, so a term keeps its axis, and any pointwise aggregation of terms that share an axis keeps it
  too.
- **M3. The output range must not cut a certified term.** A term qualifies only if its support lies
  inside [L, U], or [L, U] is centred on its axis. A triangle from 80 to 120 with its peak at 100 has
  centroid 280/3 on [0, 100], not 100.
- **M4. The early exit returns the continuous centroid, which is not always what the engine
  computed.** An engine sums over samples. If the axis falls on a sample or midway between two, that
  sum equals c exactly; otherwise the sampled value was up to 0.35 of a grid step away in our sweep.
- **M5. Near-symmetry gives a bounded error.** For trapezoids under max or sum aggregation, y* lies
  between the smallest and largest support and core midpoints of the active terms.

M1, M2, M3 and M5 each pass 1,500 random cases in exact rational arithmetic (`test_symexit.py`). M4 is
a measurement (`grid_bias.py`).

## Reading the results

Eligibility figures (how often the check passes) depend only on the rule bases, the seeds and the data, so
they should repeat exactly on any machine with the same library versions. Timings depend on the machine and
are only worth quoting from a quiet one; `summarize.py` reports medians with bootstrap intervals over the
repetitions.

### The firing threshold

pyfuzzylite fires a rule only when its activation exceeds `lib.abs_tolerance`, which is 1e-5 as shipped.
The certificate in `flcommon.py` reads the rules the engine fired, so the early exit always returns what
the engine itself would return, but the eligible share then includes a thin band where a neighbouring
rule is active below 1e-5. W1 and W2 therefore report two eligible shares: read from the rules the engine
fired as shipped, and with `--abs-tolerance 0`, which makes the engine fire every rule whose activation is
above zero. The second is the definition used in the note.

The two agree to within 0.2 points everywhere except one case: shower with the ideal sensor reads 19% as
shipped and 0.5% with exact firing, because the loop converges towards zero error without ever reaching
it. W3 and W4 use the exact definition already (`lean_engine.eligible_mask`).

## Known limits

- The plants of W2 are small documented models written for this study, not MATLAB's Simulink plants.
- The decoder of W3 uses band power on C3, Cz and C4 and an RBF support vector machine, arranged to run
  causally, one decision every 0.1 s. For subject 3 it is at chance and its output barely moves, so the
  eligibility of that subject is trivially 100% for every design with a core; read that row as a
  degenerate case.
- The governor designs of W3 were written for this study and fixed before anything was measured.
