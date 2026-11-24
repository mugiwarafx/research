# Symmetry early exit: run summary

Machine: host = laptop-i9-16cpu-32gb, platform = macOS-26.7.3-x86_64-i386-64bit-Mach-O, cpu = Intel(R) Core(TM) i9-9880H CPU @ 2.30GHz, python = 3.13.12, cc = Apple clang version 21.0.0 (clang-2100.1.1.101), pinned_core = none, started = 2026-11-18 23:56:46 -0300

## W1. Published controllers, uniform inputs

| Controller | Output | Certified output terms | Eligible inputs | Eligible inputs, exact firing | Largest gap to the engine (share of range) | Defuzzification share of an inference |
| --- | --- | --- | --- | --- | --- | --- |
| AllTerms.fll | AllOutputTerms | 5/20 | 0.0% | 0.0% | 0.0e+00 | 99% |
| ObstacleAvoidance.fll | mSteer | 0/2 | 0.0% | 0.0% | 0.0e+00 | 98% |
| SimpleDimmer.fll | Power | 3/3 | 49.7% | 49.7% | 2.2e-15 | 98% |
| SimpleDimmerChained.fll | Power | 3/3 | 49.7% | 49.7% | 2.2e-15 | 27% |
| SimpleDimmerChained.fll | InversePower | 1/3 | 0.0% | 0.0% | 0.0e+00 | 72% |
| SimpleDimmerInverse.fll | Power | 3/3 | 49.7% | 49.7% | 2.2e-15 | 27% |
| SimpleDimmerInverse.fll | InversePower | 1/3 | 0.0% | 0.0% | 0.0e+00 | 72% |
| matlab/mam21.fll | force | 0/4 | 0.0% | 0.0% | 0.0e+00 | 99% |
| matlab/mam22.fll | force | 0/4 | 0.0% | 0.0% | 0.0e+00 | 50% |
| matlab/mam22.fll | force2 | 0/4 | 0.0% | 0.0% | 0.0e+00 | 50% |
| matlab/shower.fll | cold | 3/5 | 29.9% | 29.9% | 2.8e-16 | 49% |
| matlab/shower.fll | hot | 3/5 | 30.1% | 30.1% | 2.5e-16 | 49% |
| matlab/tank.fll | valve | 5/5 | 0.0% | 0.0% | 0.0e+00 | 99% |
| matlab/tank2.fll | valve | 5/5 | 67.5% | 67.5% | 3.3e-16 | 99% |
| matlab/tipper.fll | tip | 3/3 | 0.0% | 0.0% | 0.0e+00 | 99% |
| matlab/tipper1.fll | tip | 3/3 | 0.0% | 0.0% | 0.0e+00 | 99% |
| octave/investment_portfolio.fll | PercentageInStocks | 1/3 | 0.0% | 0.0% | 0.0e+00 | 99% |
| octave/mamdani_tip_calculator.fll | Tip | 1/3 | 14.5% | 14.5% | 0.0e+00 | 49% |
| octave/mamdani_tip_calculator.fll | CheckPlusTip | 1/3 | 14.5% | 14.5% | 3.0e-15 | 50% |

5000 uniform inputs per controller. Eligible inputs: read from the rules the engine fired (pyfuzzylite fires a rule above an activation of 1e-05). Exact firing: the same inputs with the threshold set to 0.

## Early exit inside pyfuzzylite (uniform inputs)

