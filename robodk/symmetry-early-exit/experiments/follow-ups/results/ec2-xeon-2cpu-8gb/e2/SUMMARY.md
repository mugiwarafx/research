# Symmetry early exit: run summary

Machine: host = ec2-xeon-2cpu-8gb, platform = Linux-7.0.0-1010-aws-x86_64-with-glibc2.43, cpu = Intel(R) Xeon(R) Platinum 8259CL CPU @ 2.50GHz, python = 3.13.12, cc = cc (Ubuntu 15.2.0-16ubuntu1) 15.2.0, pinned_core = taskset -c 1, started = 2026-11-19 21:38:58 +0000

## W1. Published controllers, uniform inputs

| Controller | Output | Certified output terms | Eligible inputs | Eligible inputs, exact firing | Largest gap to the engine (share of range) | Defuzzification share of an inference |
| --- | --- | --- | --- | --- | --- | --- |
| AllTerms.fll | AllOutputTerms | 5/20 | 0.0% | 0.0% | 0.0e+00 | 99% |
| ObstacleAvoidance.fll | mSteer | 0/2 | 0.0% | 0.0% | 0.0e+00 | 99% |
| SimpleDimmer.fll | Power | 3/3 | 49.7% | 49.7% | 2.2e-15 | 99% |
| SimpleDimmerChained.fll | Power | 3/3 | 49.7% | 49.7% | 2.2e-15 | 27% |
| SimpleDimmerChained.fll | InversePower | 1/3 | 0.0% | 0.0% | 0.0e+00 | 72% |
| SimpleDimmerInverse.fll | Power | 3/3 | 49.7% | 49.7% | 2.2e-15 | 27% |
| SimpleDimmerInverse.fll | InversePower | 1/3 | 0.0% | 0.0% | 0.0e+00 | 72% |
| matlab/mam21.fll | force | 0/4 | 0.0% | 0.0% | 0.0e+00 | 99% |
| matlab/mam22.fll | force | 0/4 | 0.0% | 0.0% | 0.0e+00 | 50% |
| matlab/mam22.fll | force2 | 0/4 | 0.0% | 0.0% | 0.0e+00 | 50% |
| matlab/shower.fll | cold | 3/5 | 29.9% | 29.9% | 2.8e-16 | 50% |
| matlab/shower.fll | hot | 3/5 | 30.1% | 30.1% | 2.5e-16 | 49% |
| matlab/tank.fll | valve | 5/5 | 0.0% | 0.0% | 0.0e+00 | 99% |
| matlab/tank2.fll | valve | 5/5 | 67.5% | 67.5% | 3.3e-16 | 98% |
| matlab/tipper.fll | tip | 3/3 | 0.0% | 0.0% | 0.0e+00 | 99% |
| matlab/tipper1.fll | tip | 3/3 | 0.0% | 0.0% | 0.0e+00 | 99% |
| octave/investment_portfolio.fll | PercentageInStocks | 1/3 | 0.0% | 0.0% | 0.0e+00 | 99% |
| octave/mamdani_tip_calculator.fll | Tip | 1/3 | 14.5% | 14.5% | 0.0e+00 | 48% |
| octave/mamdani_tip_calculator.fll | CheckPlusTip | 1/3 | 14.5% | 14.5% | 3.0e-15 | 51% |

5000 uniform inputs per controller. Eligible inputs: read from the rules the engine fired (pyfuzzylite fires a rule above an activation of 1e-05). Exact firing: the same inputs with the threshold set to 0.

## Early exit inside pyfuzzylite (uniform inputs)

| Controller | Resolution | Without (us) | With (us) | Speed-up [95% interval] | Exits | Largest gap (share of range) |
| --- | --- | --- | --- | --- | --- | --- |
| matlab/tank2.fll | as shipped | 2550 | 1192 | 2.14x [2.10, 2.16] | 65.0% | 3.3e-16 |
| SimpleDimmer.fll | as shipped | 2731 | 1744 | 1.57x [1.54, 1.59] | 48.1% | 2.0e-15 |
| matlab/shower.fll | as shipped | 6951 | 5340 | 1.30x [1.29, 1.31] | 30.2% | 2.2e-16 |
| octave/mamdani_tip_calculator.fll | as shipped | 7240 | 6645 | 1.09x [1.08, 1.10] | 13.4% | 3.0e-15 |
| matlab/tipper.fll | as shipped | 4151 | 4121 | 1.01x [0.99, 1.02] | 0.0% | 0.0e+00 |
| SimpleDimmer.fll | 200 | 2825 | 1769 | 1.60x | 48.1% | 2.0e-15 |
| SimpleDimmer.fll | 101 | 1419 | 937 | 1.52x | 48.1% | 2.5e-03 |
| SimpleDimmer.fll | 1001 | 13958 | 9018 | 1.55x | 48.1% | 2.5e-04 |

