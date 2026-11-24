# Follow-up experiments E1 to E4: report

One section per experiment of [`PROTOCOL.md`](PROTOCOL.md). The scripts of the original benchmark
(`experiments/reference/`) ran unchanged.

Two machines are involved. The EC2 instance is an Amazon EC2 t3.large (Intel Xeon Platinum 8259CL,
Linux), with the timed work pinned to one virtual CPU. The laptop (Intel Core i9-9880H, macOS) is the
machine of the full run of the original benchmark; E3 and E4 also ran there, with the same scripts
(`PROTOCOL.md`, note of 20 November). The protocol and the result files call them the server and
the Mac.

"The paper" below is the draft this work started from. The note in `paper/` replaced it, and its
figures are those of the original benchmark (`experiments/reference/REPORT.md`).

| Experiment | EC2 instance | Laptop |
| --- | --- | --- |
| E1. Sampled sum, early exit and direct formula | Done on 19 November. Section below | Not planned |
| E2. The original W1–W4 pass | Done on 20 November, 02:15 UTC. Section below | Is the full run of the original benchmark itself |
| E3. Two different active terms with the same centre | Done on 20 November, 04:06 UTC. Section below | Done on 20 November. Section below |
| E4. EEG replication of the W3 eligibility | Done on 20 November, 04:11 UTC. Section below | Done on 20 November. Section below |

All four experiments are complete, on 20 November at 04:11 UTC. Every full run ended with exit
status 0 and passed its required checks.

What changed, in one line each:

- **E1**: where a direct formula applies it beats the early exit by a wide margin, so the paper's
  speed-ups for tank2 and the interior governor hold only against a sampled defuzzifier.
- **E2**: nothing changes; tables and speed-ups reproduce on a third machine.
- **E3**: the generalised check has a constructed instance and is exact there, but two-term exits are
  rare and need flat input cores; they do not matter for speed.
- **E4**: the W3 eligible shares do not carry over to Graz 2a; they depend on how far the decoder's
  confidence moves.

## E1. Sampled sum, early exit and direct formula

**Result.** Where a direct formula applies, it is the faster exact method, by a wide margin. It
reproduced the engine's sampled output to rounding error in every cell. For tank2 it ran 172 times
faster than the sampled defuzzifier and 80 times faster than the early exit. For the interior governor
it removed 63 to 78% of the whole control tick in pyfuzzylite, against 0.2 to 28.5% for the early
exit. The early exit drew level with it only for the one subject whose every tick exits.

The early-exit figures of the paper themselves reproduce on this third machine.

### What ran

`e1_three_variants.py`, full sizes, on one pinned CPU of the EC2 instance, 19 November, 20:43 to 21:38 UTC,
exit status 0. Files: [`e1_summary.md`](results/ec2-xeon-2cpu-8gb/e1/e1_summary.md),
[`e1.json`](results/ec2-xeon-2cpu-8gb/e1/e1.json),
[log](results/ec2-xeon-2cpu-8gb/e1/run.log). The script is the one frozen in the protocol: its SHA-256
is that of the file launched (`scripts-as-run.sha256`).

Three variants were timed back to back inside each of 24 repeats, in an order that changes with the
repeat:

- **sampled**: the engine as shipped, which samples the output curve and sums it on every inference.
- **exit**: the paper's check, then the sampled sum when the check fails.
- **direct**: a closed form of the engine's own sampled sum, computed from the firing height of each
  output term on every inference. The formulas are in `PROTOCOL.md`, section E1.

A time covers the whole inference: inputs, rules and defuzzification. Speed-ups are ratios of medians
with 95% bootstrap intervals over the repeats.

### tank2 as shipped, pyfuzzylite, 1,000 uniform inputs

| Variant | Time per inference (µs), median | Speed-up over sampled [95% interval] | Largest gap to sampled (share of the output range) |
| --- | --- | --- | --- |
| sampled | 2,666 | 1 | |
| exit | 1,245 | 2.14× [2.06, 2.19] | 3.3 × 10⁻¹⁶ |
| direct | 15.5 | 172× [168, 176] | 3.9 × 10⁻¹⁶ |

Direct formula over the early exit: **80× [78, 84]**.

The check passes on 65.0% of the inferences, those with one active output term (650 of 1,000). The
other 350 have two or three active terms and still pay the full sampled sum. The direct formula covers
all 1,000. It also equals the exact continuous centroid to 2.2 × 10⁻¹⁶ of the range.

### W3 governor, interior layout, decoder output of data set 2b

Nine subjects, 300 ticks each. The tables give the median over the eight subjects whose decoder output
varies, with the lowest and highest subject in brackets. Subject 3 is treated separately below.
Tick saving is the share of the whole tick (decoding plus fuzzy stage) that a variant removes. The
decode stage takes 1,636 µs (median over subjects).

**pyfuzzylite (midpoint rule, 200 intervals)**

