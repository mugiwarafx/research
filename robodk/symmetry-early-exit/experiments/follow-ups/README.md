# Follow-up experiments E1 to E4

Four experiments that followed the original benchmark. [PROTOCOL.md](PROTOCOL.md) fixed each design
before it ran, and [REPORT.md](REPORT.md) has the results.

| | Question | Script | Timed |
| --- | --- | --- | --- |
| E1 | How do sampling, the early exit and a direct formula compare when timed together? | `e1_three_variants.py` | Yes |
| E2 | Does the original benchmark reproduce on another machine? | `e2_original_pass.sh` | Yes |
| E3 | Does the check fire with two different output terms on one axis? | `e3_cocentred.py` | One cell |
| E4 | Do the exit rates carry over to other EEG data sets? | `e4_eeg_replication.py` | No |

## Files

| File | Purpose |
| --- | --- |
| `e1_three_variants.py` … `e4_eeg_replication.py` | The four experiments, above |
| `srv_common.py` | Helpers shared by the timed scripts: one lock for all timed work, CPU pinning, a record of the machine and of what else ran, and the bootstrap of every interval |
| `env_setup.sh`, `env.sh` | Build the Python environment inside `ROOT`, and keep every cache inside it |
| `laptop_e3_e4.sh` | The wrapper that ran E4 and E3 on the laptop |
| `scripts-as-run.sha256` | The SHA-256 of the scripts as they ran, with the folder names of that day |

## Results

| Folder | Machine | Runs |
| --- | --- | --- |
| `results/ec2-xeon-2cpu-8gb/` | The EC2 instance | `e1` (19 November 2026, 20:43 to 21:38 UTC), `e2` (19 November 21:39 to 20 November 02:15 UTC), `e3` (20 November, 03:58 to 04:06 UTC), `e4` (20 November, 04:07 to 04:11 UTC), and `env`, the environment |
| `results/laptop-i9-16cpu-32gb/` | The laptop | `e4` (20 November 2026, 00:20 to 00:34 local time, UTC−3), `e3` (00:35 to 00:54), and `env` |

E1, E3 and E4 have a `-quick` folder next to them: the smoke run made before each. `e2/` is a whole results
folder of the original benchmark, with the log of the wrapper (`wrapper.log`). `env/` records the
machine and its library versions.

In the protocol, the logs and the JSON files this folder is `server-run/` and
`experiments/reference/` is `symexit-experiments/`. The main [`README.md`](../../README.md) lists the other
older names.

## Running them

`ROOT` below is the folder that holds `experiments/` in a copy of this repository, on the machine that runs the experiments.

### 1. Copy to the machine

Choose one new directory, with no spaces in its path, as `ROOT`, and keep this layout:

| From this repository | To the machine | Notes |
| --- | --- | --- |
| `experiments/follow-ups/` | `ROOT/experiments/follow-ups/` | The scripts and the protocol; `results/` is not needed |
| `experiments/reference/` | `ROOT/experiments/reference/` | Leave out `.venv/`, `results/` and the caches |
| BCI Competition IV 2b recordings | `ROOT/inputs/bci-competition-iv-2b/dataset/` | The 45 GDF files (E1, E2, E3, E4) |
| BCI Competition IV 2a and PhysioNet files | `ROOT/inputs/replication/graz-2a/` and `ROOT/inputs/replication/physionet-eegmmidb/` | Only for E4 |

The main [`README.md`](../../README.md) says where to download the recordings.

### 2. Build the environment, once

```bash
cd ROOT
bash experiments/follow-ups/env_setup.sh
```

It needs Python 3.13 (`python3.13` on the PATH, or `PYTHON=/path/to/python3.13`, or a `uv` binary on
the PATH, which downloads a private Python into `ROOT/.python`). It needs no root and writes only under
`ROOT`. It ends by listing the ten library versions as `ok` or `DIFFERS`.
E2 also wants `taskset`, `flock` and a C compiler (`cc`); the script says which are missing.

### 3. E1, the direct formula

```bash
cd ROOT && . experiments/follow-ups/env.sh
python experiments/follow-ups/e1_three_variants.py --out out/e1-quick-1 --quick      # 3 to 5 minutes, checks the script
python experiments/follow-ups/e1_three_variants.py --out out/e1-$(date +%Y%m%d-%H%M)  # about 50 minutes, the result
```

- If the quick run stops with a traceback, do not start the full run.
- Start the full run detached (`nohup … > out/e1.nohup 2>&1 &`) and leave the machine alone.
- The folder name must be new each time; the script refuses to overwrite.
- The script waits up to 10 minutes for a quiet machine, then starts anyway and records what it saw.

### 4. E2, the original pass

On a burstable instance, read its CPU credit balance first; below 300 credits, wait.

```bash
cd ROOT
QUICK=1 bash experiments/follow-ups/e2_original_pass.sh                       # about 10 minutes
nohup bash experiments/follow-ups/e2_original_pass.sh > out/e2.nohup 2>&1 &   # 3 to 6 hours
```

An interrupted pass continues with
`RESUME=<folder name under out/> bash experiments/follow-ups/e2_original_pass.sh`.

### 5. E3 and E4

Same pattern: a `--quick` run first, then the full run once, each to a new folder, one at a time.

```bash
cd ROOT && . experiments/follow-ups/env.sh
python experiments/follow-ups/e3_cocentred.py --out out/e3-quick-1 --quick           # a few minutes
python experiments/follow-ups/e3_cocentred.py --out out/e3-$(date +%Y%m%d-%H%M)      # about 30 minutes
python experiments/follow-ups/e4_eeg_replication.py --out out/e4-quick-1 --quick     # a few minutes
python experiments/follow-ups/e4_eeg_replication.py --out out/e4-$(date +%Y%m%d-%H%M) # about 20 minutes
```

- E3 needs only the 2b recordings. Only its last step is timed.
- E4 needs the 2a archives and the PhysioNet files. It unpacks the 2a archives into
  `ROOT/.cache/graz-2a` (about 1 GB). Nothing in it is timed. It stops if its first step, a check
  against `w3_bci.py`, fails.

Every run writes under `ROOT/out/`, each to a new folder.

### Rules on a shared machine

One timed job at a time (the scripts enforce it with `ROOT/timed.lock`). No service is edited or
stopped. Nothing is installed system-wide.
