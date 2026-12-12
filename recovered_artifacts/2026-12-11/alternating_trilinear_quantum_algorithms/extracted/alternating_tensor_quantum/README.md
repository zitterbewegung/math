# Alternating trilinear tensor quantum algorithms

This package contains complete algorithm implementations, proofs, primary-source comparisons, reproducible checks, and recorded results.

Start with **RESEARCH_REPORT.md** for the mathematical statements and their access models. The algorithms return classical algebraic outputs: a radical basis, a minimum-dimensional exact tensor representation, or an isotropic subspace.

## Run the verification

Tested with Python 3.12.16. The core reconstruction suite requires only Python's standard library. The planted-space state-vector suite also requires NumPy; the recorded run used 2.3.5.

From this directory:

```bash
python verify_algorithms.py
python -m pip install -r requirements.txt
python verify_rank_gap.py
```

The runners write their own JSON and text logs beside the scripts. Random seeds are fixed and recorded. Execution time varies by machine. These are classical simulations of quantum operations, not quantum processor experiments or classical-versus-quantum runtime benchmarks.

## Complete minimal example

The following complete program constructs an eight-dimensional input with hidden active coordinates, then recovers its minimum-dimensional representation without supplying those coordinates or their dimension to the algorithm:

```python
from dataclasses import asdict
import random

from tensor_algorithms import (
    AlternatingTrilinearTensor,
    CoherentValueOracle,
    gf2_rank,
    recover_active_core_adaptive,
)


def main() -> None:
    # Input construction only: a nondegenerate three-dimensional volume form.
    core = AlternatingTrilinearTensor(3, ((0, 1, 2),))
    hidden_rows = (0b00101101, 0b11001010, 0b01010101)
    assert gf2_rank(hidden_rows, 8) == 3
    tensor = core.pullback(hidden_rows, input_dimension=8)

    # Recovery receives only coherent scalar evaluation access and n.
    oracle = CoherentValueOracle(tensor.n, tensor.evaluate)
    result = recover_active_core_adaptive(
        oracle, random.Random(20261210), delta=1e-4
    )

    # This exhaustive small-instance check is verification outside the algorithm.
    assert result.materialize() == tensor
    print("Recovered active dimension:", result.radical.recovered_active_dimension)
    print("Coordinate rows as integer bit masks:", result.coordinate_rows)
    print("Core nonzero triples:", result.core.nonzero_triples)
    print("Query and simulation counts:", asdict(oracle.counts()))


if __name__ == "__main__":
    main()
```

Bit i of an integer vector is coordinate i. Core and tensor coefficients are stored only for strictly increasing triples. Evaluation expands the six permutations required by an alternating form over F_2.

## Files and interfaces

| File | Purpose |
|---|---|
| tensor_algorithms.py | Binary field arithmetic, alternating tensors, actual integer Walsh simulation, radical recovery, minimal-core learning, constructive isotropic spaces |
| verify_algorithms.py | Independent finite-field and determinant checks, hidden invertible-coordinate tests, full coefficient reconstruction, query accounting |
| verification_results.json / verification_results.log | Complete recorded reconstruction results and traces |
| rank_gap_recovery.py | Explicit contraction-rank predicate, dense Grover and Hadamard simulation, adaptive hidden isotropic-space recovery |
| verify_rank_gap.py | Independent dense rank checks, full tiny-instance promise checks, state identities, repeated recovery, counterexamples |
| rank_gap_results.json / rank_gap_results.log | Full planted-space records, inputs, hidden coordinate changes and measurements |
| RESEARCH_REPORT.md | Definitions, algorithms, correctness proofs, query lower bounds, resource accounting and prior-art comparison |
| VALIDATION_SUMMARY.json | Compact combined evidence from the two suites |
| requirements.txt | NumPy version used for the planted-space simulator |
| SHA256SUMS.txt | Hashes of the packaged deliverables |

Main no-hint interface:

```python
recover_active_core_adaptive(oracle, rng, delta=1/3)
```

This returns a bounded-error exact reconstruction: with probability at least 1-delta, the returned classical C and core satisfy T(x,y,z)=core(Cx,Cy,Cz) for every triple. Its default cumulative stopping rule discovers k and uses O(k^2+log(1/delta)) logical quantum queries. The algorithm does not certify its own success on every run.

The separate exact-dimension interface is:

```python
recover_active_core_known_dimension(oracle, active_dimension, rng, delta=1/3)
```

Here active_dimension must equal the true value. Under that promise the output is correct or explicitly reports failure. An upper bound is insufficient for this particular stopping certificate.

For explicit planted-space inputs:

```python
recover_rank_gap(tensor, codimension, seed=0, oracle_budget=10000)
```

This interface is in rank_gap_recovery.py and uses its ExplicitAlternatingTensor class. It assumes that the entire rank-threshold locus is exactly the sought codimension-r isotropic space. An isotropic output certificate alone does not verify that promise.

## What the evidence establishes

The proof gives the asymptotic oracle bounds. The tests check implementation identities and complete outputs on finite inputs. Their logical quantum-query counters are separate from the exponential classical work needed to simulate superpositions. The simulator never supplies its hidden basis to the recovery function.

The rank-gap fixtures are structured exact-promise tensors with hidden invertible coordinate changes; they are not empirical evidence for the random-instance theorem. The report separately proves the relevant random planted guarantee. No unrestricted maximum-isotropic algorithm, polynomial-time general tensor-equivalence algorithm, hardware speedup, or historical-priority claim is made.

The core reconstruction and planted-space modules intentionally have separate tensor/rank implementations, allowing independent cross-checks instead of making every validation depend on one shared implementation.