## scikit-fuzzy: share of compute() spent in defuzzification (shower)

| Universe points | compute() (us) | Defuzzification share | With exit (us) | Speed-up [95% interval] | Exits |
| --- | --- | --- | --- | --- | --- |
| 101 | 4238 | 16.9% | 4023 | 1.05x [1.04, 1.06] | 29.3% |
| 201 | 4433 | 20.8% | 4290 | 1.03x [1.02, 1.05] | 29.3% |
| 1001 | 6289 | 41.9% | 5430 | 1.16x [1.14, 1.18] | 29.3% |

## C microbenchmark

```
ns per defuzzification           1 active term (eligible)             2 active terms             3 active terms
sampled-eval n=101                                  357.0                      509.4                      702.0
sampled-table n=101                                 197.9                      232.6                      265.4
sampled-table n=1001                               1893.8                     2220.2                     2495.9
exact (closed form)                                  50.4                      146.2                      268.3
check only                                           18.2                       15.1                       13.8
check + sampled-table n=101                          16.2                      222.9                      253.1
check + exact                                        16.3                      156.4                      274.5

2-input, 25-rule inference, uniform inputs, sampled-table n=101 (synthetic rule base)
  fuzzify + rules only            64.4 ns
  full inference                 309.4 ns   (defuzzification share 79%)
  full inference + early exit    294.7 ns   (eligible inputs 12.4%, predicted by cost model 279.0 ns)
```

## W2. Published controllers in closed loop

| Controller | Output | Sensor | Eligible ticks | Range over set-point intervals | Settled | Moving | Eligible ticks, exact firing | Time settled | Without (us) | With (us) | Speed-up [95% interval] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| matlab/tank2.fll | valve | ideal | 27.2% | 0-76% | 28.4% | 20.2% | 27.1% (0-76%) | 86% | 3007 | 2450 | 1.23x [1.22, 1.23] |
| matlab/tank2.fll | valve | adc12 | 3.0% | 0-9% | 0.3% | 22.0% | 3.0% (0-9%) | 87% | 3338 | 3276 | 1.02x [1.01, 1.03] |
| matlab/tank2.fll | valve | adc12_noise | 3.5% | 0-11% | 0.8% | 25.0% | 3.5% (0-11%) | 89% | 3297 | 3230 | 1.02x [1.02, 1.03] |
| matlab/tank2.fll | valve | adc10 | 2.8% | 0-8% | 0.0% | 27.0% | 2.8% (0-8%) | 90% | 3302 | 3245 | 1.02x [1.01, 1.03] |
| matlab/tank.fll | valve | ideal | 0.0% | 0-0% | 0.0% | 0.0% | 0.0% (0-0%) | 17% | 6990 | 6984 | 1.00x [1.00, 1.01] |
| matlab/tank.fll | valve | adc12 | 0.0% | 0-0% | 0.0% | 0.0% | 0.0% (0-0%) | 17% | 6984 | 7008 | 1.00x [0.99, 1.01] |
| matlab/tank.fll | valve | adc12_noise | 0.0% | 0-0% | 0.0% | 0.0% | 0.0% (0-0%) | 18% | 7057 | 7107 | 0.99x [0.99, 1.00] |
| matlab/tank.fll | valve | adc10 | 0.0% | 0-0% | 0.0% | 0.0% | 0.0% (0-0%) | 19% | 6962 | 6967 | 1.00x [0.99, 1.01] |
| matlab/shower.fll | cold | ideal | 19.3% | 0-39% | 24.6% | 2.7% | 0.5% (0-5%) | 76% | 8098 | 7329 | 1.10x [1.10, 1.11] |
| matlab/shower.fll | hot | ideal | 18.9% | 0-39% | 24.6% | 0.9% | 0.0% (0-0%) | 76% | 8098 | 7329 | 1.10x [1.10, 1.11] |
| matlab/shower.fll | cold | adc12 | 44.9% | 16-63% | 58.2% | 2.8% | 44.8% (16-63%) | 76% | 6735 | 4928 | 1.37x [1.35, 1.38] |
| matlab/shower.fll | hot | adc12 | 44.4% | 16-63% | 58.2% | 0.9% | 44.4% (16-63%) | 76% | 6735 | 4928 | 1.37x [1.35, 1.38] |
| matlab/shower.fll | cold | adc12_noise | 7.7% | 2-13% | 9.5% | 2.3% | 7.7% (2-13%) | 76% | 9819 | 9400 | 1.04x [1.02, 1.07] |
| matlab/shower.fll | hot | adc12_noise | 7.3% | 2-11% | 9.5% | 0.4% | 7.3% (2-11%) | 76% | 9819 | 9400 | 1.04x [1.02, 1.07] |
| matlab/shower.fll | cold | adc10 | 55.2% | 32-72% | 71.8% | 2.8% | 55.2% (32-72%) | 76% | 6293 | 3993 | 1.58x [1.56, 1.60] |
| matlab/shower.fll | hot | adc10 | 54.8% | 32-72% | 71.8% | 1.0% | 54.8% (32-72%) | 76% | 6293 | 3993 | 1.58x [1.56, 1.60] |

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
| 0.00 interior | 0.0% | 1535 | 17.6 | 1.1% | -0.0% | 6036 | 79.7% | -0.2% |
| 0.00 edge | 0.0% | 1535 | 18.0 | 1.1% | -0.1% | 6045 | 79.8% | 0.3% |
| 0.25 interior | 8.3% | 1535 | 15.6 | 1.0% | -0.0% | 4732 | 75.2% | 3.2% |
| 0.25 edge | 6.7% | 1535 | 16.3 | 1.0% | -0.0% | 4705 | 75.5% | 2.0% |
| 0.50 interior | 27.7% | 1535 | 13.8 | 0.9% | 0.1% | 3687 | 70.3% | 11.0% |
| 0.50 edge | 24.7% | 1535 | 14.7 | 0.9% | 0.1% | 3764 | 70.2% | 10.0% |
| 0.75 interior | 61.0% | 1535 | 12.1 | 0.8% | 0.2% | 2791 | 64.2% | 29.8% |
| 0.75 edge | 54.7% | 1535 | 13.0 | 0.8% | 0.2% | 2831 | 64.3% | 26.2% |