| Input core share | Eligible ticks | Sampled (µs) | Early exit (µs) | Direct (µs) | Direct over exit | Exit tick saving | Direct tick saving |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0.0% [0.0, 6.3] | 6,240 | 6,205 | 82 | 75× [68, 76] | 0.2% [−1.7, 4.7] | 78.4% [77.4, 78.8] |
| 0.25 | 7.8% [4.3, 11.7] | 4,883 | 4,715 | 80 | 58× [53, 61] | 2.8% [1.6, 7.0] | 74.1% [72.0, 74.5] |
| 0.5 | 26.2% [20.7, 37.3] | 3,867 | 3,236 | 78 | 41× [37, 45] | 11.6% [7.5, 17.7] | 68.8% [67.3, 69.4] |
| 0.75 | 59.3% [52.7, 69.3] | 3,019 | 1,660 | 75 | 22× [17, 25] | 28.5% [25.3, 37.5] | 63.0% [61.5, 64.3] |

**NumPy engine (201 nodes)**

| Input core share | Sampled (µs) | Early exit (µs) | Direct (µs) | Direct over exit | Exit tick saving | Direct tick saving |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 18.4 | 18.7 | 5.7 | 3.2× [2.9, 3.3] | −0.0% [−0.0, 0.0] | 0.7% [0.6, 0.8] |
| 0.25 | 16.8 | 16.7 | 5.4 | 3.1× [2.8, 3.2] | 0.0% [−0.0, 0.0] | 0.7% [0.6, 0.7] |
| 0.5 | 15.1 | 13.7 | 5.1 | 2.7× [2.5, 2.9] | 0.1% [0.1, 0.1] | 0.6% [0.5, 0.6] |
| 0.75 | 13.3 | 9.4 | 4.7 | 2.0× [1.8, 2.3] | 0.2% [0.2, 0.3] | 0.5% [0.5, 0.6] |

In the NumPy engine the fuzzy stage is about 1% of the tick, so neither variant matters for the tick:
every saving is below 1%.

**The rule fixed before the run**, applied to each of the 73 timed cells (tank2, and nine subjects by
four core shares by two engines):

- In 67 cells the 95% interval of direct over exit lies above 1. These are tank2, all 64 cells of the
  eight varying subjects, and subject 3 at core share 0. The lowest interval bound among them is 1.72
  (subject 4, NumPy engine, core share 0.75). In these cells the paper's speed-up holds only against a
  sampled defuzzifier.
- In 4 cells the interval contains 1: subject 3 in pyfuzzylite at core shares 0.25, 0.5 and 0.75, and
  in the NumPy engine at 0.25. The two methods tie.
- In 2 cells the interval lies below 1: subject 3 in the NumPy engine at core share 0.5
  (0.89 [0.86, 0.96]) and 0.75 (0.92 [0.87, 0.96]). The early exit is 8 to 12% faster there.

**Subject 3.** The decoder output of this subject barely moves, and with a core share of 0.25 or more
all 300 ticks pass the check. The early exit then never samples, and it costs the same as the direct
formula in pyfuzzylite (73 to 78 µs each). In the NumPy engine it is ahead by about 0.4 µs per call,
in a tick of 1,700 µs. This is the best case for the early exit: level in one engine, and ahead by a
margin that no tick would notice in the other.

### Output checks

Every required check passed in every cell; no cell was left out.

- Early exit against sampled: at most 3.6 × 10⁻¹⁶ of the output range.
- Direct formula against sampled: at most 1.4 × 10⁻¹⁵ of the range, in both engines.
- The continuous form of the governor formula (weights 2a − a²) equals the exact continuous centroid
  to 2.1 × 10⁻¹⁶ of the range. It differs from the sampled engines by up to 2.9 × 10⁻⁴ of the range
  (0.06 output units). That difference is the discretisation error of the sampled engines. It runs at
  the speed of the grid-exact form (tick savings within 0.1 point).

### Agreement with the laptop run

The quantities the paper reports, early exit against sampled, agree between the two machines.

| Quantity | Laptop run (`experiments/reference/REPORT.md`) | EC2 instance, E1 |
| --- | --- | --- |
| tank2 speed-up | 2.15× [2.13, 2.18] | 2.14× [2.06, 2.19] |
| tank2 share of exits | 65.0% | 65.0% |
| W3 eligible timed ticks, nine subjects, core share 0 / 0.25 / 0.5 / 0.75 | 0.0 / 8.3 / 27.7 / 61.0% | 0.0 / 8.3 / 27.7 / 61.0% |
| W3 pyfuzzylite tick saving, nine subjects | 0.1 / 2.9 / 11.6 / 32.5% | 0.3 / 2.8 / 12.2 / 29.5% |
| Same, eight varying subjects | 0.1 / 2.7 / 11.2 / 31.3% | 0.2 / 2.8 / 11.6 / 28.5% |
| W3 pyfuzzylite speed-up of the fuzzy stage, nine subjects | 1.00 / 1.04 / 1.18 / 1.88× | 1.00 / 1.04 / 1.22 / 1.88× |
| W3 NumPy speed-up of the fuzzy stage, nine subjects | 0.96 / 0.99 / 1.11 / 1.42× | 0.99 / 1.00 / 1.11 / 1.36× |
| W3 NumPy tick saving, nine subjects | −0.0 / −0.0 / 0.1 / 0.2% | −0.0 / 0.0 / 0.1 / 0.2% |

