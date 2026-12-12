# Generalized IQP sampling with PennyLane tensor reconstruction

This package combines the existing normal-form IQP sampler with the earlier
PennyLane tensor reconstruction. It samples the full public output of an ideal
terminal Boolean-phase circuit H D_f H on input zero. It is not a replacement
for a coherent internal unitary, a noisy sampler, or a generic recognizer.

## Run

```bash
python -m pip install "pennylane==0.45.1"
python demo.py --shots 32
python demo.py --private-only --shots 32
python -m unittest -v
```

If the existing `unified-qsim-research` PennyLane port is installed, also run
`python demo.py --backend unified --shots 32`. This uses its existing
`UnifiedDevice` for residual gates. The optional backend does not install or
alter the unified plugin and does not intercept arbitrary QNodes. Tensor
discovery continues to use the earlier PennyLane contraction circuits.

The test suite skips the optional backend test if the prior port is absent.

## Complete usage example

```python
from demo import example
from pennylane_iqp_sampler import GeneralIQP, HybridIQPSampler, PennyLaneIQP


def main():
    # example() supplies a public ANF and an untrusted shape/inverse certificate.
    plan = GeneralIQP.compile(**example())
    runner = PennyLaneIQP(seed=11)
    sampler = HybridIQPSampler(plan, runner=runner, seed=123, reduce_active=True)
    print(sampler.sample(32))
    print("sampling wires:", runner.peak_sampling_wires)
    print("discovery wires:", sampler.peak_discovery_wires)


if __name__ == "__main__":
    main()
```

## Input contract

`GeneralIQP.compile` takes a `BoolPoly` public source plus
`r, m, h, ell, matrix, inverse, basis_rows`.

- Bit i of an integer is wire i. A monomial mask marks all participating
  variables. A mask of zero is the constant 1. The ring is binary ANF with
  idempotent variables.
- Hidden-coordinate order is (c, a, b), of sizes (r, m, m). `h` uses (c, b),
  and all entries in `ell`, `matrix` and `inverse` use c alone.
- `basis_rows` is the binary row representation of P in x=P(c,a,b). Omit it
  when the public coordinates already use the normal order.
- The compiler checks P is invertible, both matrix-inverse products are
  identities as Boolean polynomials, and the entire transformed public
  polynomial equals the supplied normal form. An invalid certificate raises.
  The matrix may be nontriangular. The inverse must be supplied as ANF.

## Why the sampler is exact

For the normal form

```text
f(P(c,a,b)) = h(c,b) + a^T(ell(c) + M(c)b),
```

summing over a in the Walsh transform imposes
`b = M(c)^(-1)(u + ell(c))`. For each uniform private output pair (u,v),
the residual phase is `G(c) = h(c,b) + v^T b`. The joint probability in
normal output coordinates is `2^(-2m) p_G(w)`. The final remapping is
`y = P^(-T)(w,u,v)`.

On request, the residual's cubic coefficients are used as an alternating
tensor oracle. The learner proposes C. Because that tensor does not encode
all of G, we separately check the entire polynomial identity
`G(c) = q(Cc) + s dot c + beta`. If it holds, sample q and replace the output
w by `C^T w + s`. The constant beta does not change probabilities. If the
check fails or G is above cubic degree, the runner executes the original G,
retaining its distribution. The cached cubic coordinate proposal does not
skip this check for another phase that has the same cubic terms.

A bad or prematurely stopped coordinate proposal can therefore cost a
reduction opportunity, but cannot silently change the target distribution.
The original emitter uses clean ancillas for phase monomials above degree
three. It prepares and uncomputes them before measuring the control wires.

## Observed results and limits

The demo's sequence is **9 public wires -> 5 residual control wires ->
3 sampling wires**. Its discovery circuits still use 5 wires. The full
distribution test checks all 16 private-label pairs and all 512 public
outcomes against an integer Walsh transform. PennyLane probabilities are also
checked against those exact probabilities to a floating-point tolerance.
The test includes a scrambled P and a nontriangular matrix, invalid
certificates, a rejected quadratic obstruction, higher-degree residual gates,
and zero controls.

The alternation theorem alone does not imply full-phase compression. For
example, x0*x1*x2 + x3*x4 has a three-coordinate cubic tensor, but the independent
quadratic term prevents using that quotient plus a linear output shift.

The normal-form certificate is supplied. There is no blind recognition claim,
runtime speedup claim, or guarantee of small symbolic expansion. This package
compares wire counts, checks outputs and reports discovery queries separately
from sampling shots. Finite-device behavior depends on the PennyLane device.

## Source layout

- `pennylane_iqp_sampler.py` is the complete integration.
- `pennylane_tensor_reconstruction.py` is the unchanged earlier demonstration.
- `hybrid_sampler.py` is the unchanged prototype and phase gate compiler from
  the prior `quantum_algorithm_candidate.zip`.
- `demo.py` and `test_integration.py` contain the full runnable examples and
  regression checks.
- `verification_results.json` records the runs.
