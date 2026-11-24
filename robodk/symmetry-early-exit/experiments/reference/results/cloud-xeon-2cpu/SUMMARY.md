# Symmetry early exit: run summary

Machine: host = cloud-xeon-2cpu, platform = Linux-6.18.44-fc-v653-x86_64-with-glibc2.39, cpu = Intel(R) Xeon(R) Processor @ 2.10GHz, python = 3.13.18, cc = gcc 13.3.0 (-O2), pinned_core = taskset -c 1 for timed steps, started = 2026-11-18

## W1. Published controllers, uniform inputs

| Controller | Output | Certified output terms | Eligible inputs | Eligible inputs, exact firing | Largest gap to the engine (share of range) | Defuzzification share of an inference |
| --- | --- | --- | --- | --- | --- | --- |
| AllTerms.fll | AllOutputTerms | 5/20 | 0.0% | 0.0% | 0.0e+00 | 98% |
| ObstacleAvoidance.fll | mSteer | 0/2 | 0.0% | 0.0% | 0.0e+00 | 100% |
| SimpleDimmer.fll | Power | 3/3 | 49.7% | 49.7% | 2.2e-15 | 99% |
| SimpleDimmerChained.fll | Power | 3/3 | 49.7% | 49.7% | 2.2e-15 | 28% |
| SimpleDimmerChained.fll | InversePower | 1/3 | 0.0% | 0.0% | 0.0e+00 | 72% |
| SimpleDimmerInverse.fll | Power | 3/3 | 49.7% | 49.7% | 2.2e-15 | 27% |
| SimpleDimmerInverse.fll | InversePower | 1/3 | 0.0% | 0.0% | 0.0e+00 | 73% |
| matlab/mam21.fll | force | 0/4 | 0.0% | 0.0% | 0.0e+00 | 99% |
| matlab/mam22.fll | force | 0/4 | 0.0% | 0.0% | 0.0e+00 | 50% |
| matlab/mam22.fll | force2 | 0/4 | 0.0% | 0.0% | 0.0e+00 | 49% |
| matlab/shower.fll | cold | 3/5 | 29.9% | 29.9% | 2.8e-16 | 50% |
| matlab/shower.fll | hot | 3/5 | 30.1% | 30.1% | 2.5e-16 | 50% |
| matlab/tank.fll | valve | 5/5 | 0.0% | 0.0% | 0.0e+00 | 98% |
| matlab/tank2.fll | valve | 5/5 | 67.5% | 67.5% | 3.3e-16 | 98% |
| matlab/tipper.fll | tip | 3/3 | 0.0% | 0.0% | 0.0e+00 | 100% |
| matlab/tipper1.fll | tip | 3/3 | 0.0% | 0.0% | 0.0e+00 | 100% |
| octave/investment_portfolio.fll | PercentageInStocks | 1/3 | 0.0% | 0.0% | 0.0e+00 | 100% |
| octave/mamdani_tip_calculator.fll | Tip | 1/3 | 14.5% | 14.5% | 0.0e+00 | 49% |
| octave/mamdani_tip_calculator.fll | CheckPlusTip | 1/3 | 14.5% | 14.5% | 3.0e-15 | 51% |

5000 uniform inputs per controller. Eligible inputs: read from the rules the engine fired (pyfuzzylite fires a rule above an activation of 1e-05). Exact firing: the same inputs with the threshold set to 0.

## Early exit inside pyfuzzylite (uniform inputs)

| Controller | Resolution | Without (us) | With (us) | Speed-up [95% interval] | Exits | Largest gap (share of range) |
| --- | --- | --- | --- | --- | --- | --- |
| matlab/tank2.fll | as shipped | 2159 | 1021 | 2.12x | 65.0% | 3.3e-16 |
| SimpleDimmer.fll | as shipped | 2403 | 1545 | 1.56x | 48.1% | 2.0e-15 |
| matlab/shower.fll | as shipped | 5772 | 4492 | 1.28x | 30.2% | 2.2e-16 |
| octave/mamdani_tip_calculator.fll | as shipped | 6194 | 5870 | 1.06x | 13.4% | 3.0e-15 |
| matlab/tipper.fll | as shipped | 3458 | 3516 | 0.98x | 0.0% | 0.0e+00 |
| SimpleDimmer.fll | 200 | 2501 | 1546 | 1.62x | 48.1% | 2.0e-15 |
| SimpleDimmer.fll | 101 | 1191 | 748 | 1.59x | 48.1% | 2.5e-03 |
| SimpleDimmer.fll | 1001 | 11729 | 7942 | 1.48x | 48.1% | 2.5e-04 |

## scikit-fuzzy: share of compute() spent in defuzzification (shower)

