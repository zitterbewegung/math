"""Exact checks of hidden-colour recovery from public coefficients only."""
from dataclasses import replace
from itertools import combinations
import random
import unittest

from unified_qsim.contraction import BudgetExceeded, ZERO, add, mul, unit
from unified_qsim.hidden_colours import discover_hidden_colours, hidden_sum
from unified_qsim.width_elimination import WidthConfig, WidthEliminator


def brute_sum(n, phase):
    counts = [0] * 8
    for x in range(1 << n):
        exponent = sum(coefficient for mask, coefficient in phase.items()
                       if x & mask == mask) % 8
        counts[exponent] += 1
    return tuple(counts[i] - counts[i + 4] for i in range(4))


def scrambled_fixture(n, seed, cubic_bit=1):
    permutation = list(range(n))
    random.Random(seed).shuffle(permutation)
    phase, labels = {}, [None] * n
    for old, public in enumerate(permutation):
        labels[public] = old % 2
    for i, j, k in combinations(range(n), 3):
        # b=1 is exactly the even-index-sum cubic counterexample, before
        # permutation. The detector receives only the resulting public ANF.
        if cubic_bit ^ (i % 2) ^ (j % 2) ^ (k % 2):
            mask = (1 << permutation[i]) | (1 << permutation[j]) | (1 << permutation[k])
            phase[mask] = 4
    defect = (1 << 2) | (1 << 3) | (1 << 4)
    if defect in phase:
        del phase[defect]
    else:
        phase[defect] = 4
    residual = {defect: 4, 0: 3}
    for wire in range(n):
        residual[1 << wire] = (1 + 2 * wire) % 8
    for mask, coefficient in residual.items():
        if mask != defect:
            phase[mask] = coefficient
    return phase, tuple(labels), residual


class HiddenColoursTests(unittest.TestCase):
    def test_scrambled_even_sum_with_local_defect_exact(self):
        for n, seed, cubic_bit in ((6, 311, 1), (8, 1729, 1), (8, 29, 0)):
            phase, planted, residual = scrambled_fixture(n, seed, cubic_bit)
            stats = {}
            plan = discover_hidden_colours(n, phase, stats=stats)
            self.assertIsNotNone(plan)
            self.assertEqual(plan.colours, tuple(c ^ planted[0] for c in planted))
            self.assertEqual(plan.cubic_bit, cubic_bit ^ planted[0])
            self.assertEqual(plan.defect_count, 1)
            self.assertEqual(plan.residual, residual)
            self.assertLessEqual(len(plan.modes), 16)
            self.assertEqual(plan.denominator, 16)
            self.assertEqual(plan.discovery_work, stats["hidden_colours_estimated_work"])
            self.assertEqual(stats["hidden_colours_discovery_work"], plan.discovery_work)
            width = WidthEliminator(WidthConfig(max_width=2, use_min_fill=False))

            for output in (0, 1, 19, (1 << n) - 1):
                original, shifted = dict(phase), dict(residual)
                for wire in range(n):
                    if output >> wire & 1:
                        for row in (original, shifted):
                            mask = 1 << wire
                            row[mask] = (row.get(mask, 0) + 4) % 8
                            if not row[mask]:
                                del row[mask]
                query_stats = {}
                actual = hidden_sum(replace(plan, residual=shifted), width, query_stats)
                self.assertEqual(actual, brute_sum(n, original))
                self.assertLessEqual(query_stats["hidden_colours_modes"], 16)

            # Verify every value of the recovered background itself. This
            # catches a Fourier sign/denominator error independently of sums.
            for x in range(1 << n):
                actual = ZERO
                h = [0, 0]
                for wire, colour in enumerate(plan.colours):
                    h[colour] += x >> wire & 1
                for k0, k1, coefficient in plan.modes:
                    actual = add(actual, mul(coefficient,
                                            unit(2 * (k0 * h[0] + k1 * h[1]))))
                original_phase = sum(c for mask, c in phase.items() if x & mask == mask)
                residual_phase = sum(c for mask, c in residual.items() if x & mask == mask)
                self.assertEqual(actual, tuple(16 * v for v in unit(original_phase - residual_phase)))

    def test_declines_and_budget_exceptions_are_explicit(self):
        phase, _, _ = scrambled_fixture(8, 1729)
        plan = discover_hidden_colours(8, phase)
        self.assertIsNone(hidden_sum(plan, lambda *_: None))
        self.assertIsNone(discover_hidden_colours(8, phase, max_discovery_work=1))
        bad = dict(phase)
        bad[7] = 2
        self.assertIsNone(discover_hidden_colours(8, bad))
        tied = {sum(1 << i for i in triple): 4
                for triple in ((0, 2, 3), (0, 2, 4), (0, 2, 5))}
        stats = {}
        self.assertIsNone(discover_hidden_colours(6, tied, stats=stats))
        self.assertEqual(stats["hidden_colours_decline_reason"], "tied colour vote")
        self.assertGreater(stats["hidden_colours_discovery_work"], 0)

        def budget(*_):
            raise BudgetExceeded("cumulative budget exhausted")
        with self.assertRaises(BudgetExceeded):
            discover_hidden_colours(8, phase, check_budget=budget)
        with self.assertRaises(BudgetExceeded):
            hidden_sum(plan, budget)


if __name__ == "__main__":
    unittest.main()
