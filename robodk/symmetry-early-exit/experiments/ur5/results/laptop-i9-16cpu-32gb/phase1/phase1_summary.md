# UR5 Phase 1: exit rates

Started 2026-11-23 18:55:47 -0300, finished 2026-11-23 20:32:19 -0300. Protocol: `experiments/ur5/PROTOCOL.md`.

The exit condition does not depend on the output layout, so each rate holds for both the Passino and the interior layout.

## Required checks: passed

| Design | rows | exits | disagreements NumPy / pyfuzzylite | largest gap at 240/241 samples (share of range) | largest gap at 200 samples (units / steps) |
|---|---|---|---|---|---|
| 0.0/passino | 40800 | 1979 | 0 / 0 | 5.3e-16 | 0.0012 / 0.004 |
| 0.25/passino | 40800 | 8632 | 0 / 0 | 4.1e-16 | 0.0012 / 0.004 |
| 0.5/passino | 40800 | 17935 | 0 / 0 | 5.9e-16 | 0.0012 / 0.004 |
| 0.75/passino | 40800 | 28702 | 0 / 0 | 5.3e-16 | 0.0012 / 0.004 |
| 0.0/interior | 40800 | 1979 | 0 / 0 | 3.0e-16 | 0.0026 / 0.009 |
| 0.25/interior | 40800 | 8632 | 0 / 0 | 2.4e-16 | 0.0026 / 0.009 |
| 0.5/interior | 40800 | 17935 | 0 / 0 | 3.0e-16 | 0.0026 / 0.009 |
| 0.75/interior | 40800 | 28702 | 0 / 0 | 3.0e-16 | 0.0026 / 0.009 |

## Primary: HalfSpeed_payload1.6lb tests 2 and 3, gains from test 1 (P99)

| Joint | moving | core 0.0 | core 0.25 | core 0.5 | core 0.75 |
|---|---|---|---|---|---|
| J1 | yes | 0.6% | 22.2% | 46.9% | 72.4% |
| J2 | yes | 0.5% | 19.9% | 42.6% | 71.1% |
| J3 | yes | 0.5% | 15.8% | 41.6% | 70.7% |
| J4 | yes | 1.4% | 16.0% | 38.8% | 66.5% |
| J5 | yes | 3.6% | 17.6% | 40.1% | 64.5% |
| J6 | static | 5.2% | 18.9% | 41.0% | 67.0% |
| median over moving joints | | 0.6% | 17.6% | 41.6% | 70.7% |

### Sensitivity: gains from P95

| Joint | moving | core 0.0 | core 0.25 | core 0.5 | core 0.75 |
|---|---|---|---|---|---|
| J1 | yes | 3.4% | 18.9% | 40.5% | 67.8% |
| J2 | yes | 2.9% | 18.3% | 40.5% | 68.0% |
| J3 | yes | 3.5% | 17.5% | 38.5% | 65.8% |
| J4 | yes | 5.6% | 18.0% | 37.6% | 66.5% |
| J5 | yes | 8.3% | 24.1% | 44.5% | 70.1% |
| J6 | static | 9.5% | 20.5% | 38.9% | 69.2% |
| median over moving joints | | 3.5% | 18.3% | 40.5% | 67.8% |

### Sensitivity: gains from P99.9

| Joint | moving | core 0.0 | core 0.25 | core 0.5 | core 0.75 |
|---|---|---|---|---|---|
| J1 | yes | 0.1% | 31.4% | 61.4% | 82.3% |
| J2 | yes | 0.1% | 22.7% | 50.5% | 76.4% |
| J3 | yes | 0.0% | 22.1% | 49.8% | 76.7% |
| J4 | yes | 0.3% | 18.4% | 43.8% | 71.7% |
| J5 | yes | 1.8% | 21.1% | 45.3% | 71.3% |
| J6 | static | 3.7% | 11.7% | 43.2% | 58.5% |
| median over moving joints | | 0.1% | 22.1% | 49.8% | 76.4% |

### Context per joint (primary test rows, P99 gains)

| Joint | rows | clipped | abs error n: P5 / P50 / P95 | abs change n: P5 / P50 / P95 |
|---|---|---|---|---|
| J1 | 17881 | 1.5% | 0.004 / 0.101 / 0.547 | 0.000 / 0.087 / 0.577 |
| J2 | 17881 | 1.6% | 0.009 / 0.118 / 0.667 | 0.000 / 0.095 / 0.647 |
| J3 | 17881 | 1.6% | 0.010 / 0.138 / 0.567 | 0.000 / 0.069 / 0.630 |
| J4 | 17881 | 2.0% | 0.017 / 0.165 / 0.625 | 0.000 / 0.085 / 0.686 |
| J5 | 17881 | 2.5% | 0.017 / 0.194 / 0.702 | 0.000 / 0.024 / 0.732 |
| J6 | 17881 | 2.3% | 0.006 / 0.303 / 0.835 | 0.000 / 0.076 / 0.513 |