| Universe points | compute() (us) | Defuzzification share | With exit (us) | Speed-up [95% interval] | Exits |
| --- | --- | --- | --- | --- | --- |
| 101 | 2885 | 12.0% | 2846 | 1.01x | 29.3% |
| 201 | 3113 | 15.2% | 3055 | 1.02x | 29.3% |
| 1001 | 4049 | 36.2% | 3682 | 1.10x | 29.3% |

## C microbenchmark

```
### gcc -O2
ns per defuzzification           1 active term (eligible)             2 active terms             3 active terms
sampled-eval n=101                                  243.0                      456.0                      587.7
sampled-table n=101                                 160.9                      239.4                      304.1
sampled-table n=1001                               1277.0                     1843.3                     2325.1
exact (closed form)                                  37.5                      127.8                      240.2
check only                                           11.8                        9.8                        9.2
check + sampled-table n=101                          11.4                      231.7                      324.5
check + exact                                        12.6                      135.3                      252.6

2-input, 25-rule inference, uniform inputs, sampled-table n=101 (synthetic rule base)
  fuzzify + rules only            73.1 ns
  full inference                 340.6 ns   (defuzzification share 79%)
  full inference + early exit    326.7 ns   (eligible inputs 12.4%, predicted by cost model 307.4 ns)

### gcc -O3 -march=native
ns per defuzzification           1 active term (eligible)             2 active terms             3 active terms
sampled-eval n=101                                  201.9                      296.5                      362.3
sampled-table n=101                                  99.1                      111.0                      125.5
sampled-table n=1001                                914.0                     1147.5                     1322.6
exact (closed form)                                  31.4                      103.4                      193.5
check only                                            7.4                        6.2                        6.3
check + sampled-table n=101                           7.9                      117.9                      127.6
check + exact                                         6.9                      110.5                      201.7

2-input, 25-rule inference, uniform inputs, sampled-table n=101 (synthetic rule base)
  fuzzify + rules only            36.4 ns
  full inference                 160.6 ns   (defuzzification share 77%)
  full inference + early exit    151.5 ns   (eligible inputs 12.4%, predicted by cost model 145.2 ns)
```

## W2. Published controllers in closed loop

| Controller | Output | Sensor | Eligible ticks | Range over set-point intervals | Settled | Moving | Eligible ticks, exact firing | Time settled | Without (us) | With (us) | Speed-up [95% interval] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| matlab/tank2.fll | valve | ideal | 22.7% | 0-76% | 23.6% | 16.8% | 22.6% (0-76%) | 86% | 2808 | 2400 | 1.17x |
| matlab/tank2.fll | valve | adc12 | 2.5% | 0-9% | 0.3% | 18.3% | 2.5% (0-9%) | 88% | 3002 | 2751 | 1.09x |
| matlab/tank2.fll | valve | adc12_noise | 2.8% | 0-10% | 0.6% | 21.1% | 2.8% (0-10%) | 89% | 2848 | 2909 | 0.98x |
| matlab/tank2.fll | valve | adc10 | 2.3% | 0-8% | 0.0% | 22.9% | 2.3% (0-8%) | 90% | 2894 | 2901 | 1.00x |
| matlab/tank.fll | valve | ideal | 0.0% | 0-0% | 0.0% | 0.0% | 0.0% (0-0%) | 17% | 6254 | 6204 | 1.01x |
| matlab/tank.fll | valve | adc12 | 0.0% | 0-0% | 0.0% | 0.0% | 0.0% (0-0%) | 17% | 6295 | 6292 | 1.00x |
| matlab/tank.fll | valve | adc12_noise | 0.0% | 0-0% | 0.0% | 0.0% | 0.0% (0-0%) | 17% | 6202 | 5835 | 1.06x |
| matlab/tank.fll | valve | adc10 | 0.0% | 0-0% | 0.0% | 0.0% | 0.0% (0-0%) | 19% | 5875 | 5868 | 1.00x |
| matlab/shower.fll | cold | ideal | 18.6% | 0-39% | 23.7% | 2.3% | 0.4% (0-5%) | 76% | 6766 | 6200 | 1.09x |
| matlab/shower.fll | hot | ideal | 18.2% | 0-39% | 23.7% | 0.8% | 0.0% (0-0%) | 76% | 6766 | 6200 | 1.09x |
| matlab/shower.fll | cold | adc12 | 44.9% | 16-63% | 58.3% | 2.4% | 44.9% (16-63%) | 76% | 5836 | 4267 | 1.37x |
| matlab/shower.fll | hot | adc12 | 44.5% | 16-63% | 58.3% | 0.8% | 44.5% (16-63%) | 76% | 5836 | 4267 | 1.37x |
| matlab/shower.fll | cold | adc12_noise | 7.8% | 3-13% | 9.7% | 2.0% | 7.8% (3-13%) | 76% | 8314 | 8300 | 1.00x |
| matlab/shower.fll | hot | adc12_noise | 7.4% | 3-11% | 9.7% | 0.3% | 7.4% (3-11%) | 76% | 8314 | 8300 | 1.00x |
| matlab/shower.fll | cold | adc10 | 55.2% | 32-72% | 71.9% | 2.4% | 55.2% (32-72%) | 76% | 5506 | 3630 | 1.52x |
| matlab/shower.fll | hot | adc10 | 54.9% | 32-72% | 71.9% | 0.9% | 54.9% (32-72%) | 76% | 5506 | 3630 | 1.52x |

