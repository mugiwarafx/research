# Two checks without timing

| Script | Output | What it checks |
| --- | --- | --- |
| `axes_scan.py` | `axes_scan.txt` | The symmetry axis of every output term in the 14 example controllers of pyfuzzylite. No output variable has two terms on one axis |
| `direct_formulas.py` | `direct_formulas.txt` | The direct formulas of the tank controller and of the left–right EEG controller against the output of the engines, on fixed grids of inputs |

Neither uses random numbers. Use Python 3.13.12 with the library versions of
`experiments/reference/requirements-reference.txt`. From the folder that holds `experiments/`:

```bash
python -B experiments/checks/axes_scan.py > experiments/checks/axes_scan.txt
python -B experiments/checks/direct_formulas.py > experiments/checks/direct_formulas.txt
```