| Controller | Resolution | Without (us) | With (us) | Speed-up [95% interval] | Exits | Largest gap (share of range) |
| --- | --- | --- | --- | --- | --- | --- |
| matlab/tank2.fll | as shipped | 3167 | 1476 | 2.15x [2.13, 2.18] | 65.0% | 3.3e-16 |
| SimpleDimmer.fll | as shipped | 3490 | 2208 | 1.58x [1.57, 1.64] | 48.1% | 2.0e-15 |
| matlab/shower.fll | as shipped | 8495 | 6578 | 1.29x [1.27, 1.31] | 30.2% | 2.2e-16 |
| octave/mamdani_tip_calculator.fll | as shipped | 9019 | 8104 | 1.11x [1.10, 1.14] | 13.4% | 3.0e-15 |
| matlab/tipper.fll | as shipped | 5120 | 5121 | 1.00x [0.99, 1.01] | 0.0% | 0.0e+00 |
| SimpleDimmer.fll | 200 | 3487 | 2246 | 1.55x | 48.1% | 2.0e-15 |
| SimpleDimmer.fll | 101 | 1775 | 1078 | 1.65x | 48.1% | 2.5e-03 |
| SimpleDimmer.fll | 1001 | 16990 | 11019 | 1.54x | 48.1% | 2.5e-04 |

## scikit-fuzzy: share of compute() spent in defuzzification (shower)

| Universe points | compute() (us) | Defuzzification share | With exit (us) | Speed-up [95% interval] | Exits |
| --- | --- | --- | --- | --- | --- |
| 101 | 6186 | 10.9% | 7106 | 0.87x [0.85, 0.95] | 29.3% |
| 201 | 5600 | 14.0% | 4618 | 1.21x [1.14, 1.24] | 29.3% |
| 1001 | 6508 | 32.6% | 6179 | 1.05x [1.01, 1.08] | 29.3% |

## C microbenchmark

```
ns per defuzzification           1 active term (eligible)             2 active terms             3 active terms
sampled-eval n=101                                  190.5                      277.2                      386.8
sampled-table n=101                                 141.9                      150.7                      174.4
sampled-table n=1001                               1312.8                     1603.8                     1771.8
exact (closed form)                                  40.9                      122.8                      226.1
check only                                            9.7                        8.7                        8.5
check + sampled-table n=101                           8.5                      157.2                      173.9
check + exact                                         9.0                      123.5                      226.2

2-input, 25-rule inference, uniform inputs, sampled-table n=101 (synthetic rule base)
  fuzzify + rules only            39.5 ns
  full inference                 207.5 ns   (defuzzification share 81%)
  full inference + early exit    200.3 ns   (eligible inputs 12.4%, predicted by cost model 186.7 ns)
```

## W2. Published controllers in closed loop

| Controller | Output | Sensor | Eligible ticks | Range over set-point intervals | Settled | Moving | Eligible ticks, exact firing | Time settled | Without (us) | With (us) | Speed-up [95% interval] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| matlab/tank2.fll | valve | ideal | 27.2% | 0-76% | 28.4% | 20.2% | 27.1% (0-76%) | 86% | 4124 | 3364 | 1.23x [1.21, 1.24] |
| matlab/tank2.fll | valve | adc12 | 3.0% | 0-9% | 0.3% | 22.0% | 3.0% (0-9%) | 87% | 4091 | 3967 | 1.03x [1.02, 1.04] |
| matlab/tank2.fll | valve | adc12_noise | 3.5% | 0-11% | 0.8% | 25.0% | 3.5% (0-11%) | 89% | 4016 | 3937 | 1.02x [0.98, 1.03] |
| matlab/tank2.fll | valve | adc10 | 2.8% | 0-8% | 0.0% | 27.0% | 2.8% (0-8%) | 90% | 4039 | 3958 | 1.02x [1.02, 1.02] |
| matlab/tank.fll | valve | ideal | 0.0% | 0-0% | 0.0% | 0.0% | 0.0% (0-0%) | 17% | 8431 | 8369 | 1.01x [1.00, 1.03] |
| matlab/tank.fll | valve | adc12 | 0.0% | 0-0% | 0.0% | 0.0% | 0.0% (0-0%) | 17% | 8398 | 8415 | 1.00x [0.99, 1.00] |
| matlab/tank.fll | valve | adc12_noise | 0.0% | 0-0% | 0.0% | 0.0% | 0.0% (0-0%) | 18% | 8408 | 8389 | 1.00x [1.00, 1.01] |
| matlab/tank.fll | valve | adc10 | 0.0% | 0-0% | 0.0% | 0.0% | 0.0% (0-0%) | 19% | 8500 | 8492 | 1.00x [1.00, 1.00] |
| matlab/shower.fll | cold | ideal | 19.3% | 0-39% | 24.6% | 2.7% | 0.5% (0-5%) | 76% | 9851 | 8906 | 1.11x [1.10, 1.11] |
| matlab/shower.fll | hot | ideal | 18.9% | 0-39% | 24.6% | 0.9% | 0.0% (0-0%) | 76% | 9851 | 8906 | 1.11x [1.10, 1.11] |
| matlab/shower.fll | cold | adc12 | 44.9% | 16-63% | 58.2% | 2.8% | 44.8% (16-63%) | 76% | 8230 | 6035 | 1.36x [1.36, 1.37] |
| matlab/shower.fll | hot | adc12 | 44.4% | 16-63% | 58.2% | 0.9% | 44.4% (16-63%) | 76% | 8230 | 6035 | 1.36x [1.36, 1.37] |
| matlab/shower.fll | cold | adc12_noise | 7.7% | 2-13% | 9.5% | 2.3% | 7.7% (2-13%) | 76% | 11342 | 10857 | 1.04x [1.04, 1.07] |
| matlab/shower.fll | hot | adc12_noise | 7.3% | 2-11% | 9.5% | 0.4% | 7.3% (2-11%) | 76% | 11342 | 10857 | 1.04x [1.04, 1.07] |
| matlab/shower.fll | cold | adc10 | 55.2% | 32-72% | 71.8% | 2.8% | 55.2% (32-72%) | 76% | 7619 | 4820 | 1.58x [1.57, 1.58] |
| matlab/shower.fll | hot | adc10 | 54.8% | 32-72% | 71.8% | 1.0% | 54.8% (32-72%) | 76% | 7619 | 4820 | 1.58x [1.57, 1.58] |