The tick saving at core share 0.75 is three points lower on the EC2 instance. pyfuzzylite is a smaller part
of the tick there (64% against 71% on the laptop), so the same speed-up of the fuzzy stage removes less
of the tick. The EC2 instance medians lie inside the laptop's range over subjects (27.0 to 40.6%).

### The machine during the run

- Amazon EC2 `t3.large`, Intel Xeon Platinum 8259CL, two logical CPUs that are threads of one core,
  process pinned to CPU 1. Python 3.13.12, pyfuzzylite 7.1.1, NumPy 2.3.5.
- Before timing, the rest of the machine used 0.2% of the CPUs over 5 s (limit 5%).
- Over the 240 recorded repeats the process was on a CPU for 100.0% of the wall time (median; lowest
  99.7%). The other CPU was busy 0.4% of the time (median; highest 9.7%). Load average 1.00 (highest
  1.08).
- **Steal on the pinned CPU: median 2.5% per repeat, highest 12.3%.** The host took the CPU away for
  that share of the time. Variants alternate inside each repeat, so a ratio of medians over 24 repeats
  moves by a few percent at most. That does not touch factors of 2 to 170. It could matter only for
  the six cells of subject 3 that are close to 1. The two cells below 1 differ by 8 to 12%, more than
  the median steal, and the direction has a plain reason: the exit returns a stored value, while the
  formula still computes a weight.
- Absolute times are indicative, as on the laptop.
- CPU credits: 864 at the last reading before the run, and 844.7 when the balance was read
  again before E2. The instance is in unlimited mode.

Two limits of what E1 records, both already in the protocol's deviations:

1. The line "Other processes used 94.3 s of CPU" in `e1_summary.md` is an overcount. Kernel workers
   that changed their name were counted with their whole lifetime. The per-CPU busy figures above are
   correct and say the opposite: the other CPU was nearly idle.
2. "Blocks off the CPU for more than 2%" (0 of 72 for tank2, 1 of 6,912 for the governor) cannot show
   stolen time. Use the steal figure above.

### Which conclusions change

**Unchanged.** The early-exit measurements of the paper. Shares of exits, the tank2 speed-up and the
W3 tick savings reproduce on a different machine, operating system and CPU.

**Changed.** A review of the draft had left one question open: whether the early exit is a speed-up over an
appropriate analytic baseline. For the two headline workloads the answer is no.

1. **tank2 (2.1×) and the interior governor (up to 32.5% of the tick) are speed-ups over a sampled
   defuzzifier only.** For these two controllers a textbook formula gives the same output on every
   inference, eligible or not, and is 17 to 80 times faster than the early exit in pyfuzzylite and
   1.8 to 3.3 times faster in the NumPy engine, wherever the decoder output varies.
2. **The early exit wins nowhere by a margin that matters.** In its best case, every tick eligible,
   it is level with the direct formula in pyfuzzylite and 8 to 12% ahead in the NumPy engine, which is
   0.4 µs in a tick of 1,700 µs.
3. **The engine dependence of the paper gets a simpler reading.** pyfuzzylite spends at least 97% of
   a governor inference in its sampled defuzzifier (82 µs remain of 6,240 µs at core share 0, and
   75 of 3,019 µs at 0.75). Any method that avoids the sampling removes almost all of it. The early
   exit avoids it only on the eligible ticks.
4. **What can be published is a short implementation and reproducibility note**, not a paper that
   claims a speed-up. The baseline that such a paper needed is now measured, and
   it wins.

**Not covered by E1.** The direct formulas need output terms that are congruent symmetric triangles
with supports that do not overlap, and peaks on grid points. E1 says nothing about controllers
whose output terms overlap, such as the edge layout of the governor. The other controllers of the W1
corpus were not checked against these conditions. For overlapping terms the analytic alternative is
the method of Van Broekhoven & De Baets (2006), which this run did not implement. That is the ground
on which the early exit could still be the cheaper exact option, and no experiment here tests it.

Added on 24 November 2026: the experiment with the joint controller tested that case
([`experiments/ur5/REPORT.md`](../ur5/REPORT.md)). With output terms that overlap, a closed form after
Van Broekhoven & De Baets was again faster than the early exit, in every cell.

## E2. The original pass again, on the EC2 instance

**Result.** The original W1–W4 pass ran on the EC2 instance from start to end with no failed step. Its
deterministic tables are those of the laptop run: W1 and W2 identical to the last digit, W3 identical
except for one and two ticks of subject 2. Every speed-up measured by alternating the two variants
agrees with the laptop's. No measurement of the paper changes.

### What ran

`e2_original_pass.sh`, which runs `run_overnight.sh` of the original benchmark unchanged with full sizes and
`ROBODK=0`, on the EC2 instance, 19 November 21:39 to 20 November 02:15 UTC (4 h 36 min), exit status 0.
Files: [`SUMMARY.md`](results/ec2-xeon-2cpu-8gb/e2/SUMMARY.md) and the JSON
files next to it, [`run.log`](results/ec2-xeon-2cpu-8gb/e2/run.log),
`load.jsonl` (not in the repository),
[log of the wrapper](results/ec2-xeon-2cpu-8gb/e2/wrapper.log). The SHA-256 of the returned files was verified
against the list made on the instance; [`results-as-recorded.sha256`](../results-as-recorded.sha256)
has those values.

