# Fully scrambled cubic IQP benchmark

Cells report cold time, time for 1,000 samples from the prepared representation, and peak MiB. Guarded runs did not finish both stages. See METHOD.md for the exact definitions and limits.

## Hidden cases

| Qubits | Original | qsim | Aer MPS | Cotengra | MQT DDSIM | Exact Walsh |
|---:|---|---|---|---|---|---|
| 20 | 76.1 ms / 44.6 ms / 15.2 | 597.3 ms / 22.0 ms / 194.8 | Timeout | 17.912 s / 15.414 s / 79.7 | 8.003 s / 80.9 ms / 205.0 | 105.0 ms / 8.6 ms / 49.0 |
| 30 | 554.7 ms / 117.7 ms / 15.8 | Vector budget | Timeout | Tensor size guard | Timeout | Vector budget |
| 40 | 3.545 s / 418.3 ms / 17.9 | Vector budget | Timeout | Timeout | Timeout | Vector budget |
| 50 | 13.037 s / 970.8 ms / 20.7 | Vector budget | Timeout | Tensor size guard | Timeout | Vector budget |
| 75 | Timeout | Vector budget | Timeout | Timeout | Timeout | Vector budget |
| 100 | Timeout | Vector budget | Timeout | Timeout | Timeout | Vector budget |

## Random cases

| Qubits | Original | qsim | Aer MPS | Cotengra | MQT DDSIM | Exact Walsh |
|---:|---|---|---|---|---|---|
| 20 | Declined in 200.1 ms | 562.2 ms / 9.9 ms / 194.7 | Timeout | 6.022 s / 12.347 s / 77.6 | 23.741 s / 314.2 ms / 218.2 | 145.4 ms / 7.9 ms / 49.0 |
| 30 | Declined in 1.929 s | Vector budget | Timeout | Tensor size guard | Timeout | Vector budget |
| 40 | Declined in 9.494 s | Vector budget | Timeout | Tensor size guard | Timeout | Vector budget |
| 50 | Declined in 36.398 s | Vector budget | Timeout | Timeout | Timeout | Vector budget |
| 75 | Timeout | Vector budget | Timeout | Timeout | Timeout | Vector budget |
| 100 | Timeout | Vector budget | Timeout | Timeout | Timeout | Vector budget |

## 20-qubit timing repeats

Medians of three observations on the same input. Aer uses separate, extended timeout trials.

| Case | Backend | Cold | 1,000 draws | Peak MiB |
|---|---|---:|---:|---:|
| hidden20 | dd | 7.307 s | 70.1 ms | 202.3 |
| hidden20 | ours | 76.1 ms | 44.6 ms | 15.3 |
| hidden20 | qsim | 485.5 ms | 15.9 ms | 194.8 |
| hidden20 | tensor | 5.941 s | 6.057 s | 79.7 |
| hidden20 | walsh | 41.6 ms | 3.0 ms | 49.0 |
| random20 | dd | 8.578 s | 123.1 ms | 215.6 |
| random20 | ours | 162.0 ms | Declined | 15.3 |
| random20 | qsim | 486.8 ms | 8.4 ms | 194.7 |
| random20 | tensor | 6.022 s | 6.257 s | 78.4 |
| random20 | walsh | 55.9 ms | 4.2 ms | 49.0 |

## Accuracy

| Case | Method | Max abs. probability error | Max relative probability error | Max absolute parity-frequency error |
|---|---|---:|---:|---:|
| hidden20 | dd | 1.27e-21 | 1.33e-15 | 0.033 |
| hidden20 | ours | 0 | 0 | 0.032 |
| hidden20 | qsim | 6.82e-13 | 7.15e-07 | 0.033 |
| hidden20 | tensor | 0 | 0 | 0.033 |
| hidden20 | walsh | 0 | 0 | 0.026 |
| hidden30 | ours | 0 | 0 | 0.035 |
| hidden40 | ours | 0 | 0 | 0.028 |
| hidden50 | ours | 0 | 0 | 0.027 |
| random20 | dd | 2.03e-20 | 1.13e-14 | 0.022 |
| random20 | qsim | 7.11e-14 | 3.81e-06 | 0.022 |
| random20 | tensor | 0 | 0 | 0.022 |
| random20 | walsh | 0 | 0 | 0.025 |

Independent support checks are in results/support_checks.json. The full merge retains the status and stopped stage for each budget-limited run.