12000 control ticks of 0.1 s per run. Eligible ticks: read from the rules the engine fired, with pyfuzzylite's firing threshold of 1e-05. Exact firing: the same loop with the threshold set to 0 (12000 ticks), overall share and range over set-point intervals.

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

Certificate cross-check against two engines: 0 disagreements in 21600 tick-design checks.

One control tick, median over timed subjects (microseconds; tick saving = share of the whole tick removed by the early exit):

| Design | Eligible (timed ticks) | Decode | Lean engine | Lean share of tick | Lean tick saving | pyfuzzylite | pyfuzzylite share of tick | pyfuzzylite tick saving |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 interior | 2.9% | 1130 | 9.9 | 0.9% | -0.1% | 5156 | 82.0% | 2.9% |
| 0.00 edge | 0.0% | 1130 | 9.7 | 0.8% | -0.0% | 5182 | 82.1% | 1.6% |
| 0.25 interior | 7.3% | 1130 | 9.7 | 0.9% | -0.1% | 4203 | 78.8% | 5.7% |
| 0.25 edge | 2.9% | 1130 | 8.9 | 0.8% | -0.0% | 4169 | 78.7% | 2.8% |
| 0.50 interior | 29.2% | 1130 | 11.8 | 1.0% | 0.1% | 3461 | 75.3% | 18.1% |
| 0.50 edge | 14.8% | 1130 | 8.3 | 0.7% | 0.0% | 3205 | 73.9% | 2.9% |
| 0.75 interior | 60.8% | 1130 | 11.5 | 1.0% | 0.5% | 2631 | 69.9% | 35.0% |
| 0.75 edge | 39.3% | 1130 | 7.2 | 0.6% | 0.1% | 2414 | 68.1% | 19.3% |

Timed subjects: [1, 4].

## W4. Cost model on a synthetic sweep

Engine: lean. Parts (us): plain_eligible_us 6.6, plain_ineligible_us 8.8, exit_eligible_us 3.1, exit_ineligible_us 9.1

| Eligible share p | Measured speed-up | Conditional model | Flat model |
| --- | --- | --- | --- |
| 0.0 | 0.96x | 0.96x | 1.00x |
| 0.1 | 1.00x | 1.01x | 1.07x |
| 0.2 | 1.05x | 1.05x | 1.14x |
| 0.3 | 1.11x | 1.11x | 1.23x |
| 0.4 | 1.16x | 1.18x | 1.32x |
| 0.5 | 1.24x | 1.26x | 1.42x |
| 0.6 | 1.33x | 1.35x | 1.54x |
| 0.7 | 1.44x | 1.48x | 1.67x |
| 0.8 | 1.61x | 1.63x | 1.82x |
| 0.9 | 1.79x | 1.84x | 1.99x |
| 1.0 | 2.12x | 2.12x | 2.17x |

Engine: pyfuzzylite. Parts (us): plain_eligible_us 2368.8, plain_ineligible_us 3636.2, exit_eligible_us 60.2, exit_ineligible_us 3620.6

| Eligible share p | Measured speed-up | Conditional model | Flat model |
| --- | --- | --- | --- |
| 0.0 | 0.99x | 1.00x | 1.00x |
| 0.1 | 1.07x | 1.08x | 1.11x |
| 0.2 | 1.13x | 1.16x | 1.24x |
| 0.3 | 1.21x | 1.28x | 1.42x |
| 0.4 | 1.46x | 1.42x | 1.65x |
| 0.5 | 1.69x | 1.63x | 1.96x |
| 0.6 | 1.99x | 1.94x | 2.42x |
| 0.7 | 2.45x | 2.44x | 3.17x |
| 0.8 | 3.37x | 3.40x | 4.58x |
| 0.9 | 5.37x | 6.00x | 8.32x |
| 1.0 | 40.33x | 39.36x | 40.79x |

## RoboDK API round trip

not run
