"""Construct and sample a scrambled nine-variable IQP circuit."""

import argparse
import json

from hybrid_sampler import BoolPoly, gf2_inverse, linear_polynomials
from pennylane_iqp_sampler import GeneralIQP, HybridIQPSampler, PennyLaneIQP


def example():
    r, m = 5, 2
    n = r + 2 * m
    z, one, c0 = BoolPoly.zero(r), BoolPoly.one(r), BoolPoly.variable(r, 0)
    ell = (z, c0)
    matrix = ((z, one), (one, c0))
    inverse = ((c0, one), (one, z))
    c = [BoolPoly.variable(r + m, i) for i in range(r + m)]
    h = c[0] * (c[1] + c[3]) * (c[2] + c[4]) + c[4] + c[5]
    # Build a reference public source independently of the compiler.
    normal = BoolPoly.from_masks(n, [7, 19, 13, 25, 16, 128,
                                    32 | 256, 64 | 128, 64 | 256 | 1, 64 | 1])
    # Non-self-transpose, nontrivial x=P y.
    P = (3, 6, 12, 24, 48, 96, 192, 384, 256)
    source = normal.substitute(linear_polynomials(gf2_inverse(P)))
    return dict(source=source, r=r, m=m, h=h, ell=ell,
                matrix=matrix, inverse=inverse, basis_rows=P)


def unified_factory(n, seed):
    from pennylane_unified import UnifiedDevice
    return UnifiedDevice(wires=n, seed=seed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shots", type=int, default=32)
    parser.add_argument("--backend", choices=("default.qubit", "unified"), default="default.qubit")
    parser.add_argument("--private-only", action="store_true")
    args = parser.parse_args()
    runner = PennyLaneIQP(device_factory=unified_factory if args.backend == "unified" else None)
    plan = GeneralIQP.compile(**example())
    sampler = HybridIQPSampler(plan, runner=runner, reduce_active=not args.private_only)
    samples = sampler.sample(args.shots)
    print(json.dumps({
        "backend": args.backend,
        "original_wires": plan.source.nvars,
        "private_reduction_controls": plan.r,
        "peak_sampling_wires": runner.peak_sampling_wires,
        "peak_discovery_wires": sampler.peak_discovery_wires,
        "discovery_queries_including_core_reads": sampler.discovery_queries,
        "pennylane_shots": runner.shots,
        "output_samples": samples,
    }, indent=2))


if __name__ == "__main__":
    main()
