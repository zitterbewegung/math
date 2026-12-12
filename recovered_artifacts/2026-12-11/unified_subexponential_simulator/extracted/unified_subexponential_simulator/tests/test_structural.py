"""Exact finite verification of compositional radical and cut rewrites."""

from itertools import combinations, product
import random
import unittest

from unified_qsim.contraction import BudgetExceeded, CertifiedResidual, Config, Engine
from unified_qsim.algebra_rule import AlgebraRules
from unified_qsim.structural import StructuralRules
from unified_qsim.vendor.loader import load_module


def brute(n, phase):
    counts = [0] * 8
    for x in range(1 << n):
        power = sum(c for m, c in phase.items() if m & x == m) % 8
        counts[power] += 1
    return tuple(counts[i] - counts[i + 4] for i in range(4))


class StructuralTests(unittest.TestCase):
    def test_random_cubics_with_ablations(self):
        rng = random.Random(44321)
        for n in range(1, 9):
            masks = [0] + [sum(1 << i for i in indices)
                           for degree in range(1, min(n, 3) + 1)
                           for indices in combinations(range(n), degree)]
            for _ in range(40):
                phase = {m: 4 for m in masks if rng.random() < 0.25}
                expected = brute(n, phase)
                for radical, cuts in product((False, True), repeat=2):
                    engine = Engine(rewrite=StructuralRules(enable_radical=radical,
                                                           enable_cuts=cuts))
                    self.assertEqual(engine.sum(n, phase), expected, (n, phase))

    def test_hidden_radical_is_used(self):
        algebra = load_module("algebra")
        # In original coordinates the fourth variable is a cubic radical
        # direction coupled quadratically. An invertible remapping hides it
        # from the coordinate-local Clifford rules.
        source = {7, 8 | 1, 8 | 2, 1}
        columns = [1, 2, 4, 15]
        phase = {m: 4 for m in algebra.restrict(source, 4, 0, columns)}
        engine = Engine(Config(enable_clifford=False), rewrite=StructuralRules())
        self.assertEqual(engine.sum(4, phase), brute(4, phase))
        self.assertGreater(engine.stats["radical_pinned_directions"], 0)
        self.assertGreater(engine.stats["radical_reductions"], 0)

    def test_rank_one_cut(self):
        # Two cubic blocks linked by a dense quadratic matrix of rank one.
        left, right = (0, 1, 2), (3, 4, 5)
        phase = {7: 4, 56: 4}
        for a in left:
            for b in right:
                phase[(1 << a) | (1 << b)] = 4
        engine = Engine(rewrite=StructuralRules(enable_radical=False))
        self.assertEqual(engine.sum(6, phase), brute(6, phase))
        self.assertGreater(engine.stats["cut_reductions"], 0)
        self.assertEqual(engine.stats["max_cut_rank"], 1)
        self.assertGreaterEqual(engine.stats["cut_sectors"], 2)
        restricted = Engine(rewrite=StructuralRules(enable_radical=False,
                                                   max_cut_rank=0))
        self.assertEqual(restricted.sum(6, phase), brute(6, phase))
        self.assertGreater(restricted.stats["branches"], 0)

    def test_random_cross_cuts(self):
        rng = random.Random(712)
        for _ in range(80):
            phase = {7: 4, 56: 4}
            for a in range(3):
                for b in range(3, 6):
                    if rng.randrange(2):
                        phase[(1 << a) | (1 << b)] = 4
            for i in range(6):
                if rng.randrange(2):
                    phase[1 << i] = 4
            engine = Engine(Config(enable_components=False, enable_clifford=False),
                            rewrite=StructuralRules(enable_radical=False))
            self.assertEqual(engine.sum(6, phase), brute(6, phase))

    def test_weighted_phases_declined(self):
        engine = Engine(rewrite=StructuralRules())
        phase = {7: 3, 11: 7, 1: 2}
        self.assertEqual(engine.sum(4, phase), brute(4, phase))

    def test_zero_pin_and_no_retained_evaluator(self):
        algebra = load_module("algebra")
        saved = algebra.gap

        def forbidden(*args, **kwargs):
            raise AssertionError("retained gap evaluator must not be called")

        algebra.gap = forbidden
        try:
            engine = Engine(Config(enable_clifford=False, enable_components=False),
                            rewrite=StructuralRules())
            self.assertEqual(engine.sum(4, {7: 4, 8: 4}), (0, 0, 0, 0))
            self.assertEqual(engine.stats["radical_zero_reductions"], 1)
            self.assertEqual(engine.sum(6, {7: 4, 56: 4, 9: 4}),
                             brute(6, {7: 4, 56: 4, 9: 4}))
        finally:
            algebra.gap = saved

    def test_rewrite_contract(self):
        p = {7: 4}
        for invalid in ([ (1, [(3, p)]) ], [ (1, [(-1, {})]) ],
                        [ (1, [(1, {2: 4})]) ]):
            with self.assertRaises(ValueError):
                Engine(rewrite=lambda *_: invalid).sum(3, p)
        with self.assertRaises(TypeError):
            Engine(rewrite=lambda *_: [(0.5, [])]).sum(3, p)
        self.assertEqual(Engine(rewrite=lambda *_: []).sum(3, p), (0, 0, 0, 0))
        engine = Engine(rewrite=StructuralRules(max_variables=2))
        self.assertEqual(engine.sum(3, p), brute(3, p))
        self.assertGreater(engine.stats["structural_skipped_size"], 0)

    def test_hidden_algebra_never_calls_retained_gap(self):
        algebra = load_module("algebra")
        compiler = load_module("compiler")
        source = load_module("families").coupled_gf4(2, seed=241, scramble=True)
        phase = {m: 4 for m in source.f}
        old_algebra, old_compiler = algebra.gap, compiler.gap

        def forbidden(*args, **kwargs):
            raise AssertionError("all residuals must use the shared engine")

        algebra.gap = compiler.gap = forbidden
        try:
            engine = Engine(closure=AlgebraRules(), rewrite=StructuralRules())
            self.assertEqual(engine.sum(source.n, phase), brute(source.n, phase))
            self.assertGreater(engine.stats["closure_residuals"], 0)
            self.assertGreater(engine.stats["closure_hits"], 0)
            self.assertGreater(engine.stats["calls"], 1)
        finally:
            algebra.gap, compiler.gap = old_algebra, old_compiler

    def test_certified_residual_contract_and_budget(self):
        phase = {7: 4, 4: 4}  # gap 2; the smaller quadratic xy also has gap 2.
        closure = lambda *_: CertifiedResidual(1, 2, {3: 4})
        engine = Engine(closure=closure)
        self.assertEqual(engine.sum(3, phase), brute(3, phase))
        self.assertEqual(engine.stats["closure_residuals"], 1)
        with self.assertRaises(BudgetExceeded):
            Engine(Config(max_nodes=1), closure=closure).sum(3, phase)
        for child in (CertifiedResidual(1, 3, phase),
                      CertifiedResidual(1, -1, {}),
                      CertifiedResidual(1, 1, {2: 4})):
            with self.assertRaises(ValueError):
                Engine(closure=lambda *_: child).sum(3, {7: 4})
        with self.assertRaises(TypeError):
            Engine(closure=lambda *_: CertifiedResidual(0.5, 0, {})).sum(3, {7: 4})


if __name__ == "__main__":
    unittest.main(verbosity=2)