It is compared with the laptop run of 18 to 19 November
(`experiments/reference/results/laptop-i9-16cpu-32gb/`, written up in
`experiments/reference/REPORT.md`).

### Failures

None. `run.log` marks all thirteen steps done. The three steps the script does not flag were checked
by hand: `note_cases.txt` and `grid_bias.txt` are byte-identical to the laptop's, and the C benchmark
compiled and ran. The seven tests of the original benchmark pass.

### Deterministic tables

| Table | Compared | Result |
| --- | --- | --- |
| W1, firing as shipped | 19 rows, every deterministic field | Identical to the last digit |
| W1, exact firing | 19 rows | Identical to the last digit |
| W2, 20,000 ticks, as shipped | 16 rows: shares, shares by interval, tracking error | Identical to the last digit |
| W2, exact firing | 16 rows | Identical to the last digit |
| W3 eligibility | 216 shares (9 subjects, 8 designs, 3 kinds of tick) | 208 identical; 8 differ, all subject 2 |
| W3 cross-check | 28,800 tick-design checks | 0 disagreements |

The eight differing shares are those of subject 2 at core shares 0.5 and 0.75: one tick and two ticks
of 29,011. On these the EC2 instance is bit-identical to the first run of the original benchmark, on a cloud machine
(`experiments/reference/results/cloud-xeon-2cpu/`), for all nine subjects. The laptop is the machine that differs,
as `experiments/reference/REPORT.md` found. No rounded
cell and no quoted median changes.

### Timings measured by alternating the two variants

Two intervals that overlap agree, as the protocol says.

| Step | Pairs of intervals | Overlap | Meet only at a rounded end |
| --- | --- | --- | --- |
| pyfuzzylite, uniform inputs | 5 | 4 | tip calculator: 1.11× [1.10, 1.14] on the laptop, 1.09× [1.08, 1.10] here |
| W2 replays | 12 | 11 | tank, noisy sensor: 1.00× [1.00, 1.01] and 0.99× [0.99, 1.00] |

The two pairs that only meet are 0.02 and 0.01 apart, and the printed intervals have two decimals, so
it cannot be said whether they overlap. The headline figures:

| Controller | Laptop | EC2 instance |
| --- | --- | --- |
| tank2, uniform inputs | 2.15× [2.13, 2.18] | 2.14× [2.10, 2.16] |
| SimpleDimmer | 1.58× [1.57, 1.64] | 1.57× [1.54, 1.59] |
| shower | 1.29× [1.27, 1.31] | 1.30× [1.29, 1.31] |
| shower in closed loop, 10-bit sensor | 1.58× [1.57, 1.58] | 1.58× [1.56, 1.60] |
| tank2 in closed loop, ideal sensor | 1.23× [1.21, 1.24] | 1.23× [1.22, 1.23] |

E1 timed tank2 on the same EC2 instance in its own run and read 2.14× [2.06, 2.19].

W3, share of the whole control tick removed by the early exit with pyfuzzylite, median over the nine
subjects (the original benchmark prints no interval for it):

| Design | Laptop | EC2 instance (E2) | EC2 instance (E1, its own run) |
| --- | --- | --- | --- |
| 0.00 interior | 0.1% | −0.2% | 0.3% |
| 0.25 interior | 2.9% | 3.2% | 2.8% |
| 0.50 interior | 11.6% | 11.0% | 12.2% |
| 0.75 interior | 32.5% | 29.8% | 29.5% |
| 0.25 edge | 2.4% | 2.0% | not in E1 |
| 0.50 edge | 10.4% | 10.0% | not in E1 |
| 0.75 edge | 28.5% | 26.2% | not in E1 |

With the NumPy engine the saving is 0.2% or less of the tick on both machines. At core share 0.75 the
EC2 instance reads about 3 points lower than the laptop in both of its runs: the fuzzy stage is a smaller part
of the tick there (64% against 71%).

### The two block-timed steps, by the criteria of `experiments/reference/RUN-NOTES.md`

These steps time each variant in its own block, so a slow phase of the machine does not cancel. The
criteria were written on 19 November and are applied unchanged.

- **scikit-fuzzy: one of three universe sizes is calm.** The largest per-repeat time is 1.09 times
  the smallest in both blocks at 101 points (limit 1.10), 1.10 and 1.12 at 201 points, and 1.19 and
  1.09 at 1,001 points. The speed-ups read 1.05× [1.04, 1.06], 1.03× [1.02, 1.05] and
  1.16× [1.14, 1.18]. The largest speed-ups the EC2 instance's own shares allow are 1.05×, 1.07× and 1.14×,
  so the last row is 0.02 too high; it is the row whose block was least calm. The defuzzification
  shares are higher here (17%, 21% and 42%) than on the laptop (11%, 14% and 33%), so the two machines
  are not expected to give the same speed-up.
