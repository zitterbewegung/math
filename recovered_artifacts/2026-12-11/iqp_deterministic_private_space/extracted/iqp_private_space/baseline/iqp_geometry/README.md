# Contraction-kernel consensus IQP research prototype

Extract the archive, enter `iqp_geometry`, and install NumPy for the independent test harness. The immutable prior ZIP is automatically extracted on first import. The new source uses exact Python integer arithmetic; no external simulator is required.

```sh
python -m pip install numpy
python verify_geometry.py
python large_audit.py
```

The first command runs controlled old/new benchmarks and independent checks; the second adds exact large-instance comparisons. The benchmark script rewrites `benchmark.csv` with your local timings. The default practical schedules are bounded and verified; `certified=True` appends a much larger worst-case randomized schedule. It is not recommended for routine use. A failure raises `ValueError`; it never returns an uncertified approximate result.

Complete usage example:

```python
from random import Random
from geometry import GeometryPlan, recover_private_space, family

n, f, _, _, _ = family([(0, 1), (1, 2), (2, 3)], seed=77)
W, certificate = recover_private_space(n, f, seed=42)
plan = GeometryPlan(n, f, seed=42)
print('private dimension:', len(W))
print('certificate:', certificate)
print('preparation:', plan.metadata)
print('amplitude numerator and denominator exponent:', plan.amplitude(0))
print('probability:', plan.probability(0))
print('sample:', plan.sample(Random(123)))
```

`geometry.py`: kernel consensus, theoretical schedule, dual completion, separate canonical recovery API, simulator wrapper.
`fast_basis.py`: packed exact basis transformation, module splitting, canonical certificate, signed-dual verification.
`verify_geometry.py`, `large_audit.py`: exact independent checks and timings.
`REPORT.md`: proof, scope, limitations, prior-art comparison.
`prior_iqp_full_fibre_research.zip`: previous package, preserved byte for byte.

No repository was changed. The current prototype is not a general-purpose IQP simulator or a PennyLane replacement.
