# Symmetry early exit: run summary

## W1. Published controllers, uniform inputs

not run

## Early exit inside pyfuzzylite (uniform inputs)

not run

## scikit-fuzzy: share of compute() spent in defuzzification (shower)

| Universe points | compute() (us) | Defuzzification share | With exit (us) | Speed-up [95% interval] | Exits |
| --- | --- | --- | --- | --- | --- |
| 101 | 4462 | 11.1% | 4466 | 1.00x [0.98, 1.03] | 29.3% |
| 201 | 4765 | 13.8% | 4565 | 1.04x [1.03, 1.08] | 29.3% |
| 1001 | 6045 | 32.4% | 5559 | 1.09x [1.07, 1.11] | 29.3% |

## C microbenchmark

not run

## W2. Published controllers in closed loop

not run

## W3. BCI decoder output driving a fuzzy governor

not run

## W4. Cost model on a synthetic sweep

Engine: pyfuzzylite. Parts (us): plain_eligible_us 3479.9, plain_ineligible_us 5475.1, exit_eligible_us 80.1, exit_ineligible_us 5442.9

| Eligible share p | Measured speed-up | Conditional model | Flat model |
| --- | --- | --- | --- |
| 0.0 | 1.01x | 1.01x | 1.00x |
| 0.1 | 1.09x | 1.08x | 1.11x |
| 0.2 | 1.18x | 1.16x | 1.25x |
| 0.3 | 1.23x | 1.27x | 1.42x |
| 0.4 | 1.42x | 1.42x | 1.65x |
| 0.5 | 1.64x | 1.62x | 1.96x |
| 0.6 | 1.97x | 1.92x | 2.43x |
| 0.7 | 2.56x | 2.41x | 3.19x |
| 0.8 | 3.64x | 3.37x | 4.62x |
| 0.9 | 6.25x | 5.97x | 8.40x |
| 1.0 | 45.23x | 43.43x | 43.69x |

## RoboDK API round trip

not run