- **W4 with pyfuzzylite: ten of eleven mixtures are calm.** The early-exit time on ineligible cases
  is 0.7% from the plain time (limit 3%). The plain time of a mixture is within 2.7% of the predicted
  value up to p = 0.9 and 5.2% away at p = 1.0 (limit 5%). The conditional model stays within 6% of
  the measurement up to p = 0.9. At p = 1.0 the measurement is 11% above the model (41.3× against
  37.4×).

One more step is block-timed and has no written criterion: **W4 with the NumPy engine**, 40 s in all.
On the EC2 instance it is noisy. Its plain times drift up to 17% from the predicted values, and the measured
speed-up is up to 11% below the conditional model (1.03× against 1.16× at p = 0.3). At p = 1 both
machines read 2.48×; at p = 0 the EC2 instance reads 0.94× and the laptop 0.97×. On the laptop this step stayed
within 1.1% of the model, so the laptop figures remain the ones to quote.

### The machine during the run

- **Steal on the pinned CPU**, per minute: median 1.0%, 2.8% or less in 95% of the minutes, highest
  8.6% (one minute, during the W2 replays).
- **The other CPU** was more than 20% busy in 27 of the 277 minutes. All of them fall inside steps
  that the original benchmark does not pin (the tests and the two exact-firing scans), when the run itself moved
  to that CPU; the load average stayed at 1.0. In the other minutes its median was 0.8%.
- **Absolute times**: Python workloads run about 20% faster here than on the laptop (tank2 2.55 ms
  against 3.17 ms). The C benchmark runs slower (309 ns against 207 ns for a full inference).
- **CPU credits** were not read after the run.

### Which conclusions change

None. The eligible shares, the exactness checks and the speed-ups of the paper reproduce on a third
machine, with another operating system and CPU. Two things are confirmed about the weak points
already reported:

1. The two block-timed steps are not robust on either machine. The EC2 instance gives a calmer W4 with
   pyfuzzylite than the laptop did overnight, and it has its own noise in scikit-fuzzy and in W4 with
   the NumPy engine. Alternating the two variants in `skfuzzy_cycle.py` and `w4_sweep.py` is still the
   fix, and it still changes those scripts.
2. The one or two ticks of subject 2 are a property of the laptop's floating point, not of the data.

E2 measures the early exit against a sampled defuzzifier only. What E1 found about the direct
formula stands.

## E3. Two different active terms with the same centre

**Result, the same on both machines.** The check does fire with two different output terms in a rule
base built the hierarchical way, and the exit is exact there. It is rare, and it needs input terms
with flat cores:

- With triangular inputs, which is the published method's own setting, there is no exit at all, with
  one term or with two, in any of the 25 rule bases.
- With flat cores, which is our extension, 13 to 19 of the 25 rule bases have exits with two terms.
  They cover at most 1.1% of uniform inputs and 2.6% of decoder ticks.
- In the rule base where they are most frequent, counting them moves the predicted speed-up over the
  sampled engine from 1.23× to 1.25× on the EC2 instance (1.26× to 1.28× on the laptop).

This is a test construction of ours, not a published controller. It says nothing about published
controllers.

### What ran

`e3_cocentred.py`, unchanged, on both machines, each after a quick run that ended with 0.

| Machine | When | Exit status | Files |
| --- | --- | --- | --- |
| Laptop | 20 November, 00:35 to 00:54 local time (UTC−3) | 0 | [`e3_summary.md`](results/laptop-i9-16cpu-32gb/e3/e3_summary.md), [`e3.json`](results/laptop-i9-16cpu-32gb/e3/e3.json), [log](results/laptop-i9-16cpu-32gb/e3/run.log), load log (not in the repository) |
| EC2 instance, pinned to CPU 1 | 20 November, 03:58 to 04:06 UTC | 0 | [`e3_summary.md`](results/ec2-xeon-2cpu-8gb/e3/e3_summary.md), [`e3.json`](results/ec2-xeon-2cpu-8gb/e3/e3.json), [log](results/ec2-xeon-2cpu-8gb/e3/run.log) |

**The counts agree between the machines.**

- Uniform inputs: all 100 rule bases are identical to the last digit, including the exactness checks.
- Decoder ticks: the two-term exits are identical in all 100 rule bases. The one-term exits differ by
  one tick (core share 0.5) or two ticks (0.75) of 292,292 in 47 rule bases. These are the ticks of
  subject 2 that also differ in W3. No cell of the tables below changes.

The construction is in `PROTOCOL.md`, section E3. In short: the W3 governor with the edge layout is
the coarse layer. One of its 25 rules is replaced by the fine rules of its region, which use nine
output triangles of half the width. A coarse output term and the fine term with the same centre are
then two different sets on one axis. All 25 single-rule replacements are evaluated at four input core
shares, on 200,000 uniform inputs each and on the 292,292 evaluation ticks of data set 2b.

### How often

Share of inputs: median over the 25 rule bases, with the lowest and highest rule base in brackets.
"Before" is the W3 governor with no rule replaced.

Uniform inputs:

| Input core share | Exits before | Exit with one output term | Exit with two different terms | Rule bases with a two-term exit |
| --- | --- | --- | --- | --- |
| 0 | 0.000% | 0.000% | 0.000% | 0 of 25 |
| 0.25 | 3.712% | 3.492% [2.952, 3.712] | 0.022% [0.000, 0.056] | 13 of 25 |
| 0.5 | 14.829% | 13.958% [11.841, 14.829] | 0.088% [0.000, 0.209] | 13 of 25 |
| 0.75 | 33.417% | 31.809% [27.416, 33.417] | 0.349% [0.000, 1.114] | 19 of 25 |

Decoder output of data set 2b, the eight varying subjects (259,581 ticks):

| Input core share | Exits before | Exit with one output term | Exit with two different terms | Rule bases with a two-term exit |
| --- | --- | --- | --- | --- |
| 0 | 0.000% | 0.000% | 0.000% | 0 of 25 |
| 0.25 | 7.202% | 7.108% [3.782, 7.202] | 0.003% [0.000, 0.184] | 13 of 25 |
| 0.5 | 26.750% | 26.450% [13.135, 26.750] | 0.011% [0.000, 0.674] | 13 of 25 |
| 0.75 | 55.090% | 54.606% [30.554, 55.090] | 0.112% [0.000, 2.642] | 19 of 25 |

- **Replacing a rule never raises the total of exits, and usually lowers it.** The fine rules
  activate more output terms in their region, so some inputs that exited before no longer do. The
  two-term exits give back a small part. At core share 0.75 the total goes from 33.4% to between
  28.5% and 33.4% of uniform inputs.
- **The pairs are the expected ones**: a coarse term and the fine term on the same centre. At core
  share 0.75 the most frequent are the two terms centred on 0 (9,006 inputs over the 25 rule bases),
  on 50 (6,809) and on −50 (6,461).
- **The outer terms cannot take part**: they are cut by the universe and are not certified.
- With subject 3 included the picture is the same; the highest two-term share is 2.3%.

### Exactness

42,345 inputs were checked one by one in the 100 rule bases, up to 200 of each kind per rule base. All
100 rule bases pass every required check.

- The vectorised check agrees with `symexit.shared_axis` and with the early exit inside pyfuzzylite
  on every input: 0 disagreements.
- The axis is within 1.4 × 10⁻¹⁶ of the output range of the exact continuous centroid, and within
  8.2 × 10⁻¹⁶ of pyfuzzylite's sampled output.
- On the governor with no rule replaced the check agrees with `lean_engine.eligible_mask` on every
  input, and it finds no two-term exit, as expected.

### The timed cell

The protocol times the rule base with the largest two-term share under uniform inputs: rule (2, 2)
replaced, core share 0.75. pyfuzzylite, 300 inputs of each kind, 24 repeats, sampled against early
exit. Output check on the timed inputs: largest gap 5.0 × 10⁻¹⁶ of the range, passed.

Both machines select the same cell. The EC2 instance figures are the ones to quote: its run was clean.

| Inputs | EC2 instance: sampled, µs | EC2 instance: early exit, µs | EC2 instance: speed-up [95% interval] | Laptop: speed-up [95% interval] | Intervals overlap |
| --- | --- | --- | --- | --- | --- |
| No exit | 3,402 | 3,407 | 1.00× [0.99, 1.01] | 1.02× [0.99, 1.06] | yes |
| Exit with one term | 2,200 | 93.0 | 23.7× [23.5, 23.8] | 24.5× [24.0, 29.2] | no |
| Exit with two terms | 3,454 | 95.8 | 36.1× [35.8, 36.3] | 37.9× [35.8, 46.3] | yes |

- **Two of the three speed-ups agree by the overlap criterion; the one-term speed-up does not.** The
  laptop reads 4% higher, and its interval is wide and one-sided. The laptop figure comes from a run in
  which the process was off the CPU a third of the time (below).
- **A two-term exit saves more than a one-term exit** because the sampled inference it avoids is
  dearer (two terms to sample), while the exit costs the same.
- **A failed check has no measurable cost here**: the interval for inputs without exit contains 1 on
  both machines.
- **Cost model for this rule base on uniform inputs** (71.4% no exit, 27.5% one term, 1.1% two
  terms). EC2 instance: 1.25× over the sampled engine with the shared-axis check, and 1.23× with a rule
  that exits only with one term. Laptop: 1.28× and 1.26×, which become 1.25× and 1.23× if its measured
  cost of a failed check (−2%, noise) is set to zero. On both machines the two-term exits add 0.02.

**The run on the EC2 instance was quiet.** The process had a CPU for 100.0% of the wall time in every repeat. Steal
on the pinned CPU had a median of 0.36% and a maximum of 0.96%. The quiet check before timing read
0.2% busy.

**The run on the laptop was not.** The process got a CPU for only 65 to 67% of the wall time in every one of the
24 repeats, and one inference took three times as long as on the EC2 instance (10.7 ms against 3.4 ms; in
its run of 18 November the laptop was 1.2 times slower). The cause was not identified. The
load average was 4.5 to 8.8 on 16 logical CPUs during the cell, which is not a shortage of CPUs, and
the same proportion in every block points to something systematic. The laptop's median times were
6,949 µs and 283 µs for a one-term exit, 10,853 µs and 287 µs for a two-term exit. Speed-ups computed
from the CPU time of the process, which leaves out the time off the CPU, read 1.01×, 26.1× and 38.3×.