Timed subjects: [1, 2, 3, 4, 5, 6, 7, 8, 9].

## W4. Cost model on a synthetic sweep

Engine: lean. Parts (us): plain_eligible_us 10.6, plain_ineligible_us 17.1, exit_eligible_us 4.3, exit_ineligible_us 16.8

| Eligible share p | Measured speed-up | Conditional model | Flat model |
| --- | --- | --- | --- |
| 0.0 | 0.94x | 1.02x | 1.00x |
| 0.1 | 1.02x | 1.06x | 1.08x |
| 0.2 | 1.06x | 1.10x | 1.17x |
| 0.3 | 1.03x | 1.16x | 1.27x |
| 0.4 | 1.17x | 1.23x | 1.39x |
| 0.5 | 1.25x | 1.31x | 1.54x |
| 0.6 | 1.30x | 1.41x | 1.71x |
| 0.7 | 1.41x | 1.55x | 1.91x |
| 0.8 | 1.70x | 1.74x | 2.23x |
| 0.9 | 1.90x | 2.01x | 2.46x |
| 1.0 | 2.48x | 2.44x | 2.47x |

Engine: pyfuzzylite. Parts (us): plain_eligible_us 2875.7, plain_ineligible_us 4384.7, exit_eligible_us 77.0, exit_ineligible_us 4413.3

| Eligible share p | Measured speed-up | Conditional model | Flat model |
| --- | --- | --- | --- |
| 0.0 | 0.97x | 0.99x | 1.00x |
| 0.1 | 1.07x | 1.06x | 1.11x |
| 0.2 | 1.13x | 1.15x | 1.24x |
| 0.3 | 1.29x | 1.26x | 1.42x |
| 0.4 | 1.40x | 1.41x | 1.64x |
| 0.5 | 1.70x | 1.62x | 1.96x |
| 0.6 | 1.95x | 1.92x | 2.42x |
| 0.7 | 2.36x | 2.42x | 3.16x |
| 0.8 | 3.31x | 3.37x | 4.57x |
| 0.9 | 6.28x | 5.93x | 8.18x |
| 1.0 | 41.31x | 37.36x | 39.29x |

## RoboDK API round trip

not run
