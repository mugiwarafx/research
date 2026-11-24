# Symmetry early exit for centroid defuzzification

Code, protocols and results behind the note "Symmetry early exit for centroid defuzzification in
Mamdani controllers". A Mamdani fuzzy controller with a centroid defuzzifier can return the
symmetry axis of its output instead of sampling the output, when all fired rules point to output
terms that share that axis. The note states when this is exact and measures what it saves on three
controllers: a tank controller with random inputs, a left–right EEG controller on EEG recordings and a
joint controller on recordings of a robot arm.

Everything in this folder is under the [MIT license](../../LICENSE) of the repository. The recordings
are not included and keep their own licences; [Data](#data) says where to get them.

- **Read the note:** [`paper/NOTE.md`](paper/NOTE.md), or [`paper/NOTE.pdf`](paper/NOTE.pdf) to print.
- **Check its statements yourself:** [`paper/note.ipynb`](paper/note.ipynb), a notebook that runs in
  a few minutes and times nothing.
- **See the full results:** the `REPORT.md` of each experiment, listed below.

## Layout

| Path | What it is |
| --- | --- |
| [`paper/`](paper/) | The note (`NOTE.md`, `NOTE.html`, `NOTE.pdf`), its figures, the scripts that build them (`figures/make_figures.py`, `build_note.py`) and the notebook (`note.ipynb`) |
| [`experiments/reference/`](experiments/reference/) | The original benchmark: the symmetry check, tests in exact arithmetic, and four workloads on 14 example controllers and on the left–right EEG controller |
| [`experiments/follow-ups/`](experiments/follow-ups/) | Four later experiments, E1 to E4: the direct formula, the benchmark repeated on a second machine, two output terms on one axis, and the exit rates on other EEG data |
| [`experiments/ur5/`](experiments/ur5/) | The joint controller on recordings of a UR5 robot arm: exit rates, and timings with and without overlap between output terms |
| [`experiments/checks/`](experiments/checks/) | Two checks without timing: the symmetry axes of the example controllers, and the direct formulas against the engines |
| `experiments/sanitize_results.py`, `experiments/results-as-recorded.sha256` | The script that replaced machine-specific strings in the result files, and the SHA-256 of those files before it ran. See [Edits after the runs](#edits-after-the-runs) |
| [`inputs/replication/`](inputs/replication/) | Sources, licences and checksums of the external data. The recordings themselves are not in the repository |

Every experiment folder has the same shape:

| File or folder | What it holds |
| --- | --- |
| `README.md` | What the experiment is, what each file does, and how to run it |
| `PROTOCOL.md` | The design, written before the experiment ran (`follow-ups` and `ur5`) |
| `REPORT.md` | The results |
| `results/<machine>/<run>/` | The raw files of one run, with its `run.log` and `exit_code`. A run named `-quick` is the smoke run made before a full run; its numbers are not results |
| `scripts-as-run.sha256` | The SHA-256 of the scripts as they ran |

## Machines

Three machines produced the results. Their folders have the same names everywhere.

| Folder name | Machine | Name in the older files |
| --- | --- | --- |
| `laptop-i9-16cpu-32gb` | A laptop: Intel Core i9-9880H at 2.30 GHz, 16 logical CPUs, 32 GB, macOS 26.7. Nothing was pinned and other programs were running | The Mac |
| `ec2-xeon-2cpu-8gb` | An Amazon EC2 t3.large instance: Intel Xeon Platinum 8259CL at 2.50 GHz, 2 logical CPUs that are the two threads of one core, 8 GB, Linux. Timed work was pinned to one CPU | The server |
| `cloud-xeon-2cpu` | A shared cloud virtual machine: Intel Xeon at 2.10 GHz, 2 logical CPUs, Linux; its memory was not recorded. It made only the first run of the original benchmark | The cloud sandbox |

The note and the reports call them the laptop, the EC2 instance and the cloud machine. The result
files give the folder name as the host of each run.

## Names in the older files

The protocols, the logs and the result files were written before the note and keep their own words.

| In the older files | In the note and the reports |
| --- | --- |
| `tank2` | The tank controller |
| The governor, the W3 governor | The left–right EEG controller |
| The certificate, the shared-axis check | The symmetry check |
| Eligible, eligible share, eligibility | An inference that takes the early exit, and the exit rate |
| Subject | Participant |
| The `interior` and `edge` layouts of the left–right EEG controller | Output terms without overlap, which is the layout the note reports, and with overlap and the two outer terms cut by the output range |
| The `passino` and `interior` layouts of the joint controller | Output terms with and without overlap |
| W1 to W4 | The four workloads of the original benchmark, listed in `experiments/reference/README.md` |
| E1 to E4 | The four follow-up experiments |
| The paper, the manuscript | A longer draft that the note replaced. It is not in this repository |
| `HANDOFF.md`, `CLOSING-REVIEW.md` | Working documents of that draft. They are not in this repository |
| `symexit-experiments/`, `server-run/`, `closing/` | `experiments/reference/`, `experiments/follow-ups/`, `experiments/checks/` |
| `REPORT-20261119.md`, `CHANGES.md` | `REPORT.md` and `RUN-NOTES.md` in `experiments/reference/` |
| Result folders with a date, a machine name, `out/` or `mac/` in their name | `results/<machine>/<run>/` in each experiment folder |

## Edits after the runs

- **Scripts and protocols.** Paths, when folders were renamed; comments; and the names of people and
  internal tools. `experiments/reference/RUN-NOTES.md` and the last notes of the two `PROTOCOL.md`
  files record these edits.
- **Result files.** They were moved to `results/<machine>/<run>/`. Then
  [`experiments/sanitize_results.py`](experiments/sanitize_results.py) replaced four kinds of string
  in 83 of the 162 files: the host name of the machine, by the name of its folder; the path of the
  working copy, by `<ROOT>`, and other home directories, by `<HOME>`; the names of the other programs
  that were running, by `process-01`, `process-02` and so on; and the identifier of the laptop's
  battery. No measurement was changed.
  [`experiments/results-as-recorded.sha256`](experiments/results-as-recorded.sha256) has the SHA-256
  of every result file before the replacement.
- **Left out.** The empty marker files of finished steps, the logs that list the other programs of a
  machine, and the checksum list that the EC2 instance made for E2, whose values are in
  `results-as-recorded.sha256`.

## Data

The recordings are not in this repository. Download them and place them as follows.

| Data | Source | Place under |
| --- | --- | --- |
| BCI Competition IV data set 2b, 45 GDF files `B0101T.gdf` to `B0905E.gdf` | [BCI Competition IV](https://www.bbci.de/competition/iv/) | `inputs/bci-competition-iv-2b/dataset/` |
| BCI Competition IV data set 2a, `BCICIV_2a_gdf.zip` and the evaluation labels `true_labels_2a.zip` | [BCI Competition IV](https://www.bbci.de/competition/iv/) and its [labels page](https://www.bbci.de/competition/iv/results/#labels) | `inputs/replication/graz-2a/` |
| PhysioNet EEG Motor Movement/Imagery 1.0.0, participants S001 to S003, runs 04, 08 and 12 | [PhysioNet](https://physionet.org/content/eegmmidb/1.0.0/) | `inputs/replication/physionet-eegmmidb/` |
| NIST, Degradation Measurement of Robot Arm Position Accuracy: the 18 recordings `UR5TestResult_….csv` | [NIST](https://www.nist.gov/el/intelligent-systems-division-73500/degradation-measurement-robot-arm-position-accuracy), [doi:10.18434/M31962](https://doi.org/10.18434/M31962) | `inputs/replication/nist-ur5/` |

`inputs/replication/SHA256SUMS.txt` has the checksums of the 2a and PhysioNet files, and
`inputs/replication/README.md` their licences and the citations their providers ask for.
`inputs/replication/nist-ur5/SHA256SUMS` has the checksums of the robot recordings.

## Running

Python 3.13.12 with the library versions of
[`experiments/reference/requirements-reference.txt`](experiments/reference/requirements-reference.txt).
The `README.md` of each experiment folder gives its commands. For the figures and the HTML of the
note, the commands are at the top of `paper/figures/make_figures.py` and `paper/build_note.py`; for
the notebook, in its first cell, with its environment in
[`paper/requirements-notebook.txt`](paper/requirements-notebook.txt).

Exit rates repeat exactly on any machine with these versions, or within two ticks on EEG data;
absolute times do not.