20000 control ticks of 0.1 s per run. Eligible ticks: read from the rules the engine fired, with pyfuzzylite's firing threshold of 1e-05. Exact firing: the same loop with the threshold set to 0 (20000 ticks), overall share and range over set-point intervals.

## W3. BCI decoder output driving a fuzzy governor

Eligible share of control ticks, by subject and design (input core share / output style):

| Subject | Held-out accuracy | 0.00 interior | 0.00 edge | 0.25 interior | 0.25 edge | 0.50 interior | 0.50 edge | 0.75 interior | 0.75 edge |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.61 | 0.0% | 0.0% | 8.6% | 8.6% | 29.0% | 28.6% | 59.9% | 58.3% |
| 2 | 0.60 | 0.0% | 0.0% | 10.2% | 10.2% | 38.2% | 38.2% | 71.6% | 71.6% |
| 3 | 0.51 | 0.0% | 0.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 4 | 0.99 | 4.1% | 0.0% | 11.9% | 4.0% | 32.8% | 16.2% | 62.8% | 35.6% |
| 5 | 0.87 | 0.7% | 0.0% | 8.1% | 6.3% | 28.7% | 24.9% | 59.6% | 51.5% |
| 6 | 0.60 | 0.1% | 0.0% | 7.4% | 6.9% | 27.2% | 25.7% | 58.7% | 55.1% |
| 7 | 0.61 | 0.0% | 0.0% | 5.6% | 5.6% | 23.2% | 23.2% | 54.9% | 54.7% |
| 8 | 0.86 | 0.0% | 0.0% | 8.7% | 8.7% | 30.7% | 30.2% | 61.1% | 59.4% |
| 9 | 0.85 | 0.3% | 0.0% | 8.8% | 7.7% | 31.4% | 28.3% | 62.4% | 56.5% |
| median, all subjects | 0.61 | 0.0% | 0.0% | 8.7% | 7.7% | 30.7% | 28.3% | 61.1% | 56.5% |
| median, varying output | 0.73 | 0.1% | 0.0% | 8.7% | 7.3% | 29.8% | 27.0% | 60.5% | 55.8% |
| range, varying output |  | 0.0-4.1% | 0.0-0.0% | 5.6-11.9% | 4.0-10.2% | 23.2-38.2% | 16.2-38.2% | 54.9-71.6% | 35.6-71.6% |

