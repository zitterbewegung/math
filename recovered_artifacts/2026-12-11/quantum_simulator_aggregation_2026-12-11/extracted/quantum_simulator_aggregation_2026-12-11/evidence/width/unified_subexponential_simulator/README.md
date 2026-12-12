# Unified exact simulator 0.3.0

This research release adds a width-based contraction and automatic removal of a dense periodic Hamming-weight phase. It includes a matching exact computational-basis marginal for IQP circuits. The existing default strategy and PennyLane device name are retained. Set `enable_width_reduction=True` for one-weight discovery and ordinary width contraction. Add `enable_colour_reduction=True` to discover a hidden two-class cubic pattern. Both strategies share the width contractor. Install from this directory with Python 3.11+ and the included wheel:

```bash
python -m pip install ./wheel/unified_qsim_research-0.3.0-py3-none-any.whl
python examples/weight_query.py
```

Installing a source checkout with `python -m pip install .` is also supported. For a notebook with an older plugin already loaded, restart the kernel after upgrading.

```python
from itertools import combinations
import pennylane as qml

dev = qml.device("unified.exact", wires=6, seed=17,
                 simulator_config={"enable_width_reduction": True})

@qml.qnode(dev, diff_method=None)
def circuit():
    for wire in range(6):
        qml.Hadamard(wire)
    for triple in combinations(range(6), 3):
        if triple not in ((0, 1, 2), (3, 4, 5)):
            qml.CCZ(wires=triple)
    qml.CZ(wires=[2, 3])
    for wire in range(6):
        qml.Hadamard(wire)
    return qml.expval(qml.Projector([0]*6, wires=range(6))), qml.probs(wires=[1, 3])

print(circuit())
plan = dev.compile_exact(qml.workflow.construct_tape(circuit)())
print(plan.amplitude(0).to_dict(), plan.probability(0).to_dict())
print(plan.sample(1, seed=17))
```

- `RESEARCH.md` gives the proofs, output contracts, intrinsic parameter, scope and a counterexample. `research/PRIOR_ART.md` compares the contribution to prior algorithms and theorem statements.
- `results/` holds exact comparisons, timing data, regression logs and the test environment. The standalone PDF summarizes the outcome. The benchmark uses a separate integer dynamic program to check the signed amplitudes.
- `docs/PORT_V020.md` and `docs/CORE_CORRECTNESS.md` document the pre-existing gate, measurement, and exact-arithmetic conventions. The v0.2.0 README is historical.
- Costs include actual order planning. The width options bound candidate table generation. When a candidate declines, the general phase-sum engine remains available within its configured resource limits. Opt-in execution can be slower on an already easy circuit.

Reproduce from the extracted directory after installation:

```bash
python -m unittest discover -s tests -v
python experiments/grid_experiment.py
python experiments/random_controls.py
python experiments/replay_controls.py
python experiments/width_ablation.py
python experiments/verify_sample.py
python experiments/hidden_benchmark.py
python experiments/verify_hidden_events.py
```
