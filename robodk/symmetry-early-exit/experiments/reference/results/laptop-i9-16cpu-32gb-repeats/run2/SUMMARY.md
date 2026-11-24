# Symmetry early exit: run summary

## W1. Published controllers, uniform inputs

not run

## Early exit inside pyfuzzylite (uniform inputs)

not run

## scikit-fuzzy: share of compute() spent in defuzzification (shower)

| Universe points | compute() (us) | Defuzzification share | With exit (us) | Speed-up [95% interval] | Exits |
| --- | --- | --- | --- | --- | --- |
| 101 | 4547 | 10.7% | 4473 | 1.02x [0.99, 1.06] | 29.3% |
| 201 | 4744 | 13.8% | 4587 | 1.03x [1.03, 1.06] | 29.3% |
| 1001 | 5973 | 32.5% | 5448 | 1.10x [1.08, 1.12] | 29.3% |

## C microbenchmark

not run

## W2. Published controllers in closed loop

not run

## W3. BCI decoder output driving a fuzzy governor

not run

## W4. Cost model on a synthetic sweep

Engine: pyfuzzylite. Parts (us): plain_eligible_us 3685.6, plain_ineligible_us 5543.4, exit_eligible_us 82.8, exit_ineligible_us 5552.3

| Eligible share p | Measured speed-up | Conditional model | Flat model |
| --- | --- | --- | --- |
| 0.0 | 1.01x | 1.00x | 1.00x |
| 0.1 | 1.07x | 1.07x | 1.11x |
| 0.2 | 1.16x | 1.16x | 1.24x |
| 0.3 | 1.25x | 1.27x | 1.42x |
| 0.4 | 1.50x | 1.43x | 1.65x |
| 0.5 | 1.63x | 1.64x | 1.96x |
| 0.6 | 1.88x | 1.95x | 2.43x |
| 0.7 | 2.50x | 2.46x | 3.18x |
| 0.8 | 3.52x | 3.45x | 4.60x |
| 0.9 | 6.36x | 6.15x | 8.36x |
| 1.0 | 43.52x | 44.53x | 43.91x |

## RoboDK API round trip

not run
