# Deterministic private-space discovery for cubic IQP

The primary entry point accepts an ambient dimension and a squarefree Boolean ANF. The ANF is a set of integers, one bit per variable in each monomial; 0 represents the constant monomial. The signed plan supports exact amplitude, probability and sampling. The phase must pass the cubic-geometry and signed-Fourier checks described in REPORT.md.

Python 3.12 and NumPy 2.3.5 were used for the recorded experiments. Extract the entire ZIP into a writable directory so the original baseline can unpack its bundled backend on first import. Run the commands below inside the extracted iqp_private_space folder.

```sh
python -m pip install numpy
python check_cover.py
python check_extension.py
python check_phase_chart.py
python test_radical_decoder.py
python check_derivation_polynomial.py
python compare_plans.py
```

The final command rewrites comparison.csv with local wall times. The included CSV and logs are the measurements for the report. No network is needed after installing NumPy. The original geometry package's archived files are present under baseline/iqp_geometry with their original bytes. The SHA-256 digest of the previous source ZIP was f038fcdd0bc4f2986bc8d91ec9d6004fc6486277f3d53cc13f109248d32b9ea6.

## Complete example

```python
from random import Random
from contraction_cover import certified_private_space, deterministic_plan
from geometry import family

n, phase, _, _, _ = family([(0, 1), (1, 2)], seed=77)
space, modules, evidence = certified_private_space(n, phase)
plan = deterministic_plan(n, phase)
print("Private dimension", len(space))
print("Detection block sizes", [len(group) for group in modules])
print("Certificate", evidence["certificate"])
print("Signed amplitude at zero, numerator and power-of-two denominator exponent",
      plan.amplitude(0))
print("Probability at zero", plan.probability(0))
print("One exact sample", plan.sample(Random(123)))
```

The sample's randomness belongs to the physical output distribution. Discovery in both public calls is deterministic. They are separate examples, so this snippet deliberately computes discovery twice. Constructing only the plan suffices for sampling or amplitude queries.

## Interfaces and guarantees

| Entry point | Input | Output |
|---|---|---|
| contraction_cover.deterministic_plan | Dimension and ANF | Complete exact signed simulator or ValueError |
| contraction_cover.certified_private_space | Dimension and ANF | Independently certified private space, detection groups, evidence |
| contraction_cover.recover_from_tensor | Dense binary cubic tensor | Deterministic discovery on the hidden-pencil promise |
| contraction_cover.randomized_upper_bound | Dense tensor, local dimension lower bound, failure budget | Upper bound with a finite-sample confidence guarantee under the promise |
| verify_extension.verify_private_basis | Dimension, ANF, candidate private basis | Geometry certificate and recovered groups |
| phase_chart.SignedChartPlan | Dimension, ANF, candidate private basis | Geometry-checked signed plan |
| derivation_polynomial.private_space | Dense cubic tensor | Promised space by three levels of Lie brackets, plus diagnostics |
| radical_decoder.private_space | Dense cubic tensor | Promised space by at most two Jacobson-radical rounds, plus diagnostics |

Passing front_count=0 to the deterministic discovery or plan API starts directly with the universal algebraic probe family. The complete default can be expensive on unstructured inputs. To bound work, pass a finite iterable of seven-vector bases as planes. Exhaustion before the cubic stopping criterion raises ValueError. Individual raw upper bounds and algebraic decoder outputs are promise-algorithm results. certified_private_space and deterministic_plan validate their result before returning it.

## Research notes

REPORT.md contains the contraction-cover proof, probabilistic refinement, benchmark and focused literature comparison. GEOMETRIC_VERIFIER.md gives the group recovery algorithm and exact certificate. PHASE_CHART.md gives the Boolean coefficient identities and signed compiler bound. DERIVATION_IDENTITY.md and DERIVATION_RADICAL.md give two independent deterministic recovery proofs. The executable scripts are the complete source. The PDF is the typeset main report.
