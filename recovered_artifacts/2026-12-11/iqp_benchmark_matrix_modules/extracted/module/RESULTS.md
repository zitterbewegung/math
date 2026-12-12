# Matrix-module timing results

Cells give cold seconds, warm seconds for 1,000 draws, and peak MiB.
The main report describes budgets and verification.

| Circuit | Module plan | qsim | Aer MPS | Cotengra | MQT DDSIM | Integer Walsh |
|---|---|---|---|---|---|---|
| hidden10 | 0.014409 / 0.034882 / 15.2 | Not run | Not run | Not run | Not run | Not run |
| hidden19 | 0.058597 / 0.042993 / 15.3 | 0.19048 / 0.010787 / 180.5 | timeout | 7.894 / 9.391 / 55.6 | 3.6609 / 0.067929 / 147.4 | 0.046578 / 0.0046813 / 36.1 |
| hidden28 | 0.066862 / 0.069023 / 15.4 | dense state budget | timeout | tensor size guard | timeout | Not run |
| hidden37 | 0.25468 / 0.1959 / 15.5 | dense state budget | timeout | tensor size guard | timeout | Not run |
| hidden55 | 0.33598 / 0.26724 / 16.5 | Not run | Not run | Not run | Not run | Not run |
| hidden82 | 1.856 / 1.3361 / 19.0 | Not run | Not run | Not run | Not run | Not run |
| hidden118 | 4.371 / 1.5144 / 28.1 | Not run | Not run | Not run | Not run | Not run |
| hidden172 | 9.0231 / 2.8506 / 53.2 | Not run | Not run | Not run | Not run | Not run |
| random19 | Declined in 0.0952 s | 0.1753 / 0.006484 / 180.5 | timeout | 4.5148 / 4.3459 / 56.1 | 3.9781 / 0.048185 / 183.1 | 0.051947 / 0.0068882 / 35.9 |
| random37 | Declined in 0.351 s | Not run | Not run | Not run | Not run | Not run |

Independent support check passed for 16,000 observed samples.
See the per-backend JSONL records for scalar accuracy and intermediate timings.
