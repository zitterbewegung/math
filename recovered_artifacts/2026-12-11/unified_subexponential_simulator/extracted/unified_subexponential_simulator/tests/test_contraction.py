"""Independent finite checks of the exact phase-sum engine."""

import random
import unittest
from itertools import product

from unified_qsim.contraction import (
    BudgetExceeded, Config, Engine, ONE, ZERO, add, as_complex,
    boolean_phase, conj, mul, restrict, scale, substitute_affine, unit,
)


def phase_at(phase, assignment):
    return sum(c for m, c in phase.items() if m & assignment == m) % 8


def brute(n, phase):
    bins = [0] * 8
    for assignment in range(1 << n):
        bins[phase_at(phase, assignment)] += 1
    return tuple(bins[j] - bins[j + 4] for j in range(4))


class ContractionTests(unittest.TestCase):
    def test_ring(self):
        for a, b in product(range(8), repeat=2):
            self.assertEqual(mul(unit(a), unit(b)), unit(a + b))
            self.assertEqual(conj(unit(a)), unit(-a))
        self.assertEqual(mul((1, 0, 1, 0), (1, 0, -1, 0)), (2, 0, 0, 0))

    def test_empty_and_constants(self):
        for n in (0, 1, 5, 1000):
            for c in range(8):
                self.assertEqual(Engine().sum(n, {0: c}), scale(unit(c), 1 << n))
        self.assertEqual(Engine().sum(5, {1: 8, 2: -8}), (32, 0, 0, 0))

    def test_affine_phase(self):
        for n in range(7):
            for mask in range(1 << n):
                for bit in (0, 1):
                    for c in range(8):
                        p = boolean_phase(mask, bit, c)
                        for x in range(1 << n):
                            expected = c * (bit ^ ((x & mask).bit_count() & 1)) % 8
                            self.assertEqual(phase_at(p, x), expected)

    def test_substitution_and_restriction(self):
        rng = random.Random(78191)
        for _ in range(300):
            n = rng.randrange(1, 8)
            p = {m: rng.randrange(8) for m in rng.sample(range(1 << n),
                                                        rng.randrange(1, 1 << n))}
            v = rng.randrange(n)
            affine = rng.randrange(1 << n) & ~(1 << v)
            bit = rng.randrange(2)
            q = substitute_affine(p, v, affine, bit)
            r = restrict(p, v, bit)
            self.assertFalse(any(m & (1 << v) for m in q))
            for x in range(1 << n):
                replacement = bit ^ ((x & affine).bit_count() & 1)
                y = (x & ~(1 << v)) | (replacement << v)
                self.assertEqual(phase_at(q, x), phase_at(p, y))
                z = (x & ~(1 << v)) | (bit << v)
                self.assertEqual(phase_at(r, x), phase_at(p, z))

    def test_random_weighted(self):
        rng = random.Random(61012)
        engine = Engine()
        for n in range(8):
            for _ in range(100):
                p = {m: rng.randrange(1, 8)
                     for m in range(1 << n) if rng.random() < 0.15}
                self.assertEqual(engine.sum(n, p), brute(n, p), (n, p))
        self.assertGreater(engine.stats["branches"], 0)
        self.assertGreater(engine.stats["cache_hits"], 0)

    def test_all_stars(self):
        rng = random.Random(9772)
        for n in range(1, 8):
            for a in range(8):
                for _ in range(8):
                    p = {1: a}
                    for j in range(1, n):
                        p[1 | (1 << j)] = 4
                    for mask in range(2, 1 << n, 2):
                        if rng.random() < 0.1:
                            p[mask] = rng.randrange(1, 8)
                    self.assertEqual(Engine().sum(n, p), brute(n, p), (n, a, p))

    def test_random_clifford_no_branches(self):
        rng = random.Random(312)
        for n in range(1, 9):
            for _ in range(40):
                p = {1 << i: rng.randrange(4) * 2 for i in range(n)}
                for i in range(n):
                    for j in range(i + 1, n):
                        if rng.random() < 0.3:
                            p[(1 << i) | (1 << j)] = 4
                p[0] = rng.randrange(8)
                engine = Engine()
                self.assertEqual(engine.sum(n, p), brute(n, p))
                self.assertEqual(engine.stats["branches"], 0)

    def test_components_and_closure_compose(self):
        # One cubic component, a Gaussian star, and an isolated linear factor.
        p = {7: 4, 8: 2, 8 | 16: 4, 16: 1, 32: 3}
        calls = []

        def closure(n, phase, stats):
            calls.append((n, phase))
            return brute(n, phase) if n <= 3 else None

        engine = Engine(closure=closure)
        self.assertEqual(engine.sum(6, p), brute(6, p))
        self.assertGreater(engine.stats["component_splits"], 0)
        self.assertGreater(engine.stats["gaussian_eliminations"], 0)
        self.assertGreater(engine.stats["closure_hits"], 0)
        self.assertEqual(engine.stats["branches"], 0)

    def test_ablation_preserves_results(self):
        rng = random.Random(8921)
        for _ in range(40):
            n = 6
            p = {m: rng.randrange(8) for m in range(1 << n) if rng.random() < 0.08}
            expected = brute(n, p)
            for components, clifford in product((False, True), repeat=2):
                engine = Engine(Config(enable_components=components,
                                       enable_clifford=clifford))
                self.assertEqual(engine.sum(n, p), expected)

    def test_cache_budget_and_reuse(self):
        engine = Engine(Config(max_cache_entries=2, max_cache_terms=5))
        for p in ({1: 1}, {1: 2}, {3: 3}, {7: 5}, {3: 7}):
            self.assertEqual(engine.sum(3, p), brute(3, p))
            self.assertLessEqual(len(engine.cache), 2)
            self.assertLessEqual(engine._cache_terms, 5)
        self.assertGreater(engine.stats["cache_evictions"], 0)
        p = {7: 5}
        engine = Engine()
        expected = engine.sum(3, p)
        nodes = engine.stats["nodes"]
        self.assertEqual(engine.sum(8, {m << 3: c for m, c in p.items()}),
                         scale(expected, 1 << 5))
        self.assertEqual(engine.stats["nodes"], nodes)

    def test_explicit_budgets(self):
        p = {7: 1, 11: 3, 13: 7, 14: 5}
        engine = Engine(Config(max_nodes=1, enable_components=False,
                               enable_clifford=False))
        with self.assertRaises(BudgetExceeded):
            engine.sum(4, p)
        with self.assertRaises(BudgetExceeded):
            Engine(Config(max_terms=1)).sum(3, {1: 4, 2: 4})
        with self.assertRaises(BudgetExceeded):
            boolean_phase((1 << 100) - 1, 0, 1, max_terms=50)
        with self.assertRaises(BudgetExceeded):
            Engine(Config(max_seconds=1e-15)).sum(4, p)

    def test_invalid_inputs(self):
        for n, phase in ((-1, {}), (2, {4: 4}), (1, {-1: 3}), (2, {1: 0.5})):
            with self.assertRaises(ValueError):
                Engine().sum(n, phase)
        with self.assertRaises(ValueError):
            substitute_affine({1: 4}, 0, 1)
        with self.assertRaises(TypeError):
            Engine(closure=lambda *_: 7).sum(3, {7: 4})


if __name__ == "__main__":
    unittest.main(verbosity=2)

