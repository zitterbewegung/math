"""Independent exact tests of bounded induced-width elimination."""

from dataclasses import replace
from random import Random
import unittest

from unified_qsim.contraction import BudgetExceeded, scale, unit
from unified_qsim.width_elimination import (
    WidthConfig, WidthEliminator, evaluate_plan, plan_elimination,
    try_eliminate, verify_order,
)


def brute(n, phase):
    bins = [0] * 8
    for x in range(1 << n):
        power = sum(c for m, c in phase.items() if x & m == m) % 8
        bins[power] += 1
    return tuple(bins[i] - bins[i + 4] for i in range(4))


class WidthEliminationTests(unittest.TestCase):
    def test_random_weighted_and_automatic_orders(self):
        rng = Random(443007)
        cfg = WidthConfig(max_width=7)
        for n in range(9):
            for _ in range(50):
                phase = {m: rng.randrange(1, 8) for m in range(1 << n)
                         if rng.random() < 0.075}
                result = try_eliminate(n, phase, cfg)
                self.assertIsNotNone(result.value, result.stats)
                self.assertEqual(result.value, brute(n, phase), (n, phase))
                self.assertLessEqual(result.stats["charged_work"], result.plan.estimated_work)
                self.assertLessEqual(result.stats["peak_live_entries"], result.plan.peak_live_entries)

    def test_scalars_unused_variables_and_cancellation(self):
        for n in (0, 1, 12, 128):
            for c in range(8):
                result = try_eliminate(n, {0: c})
                self.assertEqual(result.value, scale(unit(c), 1 << n))
        zero = try_eliminate(8, {1: 4, 2: 1, 12: 3})
        self.assertEqual(zero.value, (0, 0, 0, 0))
        self.assertGreater(zero.stats["zero_early_exits"], 0)
        self.assertEqual(try_eliminate(7, {3: 4, 5: 4}).value,
                         brute(7, {3: 4, 5: 4}))

    def test_different_orders_and_noncontiguous_variables(self):
        phase = {1 << 1: 1, (1 << 1) | (1 << 5): 7,
                 (1 << 5) | (1 << 7): 4, 0: 3}
        for order in ((1, 5, 7), (7, 5, 1), tuple(range(9))):
            self.assertEqual(try_eliminate(9, phase, order=order).value, brute(9, phase))
        with self.assertRaises(ValueError):
            verify_order(9, phase, (1, 1, 5, 7))
        with self.assertRaises(ValueError):
            verify_order(9, phase, (1, 5))

    def test_declines_before_allocating_tables(self):
        phase = {7: 1, 14: 3}
        configs = [WidthConfig(max_width=1), WidthConfig(max_table_entries=1),
                   WidthConfig(max_live_entries=1), WidthConfig(max_work=1),
                   WidthConfig(max_total_entries=1), WidthConfig(max_plan_work=1),
                   WidthConfig(max_plan_variables=1), WidthConfig(max_terms=1)]
        for cfg in configs:
            result = try_eliminate(4, phase, cfg)
            self.assertIsNone(result.value, (cfg, result.stats))
            self.assertEqual(result.stats["tables_allocated"], 0)
            self.assertEqual(result.stats["table_entries_allocated"], 0)

    def test_verified_row_major_grid_order(self):
        for side in (3, 5):
            phase = {}
            for row in range(side):
                for col in range(side):
                    v = row * side + col
                    if col + 1 < side:
                        phase[(1 << v) | (1 << (v + 1))] = 2
                    if row + 1 < side:
                        phase[(1 << v) | (1 << (v + side))] = 6
                    if col + 1 < side and row + 1 < side:
                        phase[(1 << v) | (1 << (v + 1)) | (1 << (v + side))] = 4
            cfg = WidthConfig(max_width=2 * side, max_work=50_000_000)
            natural = verify_order(side * side, phase, range(side * side), cfg)
            automatic = plan_elimination(side * side, phase, cfg)
            self.assertIsNotNone(natural)
            self.assertIsNotNone(automatic)
            self.assertLessEqual(natural.induced_width, 2 * side)
            result = evaluate_plan(natural, cfg)
            if side == 3:
                self.assertEqual(result.value, brute(side * side, phase))
            else:
                self.assertEqual(result.value, evaluate_plan(automatic, cfg).value)

    def test_deadline_hook_and_call_adapter(self):
        checks = []

        def budget():
            checks.append(1)

        callback = WidthEliminator(check_budget=budget)
        stats = {}
        phase = {7: 3, 11: 7, 5: 2}
        self.assertEqual(callback(4, phase, stats), brute(4, phase))
        self.assertGreater(len(checks), 0)
        self.assertEqual(stats["width_accepts"], 1)

        def exhausted():
            raise BudgetExceeded("external deadline")

        with self.assertRaises(BudgetExceeded):
            try_eliminate(4, phase, check_budget=exhausted)
        with self.assertRaises(BudgetExceeded):
            try_eliminate(4, phase, WidthConfig(max_seconds=1e-15))

    def test_plan_reverification_and_invalid_inputs(self):
        plan = plan_elimination(4, {7: 1})
        with self.assertRaises(ValueError):
            evaluate_plan(replace(plan, order=(0, 0, 2)))
        for n, phase in ((-1, {}), (2, {4: 4}), (2, {-1: 4}), (2, {1: 0.5})):
            with self.assertRaises(ValueError):
                try_eliminate(n, phase)


if __name__ == "__main__":
    unittest.main(verbosity=2)

