# Unified exact simulator for PennyLane

Install the wheel to run PennyLane QNodes on the unified phase-sum simulator. Release 0.2.0 includes both the `unified.exact` device and the standalone `unified_qsim` Python API. The engine source matches release 0.1.0 byte for byte. The device lowers a tape into the same compiler and contracts the circuit for the measurement requested.

## Install and run

From the extracted source directory, in a virtual environment with Python 3.11 or later, run:

```sh
python -m pip install ./wheel/unified_qsim_research-0.2.0-py3-none-any.whl
python examples/pennylane_quickstart.py
```

For development, `python -m pip install -e .` installs the source instead. Installation registers the device with PennyLane. If the package is installed from a notebook whose kernel already imported PennyLane, restart the kernel to refresh device discovery. The release was exercised with CPython 3.12 and PennyLane 0.45.1. Dependencies constrain PennyLane to the 0.45 series.

## One circuit, two interfaces

```python
from fractions import Fraction
import numpy as np
import pennylane as qml
from unified_qsim import ExactReal

dev = qml.device("unified.exact", wires=["control", "target"], seed=17)

@qml.qnode(dev, diff_method=None)
def circuit():
    qml.Hadamard("control")
    qml.T("control")
    qml.Hadamard("control")
    qml.CNOT(wires=["control", "target"])
    return qml.probs(wires=["control", "target"])

p = circuit()
assert np.allclose(p, [(2 + np.sqrt(2)) / 4, 0, 0, (2 - np.sqrt(2)) / 4])
print("PennyLane probabilities", p)

tape = qml.workflow.construct_tape(circuit)()
plan = dev.compile_exact(tape)
assert plan.probability(0) == ExactReal(Fraction(1, 2), Fraction(1, 4))
print("Exact probability of 00", plan.probability(0))
```

A QNode returns ordinary numerical values in PennyLane wire order. The first listed wire is the most significant bit of a returned probability array or bit string. In the exact API, integer bit position `j` is `plan.wire_order[j]`. With the two labels above, native outcome `1` means control = 1 and target = 0. A partial event can be queried without bit packing, for example `plan.event_probability({plan.wire_order.index("target"): 1})`. A compiled plan supports repeated queries and shares its contraction cache.

## Supported circuits and measurements

| Area | Interface |
|---|---|
| Initialization | All-zero input, or one concrete `qml.BasisState` on specified wires as the first operation |
| Gates | I, X, Y, Z, H, S, T, SX, CNOT, CZ, Toffoli, CCZ, SWAP and supported adjoints |
| Controls | Controlled X and Z with multiple controls, including negative controls |
| Analytic results | Statevectors, computational-basis probabilities on requested ordered wires, Pauli-word expectations and variances, computational-basis projector expectations and variances |
| Finite shots | Samples, counts, empirical computational-basis probabilities, and estimates for supported observables. Use `qml.set_shots` for per-QNode shot counts or shot vectors. An integer device seed reproduces the stream when constructing a fresh device. |
| Exact results | `dev.compile_exact(tape)` yields a reusable plan with cyclotomic amplitudes and probabilities in Q(√2) |
| Unsupported in this release | Arbitrary-angle rotations, general state preparation, noisy channels, mid-circuit measurements, general Hermitian observables, parameter broadcasting and gradient-based execution |

Use a native discrete operation such as `qml.T` when its exact matrix is intended. The adapter checks operator classes. Approximate equality of a supplied angle to a special value does not trigger a rewrite. General templates require explicit expansion into supported gates before execution.

For an individual output bit string of a wide circuit, return `qml.expval(qml.Projector(bits, wires=wires))`. The device treats this as one event. A request for the complete state or a probability array on k wires materializes 2^k entries. The default output cap is 65,536 entries. Pass `simulator_config` as a mapping or a `SimulatorConfig` instance when creating the device to change engine limits, for example `simulator_config={"max_output_entries": 4096, "max_nodes": 50000}`. Budget exhaustion raises `BudgetExceeded`. The simulator's runtime depends on the residual phase sum after its exact reductions. A compact requested result can still be expensive.

## Reproduce the checks

Run these commands from the extracted project directory:

```sh
python -m unittest discover -s tests -v
python benchmarks/replay_release.py
python benchmarks/port_benchmark.py
```

The regression suite exercises the native engine and the PennyLane frontend. The public-device tests compare selected small circuits against PennyLane's statevector simulator, including complex amplitudes and wire order. The release replay runs all 11 frozen circuits from the prior release as QNodes and compares their selected probabilities to the archived native values. This checks continuity across the port. Benchmark and verification outputs are in `port_results/`.

The prior source release, its original artifacts and checksums are in `provenance/`. The historical `CORE_README.md` describes that archive. The new device follows PennyLane's standard plugin interface. This release adds circuit lowering, measurement handling, integration checks and packaging. The mathematical simulation algorithm was already in the native release.

PennyLane device API documentation: <https://docs.pennylane.ai/en/stable/code/api/pennylane.devices.Device.html>
