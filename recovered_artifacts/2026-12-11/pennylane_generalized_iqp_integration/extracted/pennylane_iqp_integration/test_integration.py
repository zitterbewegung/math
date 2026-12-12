"""Deterministic full-distribution checks, plus finite-shot runner checks."""

import unittest
from collections import defaultdict
from fractions import Fraction
from itertools import product

import numpy as np

from demo import example, unified_factory
from hybrid_sampler import (
    BoolPoly, NormalFormCertificate, cubic_demo_certificate, identity_matrix,
    matrix_add, walsh_spectrum,
)
from pennylane_iqp_sampler import (
    ActiveIQPCompiler, GeneralIQP, HybridIQPSampler, PennyLaneIQP, compile_active_iqp,
)


def exact_probabilities(phase):
    return [Fraction(val * val, 1 << (2 * phase.nvars)) for val in walsh_spectrum(phase)]


def from_original(cert):
    verified = cert.validate()
    return GeneralIQP.compile(
        verified.normal, r=cert.controls, m=cert.private, h=cert.h, ell=cert.ell,
        matrix=matrix_add(identity_matrix(cert.private, cert.controls), cert.nilpotent),
        inverse=verified.inverse_matrix,
    )


class IntegrationChecks(unittest.TestCase):
    def test_complete_distribution_in_public_coordinates(self):
        plan = GeneralIQP.compile(**example())
        runner = PennyLaneIQP()
        sampler = HybridIQPSampler(plan, runner=runner, reduce_active=True)
        combined = defaultdict(Fraction)
        for u, v in product(range(1 << plan.m), repeat=2):
            active = sampler.prepare(u, v)
            self.assertEqual(active.method, "verified-active")
            self.assertEqual(active.phase.nvars, 3)
            expected = exact_probabilities(active.phase)
            np.testing.assert_allclose(runner.probabilities(active.phase),
                                       np.asarray(expected, dtype=float),
                                       atol=1e-12, rtol=0)
            for w, prob in enumerate(expected):
                y = plan.output(active.output(w), u, v)
                combined[y] += prob / (1 << (2 * plan.m))
        expected = exact_probabilities(plan.source)
        self.assertEqual([combined[y] for y in range(1 << plan.source.nvars)], expected)
        np.testing.assert_allclose(runner.probabilities(plan.source),
                                   np.asarray(expected, dtype=float), atol=1e-12, rtol=0)
        self.assertTrue(all(expected[y] for y in sampler.sample(64)))
        self.assertEqual(runner.peak_sampling_wires, 3)
        self.assertEqual(sampler.peak_discovery_wires, 5)
        self.assertEqual(runner.shots, 64)
        self.assertEqual(sampler.discovery_queries, 153)

    def test_invalid_inverse_and_public_phase_rejected(self):
        args = example()
        with self.assertRaisesRegex(ValueError, "symbolic product"):
            GeneralIQP.compile(**(args | {"inverse": args["matrix"]}))
        changed = args["source"] + BoolPoly.variable(args["source"].nvars, 0)
        with self.assertRaisesRegex(ValueError, "Full public ANF"):
            GeneralIQP.compile(**(args | {"source": changed}))
        with self.assertRaisesRegex(ValueError, "Singular"):
            GeneralIQP.compile(**(args | {"basis_rows": (0,) * args["source"].nvars}))

    def test_quadratic_obstruction_and_affine_success(self):
        compiler = ActiveIQPCompiler()
        self.assertEqual(compiler(BoolPoly.from_masks(5, [7])).method, "verified-active")
        blocked = BoolPoly.from_masks(5, [7, 24])
        active = compiler(blocked)
        self.assertEqual(active.method, "fallback-full-phase-check")
        self.assertEqual(active.phase, blocked)
        self.assertEqual(active.discovery_queries, 0)  # Cached rows do not bypass validation.
        affine = compile_active_iqp(BoolPoly.from_masks(5, [0, 2, 16]))
        runner = PennyLaneIQP()
        self.assertEqual(affine.sample(runner), 18)
        self.assertEqual(runner.shots, 0)

    def test_incomplete_contraction_never_produces_false_acceptance(self):
        source = BoolPoly.from_masks(4, [7, 11])
        active = compile_active_iqp(source, contraction_factory=lambda *_: (lambda *args: 0))
        self.assertEqual(active.method, "fallback-full-phase-check")
        self.assertEqual(active.phase, source)

    def test_prototype_compatibility_and_degree_four_with_ancilla(self):
        original = cubic_demo_certificate()
        self.assertEqual(from_original(original).residual(2, 3),
                         original.validate().residual(2, 3).polynomial)
        r, m = 4, 3
        z = BoolPoly.zero(r)
        c = [BoolPoly.variable(r, i) for i in range(r)]
        N = ((z, c[0], z), (z, z, c[1]), (z, z, z))
        cert = NormalFormCertificate(r, m, BoolPoly.from_masks(r + m, [8 | 16]),
                                     (z, z, c[2]), N, 3)
        runner = PennyLaneIQP()
        sampler = HybridIQPSampler(from_original(cert), runner=runner, reduce_active=True)
        phase = sampler.prepare(0, 0)
        self.assertEqual(phase.phase, BoolPoly.from_masks(4, [15]))
        self.assertEqual(phase.method, "fallback-higher-degree")
        np.testing.assert_allclose(runner.probabilities(phase.phase),
                                   np.asarray(exact_probabilities(phase.phase), dtype=float),
                                   atol=1e-12, rtol=0)
        self.assertTrue(exact_probabilities(phase.phase)[phase.sample(runner)])
        self.assertEqual(runner.peak_sampling_wires, 5)

    def test_zero_controls(self):
        z, one = BoolPoly.zero(0), BoolPoly.one(0)
        plan = GeneralIQP.compile(BoolPoly.from_masks(2, [3]), r=0, m=1,
                                  h=BoolPoly.zero(1), ell=(z,),
                                  matrix=((one,),), inverse=((one,),))
        runner = PennyLaneIQP()
        sampler = HybridIQPSampler(plan, runner=runner, reduce_active=True)
        self.assertEqual(set(sampler.sample(64)), {0, 1, 2, 3})
        self.assertEqual(runner.shots, 0)

    def test_optional_unified_device(self):
        try:
            import pennylane_unified  # noqa: F401
        except ImportError:
            self.skipTest("optional existing unified port is not installed")
        plan = GeneralIQP.compile(**example())
        runner = PennyLaneIQP(device_factory=unified_factory)
        sampler = HybridIQPSampler(plan, runner=runner, reduce_active=True)
        active = sampler.prepare(2, 3)
        np.testing.assert_allclose(runner.probabilities(active.phase),
                                   np.asarray(exact_probabilities(active.phase), dtype=float),
                                   atol=1e-12, rtol=0)
        expected = exact_probabilities(plan.source)
        self.assertTrue(all(expected[y] for y in sampler.sample(12)))
        self.assertEqual(runner.peak_sampling_wires, 3)


if __name__ == "__main__":
    unittest.main()
