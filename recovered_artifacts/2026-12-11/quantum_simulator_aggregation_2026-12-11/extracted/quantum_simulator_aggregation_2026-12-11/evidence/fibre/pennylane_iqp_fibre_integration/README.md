# Latest saved signed-fibre findings in the PennyLane IQP sampler

The input is an explicit Boolean ANF representing the terminal circuit
H D_f H on zero. The output of sample() is a list of integers, with bit i
representing public wire i. All reduced routes preserve the complete ideal
output distribution. The new route is a classical simulator and does not
require quantum hardware.

## Run

```bash
python -m pip install "pennylane==0.45.1"
python demo_latest.py --fixture single --shots 32
python demo_latest.py --fixture path3 --shots 200
python demo_latest.py --fixture previous --shots 32
python -m unittest -v
```

The existing optional unified PennyLane package can execute residual or direct
PennyLane circuits. For the previous hybrid fixture, pass
`--fixture previous --backend unified`. There is no change to the unified
device's coherent compiler or plugin registration.

## Full example

```python
from fibre_vendor.loader import load_module
from hybrid_sampler import BoolPoly
from latest_iqp import compile_terminal_iqp


def main():
    fixture = load_module("fibre").family
    n, masks, *_ = fixture([(0, 1), (1, 2), (2, 3)], seed=77)
    source = BoolPoly.from_masks(n, masks)
    sampler = compile_terminal_iqp(source, mode="full-fibre", seed=0)
    print(sampler.route, sampler.plan.d, sampler.plan.r)
    print(sampler.sample(16))
    print(sampler.probability(0))  # Exact Fraction
    print(sampler.amplitude(0))    # Signed numerator / 2**exponent


if __name__ == "__main__":
    main()
```

Only n and the public ANF reach discovery. The fixture generator's hidden space,
control count and coordinate transform are not passed to the compiler.

## Routing

| Input | Route | Backend |
|---|---|---|
| Supplied normal-form certificate | The previous private-variable and optional verified active-coordinate path | PennyLane or optional UnifiedDevice |
| Affine or quadratic public phase | Exact affine Fourier support | Classical GF(2) |
| Cubic phase accepted by the no-hint signed-fibre compiler | Uniform private bit mask, label-specific quadratic control support and binary public-output map | Classical GF(2) |
| No certified route, within direct width budget | Original phase gates | PennyLane or optional UnifiedDevice |

An invalid supplied normal-form certificate raises. No-hint routes use
rank-filter, bounded sparse rank scan, and six-Pfaffian discovery when enabled
by `SearchLimits`. Every accepted private-space proposal passes the existing
symbolic verifier. The compiler preserves the full signed Fourier dual,
including label shifts and coordinate-dependent Gauss signs.

The mathematical reason for the new route's classical execution is that
every conditioned control phase is explicitly certified quadratic. For a
quadratic q with polar radical R, its output distribution is uniform on
the affine support defined by y·v=q(v)+q(0) for every v in R. The code solves
that system and samples its free variables. It never builds a global state
vector or a full outcome table for the new route.

The original squared probability and signed amplitude outputs are kept
separate. `probability()` on the new path evaluates the same affine support
used by `sample()`. `amplitude()` asks the retained signed-fibre evaluator.

## Validation and limits

The complete 1024-outcome signed amplitude and probability law was checked on
a scrambled 10-wire fixture. We also checked 512 selected outputs against an
independent full 19-wire Walsh transform and 128 selected outputs against
independent local Walsh tables and direct control enumeration at 28 wires.
At 28 wires the plan certifies 24 private dimensions and four controls. In
the recorded run all 200 samples used the classical branch. The tests also
force six-Pfaffian discovery, check a Gauss-sign omission counterexample,
validate exact quadratic and direct branches, and rerun the prior suite.

Budget guards cap route eligibility, not wall time or all intermediate memory.
The ordinary direct fallback defaults to a 16-wire cap (including phase
ancillas). Over-budget uncaptured inputs raise NoSamplingRoute instead of
triggering an unbounded automatic allocation. Change SearchLimits explicitly
to test a different budget. The 28-wire example succeeds with the default
rank-filter budget, but rank-filter discovery is heuristic. Raising
pfaffian_limit explicitly makes the larger Pfaffian search eligible.

This is a promise-based terminal optimization. It is not a claim of
subexponential simulation of arbitrary IQP, universal quantum circuits, or
internally entangled windows. The later comparative simulator benchmark
measures selected probabilities, not this sampler's throughput, so its timings
are not used to claim an external sampling speedup.

## Provenance

- The earlier sampler, tensor learner, demonstration and tests are preserved in
  their original Python files. See PREVIOUS_README.md.
- `fibre_vendor/originals/fibre.py` is byte-identical to the saved standalone
  source and the source inside the full-fibre research archive.
- `fibre_vendor/originals/REPORT.md` is the retained research report with the
  theorem, assumptions and prior-art comparison.
- Other Python files under `fibre_vendor/originals` come unchanged from the
  retained PennyLane unified port. Its small module loader is reused and
  adapted to suppress standalone archive extraction in the fibre module at
  import time. No global search path changes are needed.
- The new integration is in `latest_iqp.py`, with tests in `test_latest.py`
  and a CLI in `demo_latest.py`.