### Which conclusions change

**Settled.** A search of the literature had found no published controller in which two different
active terms share a centre, and it was open whether the generalised check has any instance. It has one, in a
construction made for the purpose, and it is exact there.

**Changed, as a limit on the claim.** The generalisation beyond the single-term rule buys very
little even where the rule base is built to produce it: at most 1.1% of uniform inputs, 2.6% of
decoder ticks, and 0.02 on a predicted speed-up of 1.23×. With the published method's own triangular
inputs it buys nothing, because nothing exits. The paper should present the shared-axis check as a
correct generalisation with a constructed example, and should not suggest that two-term exits matter
for speed.

**Unchanged.** Exactness of the exit, and everything about published controllers.

### Limits

- The fine layer, its rules and the cores of its input terms are our choices within the published
  layer rule. Another refinement could give other shares.
- Only single-rule replacements were evaluated, as the protocol fixed. Replacing several rules at
  once was not tried.
- One cell was timed, in one engine (pyfuzzylite), against the sampled defuzzifier only. E1's point
  about a direct formula was not tested on these rule bases, whose output terms overlap.

## E4. EEG replication of the W3 eligibility

**Result, the same on both machines.** The eligible shares of the W3 governor do not carry over to Graz data
set 2a. At input core shares 0.25, 0.5 and 0.75 the median over the eight varying participants is
about twice the original: 19.9%, 67.8% and 93.0%, against 8.7%, 29.8% and 60.5%. Only core share 0
replicates, at 0.0%. On the three PhysioNet participants the medians fall inside the original ranges,
with one participant far outside them.

The eligible share is the share of control ticks on which the early exit applies. The run points to
what drives it: how far the decoder's confidence moves. In all three data sets, every participant
whose confidence spans at least 0.39 has shares at the original level. The participants above that
level are those whose confidence stays close to zero. This reading was made after seeing the results;
it is not one of the tests fixed in the protocol.

The exit stayed exact: 0 disagreements in 38,400 checks against the two engines.

### What ran

`e4_eeg_replication.py`, unchanged, on both machines, each after a quick run that ended with 0.
Nothing in E4 is timed.

| Machine | When | Exit status | Files |
| --- | --- | --- | --- |
| Laptop (Intel Core i9-9880H, macOS 26.7.3) | 20 November, 00:20 to 00:34 local time (UTC−3) | 0 | [`e4_summary.md`](results/laptop-i9-16cpu-32gb/e4/e4_summary.md), [`e4.json`](results/laptop-i9-16cpu-32gb/e4/e4.json), [log](results/laptop-i9-16cpu-32gb/e4/run.log) |
| EC2 instance | 20 November, 04:07 to 04:11 UTC | 0 | [`e4_summary.md`](results/ec2-xeon-2cpu-8gb/e4/e4_summary.md), [`e4.json`](results/ec2-xeon-2cpu-8gb/e4/e4.json), [log](results/ec2-xeon-2cpu-8gb/e4/run.log) |

**The two runs give the same numbers.** For all twelve participants the tick counts, the held-out
accuracy and the 288 eligible shares (8 designs, 3 kinds of tick) are identical to the last digit.
The four verdicts per data set and layout are the same, and so is step 0. The confidence percentiles
differ by 10⁻¹³ at most. Every figure below holds for both machines.

- **Step 0 passed.** The script's own pipeline reproduces `w3_bci.py` on data set 2b for subjects 1
  and 4: same tick counts (33,218 and 32,933) and a largest difference of 0 in the eligible shares.
- **Primary, Graz 2a.** Nine participants. The decoder is fitted on session T and session E is
  replayed, 209,306 ticks in all. No sample had to be replaced and no tick was left out.
- **Secondary, PhysioNet.** Participants S001 to S003. The decoder is fitted on runs 4 and 8 and
  run 12 is replayed, 3,640 ticks in all.

### Verdicts by the criterion fixed in the protocol

A data set replicates a core share when its median over the varying participants falls inside the
original range. "Varying" leaves out a participant whose confidence stays within 0.05 between its 5th
and 95th percentile: A04 in data set 2a, nobody in PhysioNet.

| Data set | Output layout | Core share 0 | 0.25 | 0.5 | 0.75 |
| --- | --- | --- | --- | --- | --- |
| Original W3 (2b), range | interior | 0.0–4.1% | 5.6–11.9% | 23.2–38.2% | 54.9–71.6% |
| Graz 2a, median of 8 | interior | 0.0%, yes | 19.9%, no | 67.8%, no | 93.0%, no |
| PhysioNet, median of 3 | interior | 0.0%, yes | 10.9%, yes | 34.0%, yes | 64.4%, yes |
| Original W3 (2b), range | edge | 0.0–0.0% | 4.0–10.2% | 16.2–38.2% | 35.6–71.6% |
| Graz 2a, median of 8 | edge | 0.0%, yes | 19.9%, no | 67.8%, no | 93.0%, no |
| PhysioNet, median of 3 | edge | 0.0%, yes | 10.9%, no | 34.0%, yes | 64.4%, yes |

