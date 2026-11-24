# The joint controller on robot recordings

A fuzzy proportional-derivative controller for one joint of a robot arm, fed with recordings of a UR5
arm published by NIST. [PROTOCOL.md](PROTOCOL.md) fixed the design before any recording was read, and
[REPORT.md](REPORT.md) has the results.

| Phase | Question | Script | Timed |
| --- | --- | --- | --- |
| 1 | How often does the early exit apply on the recorded inputs? | `ur5_exit_rates.py` | No |
| 2 | How do sampling, the early exit and a direct formula compare, with and without overlap between output terms? | `ur5_timing.py` | Yes |

## Files

| File | Purpose |
| --- | --- |
| `joint_controller.py` | The eight designs (four core shares, two layouts of the output terms) in the NumPy engine and as pyfuzzylite text, and the direct formulas |
| `test_joint_controller.py` | The tests of the controller, of the reader of the recordings and of the direct formulas |
| `ur5_exit_rates.py` | Phase 1 |
| `ur5_timing.py` | Phase 2 |
| `run_phase2.sh` | Phase 2 on a remote Linux machine: it checks the machine and the copied files, builds the environment, runs the tests and a quick run, and starts one full run |
| `scripts-as-run.sha256` | The SHA-256 of the files as they were copied to the EC2 instance for Phase 2 |

## Results

| Folder | Machine | Run |
| --- | --- | --- |
| `results/laptop-i9-16cpu-32gb/phase1/` | The laptop | Phase 1, 23 November 2026 |
| `results/ec2-xeon-2cpu-8gb/phase2/` | The EC2 instance | Phase 2, 24 November 2026, 02:48 to 03:45 UTC |
| `results/ec2-xeon-2cpu-8gb/phase2-quick/` | The EC2 instance | The smoke run made before it; its numbers are not results |
| `results/ec2-xeon-2cpu-8gb/env/` | The EC2 instance | The environment: machine, library versions and the log of the set-up |

## Run

The recordings go in `inputs/replication/nist-ur5/` (the main [`README.md`](../../README.md) says where to download
them). Use Python 3.13.12 with the library versions of
`experiments/reference/requirements-reference.txt`. From the folder that holds `experiments/`:

```bash
python -m pytest -q experiments/ur5/test_joint_controller.py
python -B experiments/ur5/ur5_exit_rates.py --out NEW_FOLDER      # Phase 1; add --quick for a smoke run
python -B experiments/ur5/ur5_timing.py --out NEW_FOLDER          # Phase 2; add --quick for a smoke run
```

Phase 2 follows the rules for timed runs in `experiments/follow-ups/PROTOCOL.md`: a quiet machine, one
timed job at a time and, on Linux, the run pinned to one CPU.
