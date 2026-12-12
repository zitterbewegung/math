# Fresh non-IQP benchmark results

Family rows measure one selected output, with median wall-clock time over three runs. See the main report for access assumptions and accuracy.

| Circuit family | Wires | Output | Specialized CPU ms | Dense reference CPU ms | Absolute error |
|---|---:|---|---:|---:|---:|
| Grover | 10 | one output probability | 0.002222 | 0.10404 | 2.22e-16 |
| Grover | 16 | one output probability | 0.000696 | 7.8325 | 0 |
| Simon | 12 | one input-register output probability | 0.002612 | 0.12936 | 2.78e-17 |
| Simon | 16 | one input-register output probability | 0.002096 | 1.4834 | 1.04e-17 |
| QFT | 10 | one output probability | 0.013466 | 0.15923 | 1.89e-15 |
| QFT | 16 | one output probability | 0.017716 | 5.0361 | 2.55e-15 |
| Phase estimation | 11 | one control-register probability | 0.005865 | 0.21411 | 2.22e-16 |
| Phase estimation | 16 | one control-register probability | 0.003495 | 2.6197 | 2.22e-16 |
| Shor order finding | 15 | one control-register probability | 0.007308 | 0.42304 | 2.78e-17 |
| Shor order finding | 18 | one control-register probability | 0.003573 | 5.6371 | 8.47e-22 |
| QAOA | 12 | mean cut indicator of edge (0,1) | 0.11095 | 1.8556 | 6.66e-16 |
| QAOA | 18 | mean cut indicator of edge (0,1) | 0.22401 | 453.64 | 8.88e-16 |
| QAOA range-two | 16 | mean cut indicator of edge (0,1) | 0.35145 | 31.936 | 3.33e-16 |
| QAOA range-two | 18 | mean cut indicator of edge (0,1) | 4.9201 | 303.85 | 6.66e-16 |
| Hamiltonian dynamics | 11 | signed complex transition amplitude | 0.62878 | 4.5231 | 1.14e-16 |
| Hamiltonian dynamics | 16 | signed complex transition amplitude | 1.3898 | 104.64 | 6.21e-17 |

## Interleaved Clifford+CCZ with an independent GHZ register

| Wires | Gates | Backend | Cold probability ms | 1,000 warm draws s |
|---:|---:|---|---:|---:|
| 18 | 62 | dynamic | 7.9022 | 1.8333 |
| 18 | 62 | aer_mps | 4.2739 | 0.082566 |
| 18 | 62 | qsim | 11.57 | 0.0029369 |
| 128 | 172 | dynamic | 13.236 | 9.6768 |
| 128 | 172 | aer_mps | 22.983 | 1.3165 |

The exact joint probability is 975/8192. All 15,000 tested draws were on the exact support. qsim was run only at 18 wires. The static certificate declined both circuits.

## Exact ideal order-finding draw

The public instance used modulus 21, base 2, and 10 counting bits. The classical search found order 6. Preparation plus the first exact draw took 0.074 ms. 1,000 additional exact counting-register draws took 86.5 ms.