The PhysioNet verdicts rest on three participants, and the median of three is the middle one: S001
and S002 are at the original level and S003 is at 76 to 100%. The protocol called this data set a
compatibility check, and it is no more than that.

### Per participant

Confidence runs from −1 to 1. Its span is the distance between its 5th and 95th percentile over the
replayed ticks. Accuracy is on the held-out left and right trials. Shares are for the interior layout.

| Participant | Held-out accuracy (trials) | Confidence span | Eligible at 0.25 | 0.5 | 0.75 |
| --- | --- | --- | --- | --- | --- |
| A01 | 0.52 (141) | 0.14 | 66.4% | 99.4% | 100.0% |
| A02 | 0.50 (142) | 0.25 | 43.1% | 83.6% | 98.6% |
| A03 | 0.87 (137) | 1.40 | 9.6% | 28.0% | 58.3% |
| A04 | 0.49 (116) | 0.03 | 99.9% | 100.0% | 100.0% |
| A05 | 0.47 (135) | 0.12 | 40.1% | 98.5% | 100.0% |
| A06 | 0.59 (108) | 0.50 | 10.0% | 33.3% | 64.1% |
| A07 | 0.58 (140) | 0.20 | 19.6% | 77.2% | 98.7% |
| A08 | 0.68 (134) | 0.32 | 20.1% | 58.5% | 87.4% |
| A09 | 0.82 (130) | 0.82 | 12.5% | 39.7% | 68.6% |
| S001 | 0.67 (15) | 0.44 | 9.8% | 31.6% | 60.2% |
| S002 | 0.67 (15) | 0.51 | 10.9% | 34.0% | 64.4% |
| S003 | 0.67 (15) | 0.13 | 76.4% | 100.0% | 100.0% |

At core share 0 every participant is at 0.0% except A03 (2.4%) and A09 (0.1%). The share grows with
the core share in all twelve. Ticks during left or right imagery and all other ticks give similar
shares (2a medians at core share 0.5: 72.9% and 78.6%).

### Reading: the share follows the confidence span

This grouping was made after the results were seen. The limit of 0.39 is the narrowest span among the
eight varying subjects of the original (subject 2 of data set 2b).

| Confidence span | Participants | Eligible at 0.25 | 0.5 | 0.75 |
| --- | --- | --- | --- | --- |
| Below 0.05 (flat) | 2b subject 3, A04 | 99.9–100.0% | 100.0% | 100.0% |
| 0.12 to 0.32 | A01, A02, A05, A07, A08, S003 | 19.6–76.4% | 58.5–100.0% | 87.4–100.0% |
| 0.39 and above | the eight varying 2b subjects, A03, A06, A09, S001, S002 | 5.6–12.5% | 23.2–39.7% | 54.9–71.6% |

- **The thirteen participants of the last row agree across data sets.** Their ranges are the original
  ranges, widened by 0.6 points at core share 0.25 and by 1.5 points at 0.5 (both from A09).
- **The mechanism is the one of subject 3, in a milder form.** The central input term has a core of
  ±0.0625, ±0.125 and ±0.1875 around zero at core shares 0.25, 0.5 and 0.75. A confidence that stays
  near zero sits inside it, one rule fires, and the tick exits. A01 shows it: 90% of its confidence
  lies between −0.065 and 0.074, and its share goes from 66.4% to 99.4% as the core widens from
  ±0.0625 to ±0.125.
- **A narrow span goes with a decoder close to chance, but accuracy alone does not sort the
  participants.** Five of the nine 2a participants decode between 0.47 and 0.58. A06 (0.59) is at the
  original level and A08 (0.68) is above it.
- **Why the 2a decoders are weak was not tested.** The pipeline uses three monopolar channels as
  recorded, where data set 2b is bipolar. The protocol kept that difference on purpose.

### Which conclusions change

**Changed.** The W3 eligibility figures (8.7%, 29.8% and 60.5% for the interior layout) are not a
property of EEG decoder output in general. They hold for a decoder whose confidence moves over a wide
range, as it does for eight of the nine subjects of data set 2b. A decoder whose confidence spans
0.12 to 0.32 gives 20 to 76% eligible ticks at core share 0.25, against 6 to 13%, and 87 to 100% at
0.75. The rule that sets flat participants aside (span below 0.05) catches only the extreme case.

**Unchanged.**

- With triangular inputs (core share 0) the governor has almost no eligible tick: medians of 0.0% in
  both new data sets.
- The eligible share grows with the input core share in every participant.
- The certificate agrees with both engines on every tick checked.
- E4 says nothing about speed-ups. More eligible ticks mean a larger saving for the early exit over
  a sampled defuzzifier, and E1 showed that the direct formula is faster still wherever it applies.

### Limits

- The grouping by confidence span is a reading made after the fact. It would need its own test on
  data not used here.
- PhysioNet has three participants and 15 held-out trials each. All three score 10 of 15.
- Held-out accuracy is measured differently in the original (a held-out training session of 2b) and
  here (session E, or run 12), so accuracies are not compared across data sets.