"Varying output" leaves out subjects whose decoder confidence stays within 0.05 between its 5th and 95th percentile: [3]. The paper quotes the medians and ranges of the varying-output rows.

Certificate cross-check against two engines: 0 disagreements in 28800 tick-design checks.

One control tick, median over timed subjects (microseconds; tick saving = share of the whole tick removed by the early exit):

| Design | Eligible (timed ticks) | Decode | Lean engine | Lean share of tick | Lean tick saving | pyfuzzylite | pyfuzzylite share of tick | pyfuzzylite tick saving |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 interior | 0.0% | 1492 | 15.5 | 1.0% | -0.0% | 7463 | 83.4% | 0.1% |
| 0.00 edge | 0.0% | 1492 | 15.4 | 1.0% | -0.0% | 7521 | 83.6% | -0.2% |
| 0.25 interior | 8.3% | 1492 | 14.2 | 1.0% | -0.0% | 5925 | 80.3% | 2.9% |
| 0.25 edge | 6.7% | 1492 | 14.0 | 0.9% | -0.0% | 5917 | 80.0% | 2.4% |
| 0.50 interior | 27.7% | 1492 | 13.0 | 0.9% | 0.1% | 4602 | 75.5% | 11.6% |
| 0.50 edge | 24.7% | 1492 | 12.7 | 0.9% | 0.1% | 4642 | 75.8% | 10.4% |
| 0.75 interior | 61.0% | 1492 | 11.6 | 0.8% | 0.2% | 3508 | 71.0% | 32.5% |
| 0.75 edge | 54.7% | 1492 | 11.5 | 0.8% | 0.2% | 3524 | 71.0% | 28.5% |

Timed subjects: [1, 2, 3, 4, 5, 6, 7, 8, 9].

## W4. Cost model on a synthetic sweep

Engine: lean. Parts (us): plain_eligible_us 11.2, plain_ineligible_us 14.9, exit_eligible_us 4.5, exit_ineligible_us 15.5

| Eligible share p | Measured speed-up | Conditional model | Flat model |
| --- | --- | --- | --- |
| 0.0 | 0.97x | 0.96x | 1.00x |
| 0.1 | 1.01x | 1.01x | 1.07x |
| 0.2 | 1.06x | 1.07x | 1.16x |
| 0.3 | 1.12x | 1.13x | 1.25x |
| 0.4 | 1.21x | 1.21x | 1.36x |
| 0.5 | 1.30x | 1.30x | 1.48x |
| 0.6 | 1.41x | 1.42x | 1.62x |
| 0.7 | 1.56x | 1.57x | 1.79x |
| 0.8 | 1.77x | 1.77x | 1.98x |
| 0.9 | 2.03x | 2.05x | 2.19x |
| 1.0 | 2.48x | 2.46x | 2.44x |

Engine: pyfuzzylite. Parts (us): plain_eligible_us 3632.2, plain_ineligible_us 5104.0, exit_eligible_us 82.7, exit_ineligible_us 5466.2

| Eligible share p | Measured speed-up | Conditional model | Flat model |
| --- | --- | --- | --- |
| 0.0 | 1.00x | 0.93x | 1.00x |
| 0.1 | 1.04x | 1.01x | 1.11x |
| 0.2 | 1.09x | 1.10x | 1.25x |
| 0.3 | 1.28x | 1.21x | 1.42x |
| 0.4 | 1.65x | 1.36x | 1.65x |
| 0.5 | 1.68x | 1.57x | 1.96x |
| 0.6 | 1.94x | 1.89x | 2.43x |
| 0.7 | 2.46x | 2.40x | 3.19x |
| 0.8 | 3.47x | 3.39x | 4.61x |
| 0.9 | 6.23x | 6.09x | 8.35x |
| 1.0 | 40.83x | 43.90x | 44.12x |

## RoboDK API round trip

not run
