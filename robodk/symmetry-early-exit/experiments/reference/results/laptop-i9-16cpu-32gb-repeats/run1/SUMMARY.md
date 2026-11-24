# Symmetry early exit: run summary

## W1. Published controllers, uniform inputs

not run

## Early exit inside pyfuzzylite (uniform inputs)

not run

## scikit-fuzzy: share of compute() spent in defuzzification (shower)

| Universe points | compute() (us) | Defuzzification share | With exit (us) | Speed-up [95% interval] | Exits |
| --- | --- | --- | --- | --- | --- |
| 101 | 4314 | 10.9% | 4312 | 1.00x [0.99, 1.01] | 29.3% |
| 201 | 4714 | 13.7% | 4624 | 1.02x [0.98, 1.06] | 29.3% |
| 1001 | 6024 | 32.3% | 5546 | 1.09x [1.05, 1.11] | 29.3% |

## C microbenchmark

not run

## W2. Published controllers in closed loop

not run

## W3. BCI decoder output driving a fuzzy governor

not run

## W4. Cost model on a synthetic sweep

Engine: pyfuzzylite. Parts (us): plain_eligible_us 3612.4, plain_ineligible_us 5520.6, exit_eligible_us 80.9, exit_ineligible_us 5531.5

| Eligible share p | Measured speed-up | Conditional model | Flat model |
| --- | --- | --- | --- |
| 0.0 | 0.99x | 1.00x | 1.00x |
| 0.1 | 1.10x | 1.07x | 1.11x |
| 0.2 | 1.16x | 1.16x | 1.25x |
| 0.3 | 1.28x | 1.27x | 1.42x |
| 0.4 | 1.41x | 1.42x | 1.65x |
| 0.5 | 1.62x | 1.63x | 1.96x |
| 0.6 | 1.96x | 1.94x | 2.43x |
| 0.7 | 2.42x | 2.44x | 3.19x |
| 0.8 | 3.70x | 3.41x | 4.63x |
| 0.9 | 6.11x | 6.08x | 8.39x |
| 1.0 | 43.77x | 44.67x | 44.03x |

## RoboDK API round trip

not run