## Secondary A: calibration gains on every other recording (median over moving joints)

| Recording | core 0.0 | core 0.25 | core 0.5 | core 0.75 |
|---|---|---|---|---|
| FullSpeed_payload1.6lb_1 | 5.3% | 22.2% | 44.8% | 72.4% |
| FullSpeed_payload1.6lb_2 | 5.2% | 26.1% | 49.2% | 75.2% |
| FullSpeed_payload1.6lb_3 | 5.4% | 22.2% | 45.1% | 72.0% |
| HalfSpeed_payload4.5lb_1 | 1.2% | 17.4% | 40.4% | 69.8% |
| HalfSpeed_payload4.5lb_2 | 1.3% | 17.4% | 41.1% | 69.1% |
| HalfSpeed_payload4.5lb_3 | 1.2% | 18.1% | 41.0% | 69.3% |
| FullSpeed_payload4.5lb_1 | 5.1% | 24.4% | 46.7% | 71.5% |
| FullSpeed_payload4.5lb_2 | 6.0% | 23.4% | 48.8% | 72.3% |
| FullSpeed_payload4.5lb_3 | 5.7% | 25.0% | 46.7% | 73.5% |
| coldStart_HalfSpeed_payload4.5lb_1 | 1.5% | 17.1% | 39.8% | 68.1% |
| coldStart_HalfSpeed_payload4.5lb_2 | 0.7% | 18.7% | 41.7% | 68.2% |
| coldStart_HalfSpeed_payload4.5lb_3 | 1.0% | 18.1% | 42.5% | 69.4% |
| coldStart_FullSpeed_payload4.5lb_1 | 5.2% | 23.1% | 47.7% | 73.7% |
| coldStart_FullSpeed_payload4.5lb_2 | 5.1% | 22.3% | 46.7% | 71.5% |
| coldStart_FullSpeed_payload4.5lb_3 | 4.4% | 23.7% | 47.3% | 72.3% |

## Secondary B: gains from test 1 of each condition, tests 2 and 3 (median over moving joints)

| Condition | core 0.0 | core 0.25 | core 0.5 | core 0.75 |
|---|---|---|---|---|
| HalfSpeed_payload1.6lb | 0.6% | 17.6% | 41.6% | 70.7% |
| FullSpeed_payload1.6lb | 1.0% | 29.1% | 58.4% | 80.5% |
| HalfSpeed_payload4.5lb | 1.0% | 17.8% | 43.2% | 70.4% |
| FullSpeed_payload4.5lb | 1.4% | 27.1% | 56.3% | 79.5% |
| coldStart_HalfSpeed_payload4.5lb | 0.6% | 19.1% | 42.2% | 70.1% |
| coldStart_FullSpeed_payload4.5lb | 0.8% | 26.2% | 51.7% | 76.9% |

## Recordings

| Recording | rows | header lines | dropped rows | position unit | static joints |
|---|---|---|---|---|---|
| HalfSpeed_payload1.6lb_1 | 7906 | 0 | 0 | deg | J6 |
| HalfSpeed_payload1.6lb_2 | 7441 | 0 | 0 | deg | J6 |
| HalfSpeed_payload1.6lb_3 | 10440 | 0 | 0 | deg | J6 |
| FullSpeed_payload1.6lb_1 | 8663 | 0 | 0 | deg | J6 |
| FullSpeed_payload1.6lb_2 | 6793 | 0 | 0 | deg | J6 |
| FullSpeed_payload1.6lb_3 | 6980 | 0 | 0 | deg | J6 |
| HalfSpeed_payload4.5lb_1 | 10186 | 0 | 0 | deg | J6 |
| HalfSpeed_payload4.5lb_2 | 9893 | 0 | 0 | deg | J6 |
| HalfSpeed_payload4.5lb_3 | 9884 | 0 | 0 | deg | J6 |
| FullSpeed_payload4.5lb_1 | 6933 | 0 | 0 | deg | J6 |
| FullSpeed_payload4.5lb_2 | 6487 | 0 | 0 | deg | J6 |
| FullSpeed_payload4.5lb_3 | 8354 | 0 | 0 | deg | J6 |
| coldStart_HalfSpeed_payload4.5lb_1 | 10322 | 0 | 0 | deg | J6 |
| coldStart_HalfSpeed_payload4.5lb_2 | 10359 | 0 | 0 | deg | J6 |
| coldStart_HalfSpeed_payload4.5lb_3 | 10277 | 0 | 0 | deg | J6 |
| coldStart_FullSpeed_payload4.5lb_1 | 7010 | 0 | 0 | deg | J6 |
| coldStart_FullSpeed_payload4.5lb_2 | 6931 | 0 | 0 | deg | J6 |
| coldStart_FullSpeed_payload4.5lb_3 | 8799 | 0 | 0 | deg | J6 |
