"""Exact IQP marginal tests independent of the doubled-phase derivation."""
from fractions import Fraction
from itertools import combinations, product
import unittest

from unified_qsim.contraction import BudgetExceeded, Config, Engine
from unified_qsim import SimulatorConfig, UnifiedSimulator
from unified_qsim.values import ExactAmplitude
from unified_qsim.weight_events import compile_weight_iqp
from unified_qsim.width_elimination import WidthConfig, WidthEliminator


def bits(mask):
    return [i for i in range(mask.bit_length()) if mask >> i & 1]


def truth_amplitude(n, phase, output, input_state):
    # Direct original-domain Walsh sum, not a modal or doubled evaluation.
    counts = [0] * 8
    for x in range(1 << n):
        power = sum(coefficient for mask, coefficient in phase.items() if x & mask == mask)
        power += 4 * ((x & (output ^ input_state)).bit_count() % 2)
        counts[power % 8] += 1
    return tuple(counts[i] - counts[i + 4] for i in range(4))


def fixture(n, background_degree):
    gates = [("H", i) for i in reversed(range(n))]
    phase = {}
    name = {2: "CZ", 3: "CCZ"}.get(background_degree, "MCZ")
    for indices in combinations(range(n), background_degree):
        gates.append((name, *indices))
        phase[sum(1 << i for i in indices)] = 4
    extra = [("T", 0), ("S", n - 1), ("TDG", 1), ("SDG", 2)]
    coefficients = {"T": 1, "S": 2, "TDG": 7, "SDG": 6}
    for operation, wire in extra:
        gates.append((operation, wire))
        mask = 1 << wire
        phase[mask] = (phase.get(mask, 0) + coefficients[operation]) % 8
        if not phase[mask]:
            phase.pop(mask)
    if background_degree >= 3:
        for i in range(n - 1):
            gates.append(("CZ", i, i + 1))
            phase[(1 << i) | (1 << (i + 1))] = 4
    gates.extend(("H", i) for i in range(n))
    return gates, phase


def natural_width(n, phase):
    neighbors = [set() for _ in range(n)]
    for mask, coefficient in phase.items():
        if not coefficient % 8:
            continue
        scope = bits(mask)
        for a, b in combinations(scope, 2):
            neighbors[a].add(b)
            neighbors[b].add(a)
    width = 0
    for v in range(n):
        remaining = neighbors[v]
        width = max(width, len(remaining))
        for a, b in combinations(remaining, 2):
            neighbors[a].add(b)
            neighbors[b].add(a)
        for other in remaining:
            neighbors[other].discard(v)
        neighbors[v] = set()
    return width


class WeightIQPTests(unittest.TestCase):
    def test_complete_amplitudes_and_all_four_wire_events(self):
        n = 4
        gates, phase = fixture(n, 2)
        for initial in (0, 5, 15):
            plan = compile_weight_iqp(n, gates, initial)
            self.assertIsNotNone(plan)
            engine = Engine(Config(max_seconds=None))
            calls = []
            def evaluate(m, p, stats):
                calls.append((m, dict(p)))
                return engine.sum(m, p)
            probabilities = []
            for output in range(1 << n):
                expected = truth_amplitude(n, phase, output, initial)
                self.assertEqual(plan.scalar(output, evaluate, {}), expected)
                probabilities.append(ExactAmplitude(expected, 2 * n).squared_abs())
            for pattern in product((None, 0, 1), repeat=n):
                event = {q: b for q, b in enumerate(pattern) if b is not None}
                before = len(calls)
                actual = plan.event(event, evaluate, {})
                expected_a = expected_b = Fraction(0)
                for output, probability in enumerate(probabilities):
                    if all((output >> q & 1) == bit for q, bit in event.items()):
                        expected_a += probability.a
                        expected_b += probability.b
                self.assertEqual((actual.a, actual.b), (expected_a, expected_b))
                self.assertLessEqual(len(calls) - before, 64)
                self.assertTrue(all(m == n + len(event) for m, _ in calls[before:]))

    def test_cubic_and_quartic_layers_with_sparse_residuals(self):
        for n, degree, initial in ((5, 3, 19), (6, 4, 37)):
            gates, phase = fixture(n, degree)
            plan = compile_weight_iqp(n, gates, initial)
            self.assertIsNotNone(plan)
            engine = Engine(Config(max_seconds=None))
            evaluate = lambda m, p, stats: engine.sum(m, p)
            probabilities = [ExactAmplitude(truth_amplitude(n, phase, y, initial),
                                            2 * n).squared_abs()
                             for y in range(1 << n)]
            events = [{0: 0}, {n - 1: 1}, {0: 1, 2: 0},
                      {i: initial >> i & 1 for i in range(n)}]
            for event in events:
                actual = plan.event(event, evaluate, {})
                expected = [p for y, p in enumerate(probabilities)
                            if all((y >> q & 1) == bit for q, bit in event.items())]
                self.assertEqual((actual.a, actual.b),
                                 (sum((p.a for p in expected), Fraction(0)),
                                  sum((p.b for p in expected), Fraction(0))))
            for output in (0, 1, (1 << n) - 1):
                self.assertEqual(plan.scalar(output, evaluate, {}),
                                 truth_amplitude(n, phase, output, initial))

    def test_width_lift_for_every_boundary_subset(self):
        gates, _ = fixture(6, 4)
        plan = compile_weight_iqp(6, gates, 0)
        width = natural_width(6, plan.background.residual)
        self.assertEqual(width, 1)
        for mask in range(1 << 6):
            count, _, _, doubled = plan._layout(bits(mask))
            self.assertEqual(count, 6 + mask.bit_count())
            self.assertLessEqual(natural_width(count, doubled), 2 * width + 1)

    def test_route_decline_and_cumulative_budget_propagation(self):
        gates, _ = fixture(4, 2)
        plan = compile_weight_iqp(4, gates, 1)
        refuse = lambda *_: None
        self.assertIsNone(plan.scalar(0, refuse, {}))
        self.assertIsNone(plan.event({0: 1}, refuse, {}))
        def budget(*_):
            raise BudgetExceeded("cumulative time exhausted")
        with self.assertRaises(BudgetExceeded):
            plan.scalar(0, budget, {})
        with self.assertRaises(BudgetExceeded):
            plan.event({0: 0}, budget, {})
        self.assertEqual(plan.event({}, budget, {}).a, 1)

    def test_detection_refuses_malformed_or_unsupported_circuits(self):
        gates, _ = fixture(4, 2)
        for candidate in (gates[1:], [("X", 0)] + gates,
                          gates[:4] + [("H", 0)] + gates[4:],
                          gates[:4] + [("CNOT", 0, 1)] + gates[4:],
                          [("H", 0)] * 4 + gates[4:],
                          gates[:-4] + [("H", 0)] * 4):
            self.assertIsNone(compile_weight_iqp(4, candidate, 0))
        self.assertIsNone(compile_weight_iqp(4, gates, 16))
        self.assertIsNone(compile_weight_iqp(0, [], 0))
        self.assertIsNone(compile_weight_iqp(4, [("H", i) for i in range(4)] * 2, 0))

    def test_duplicate_diagonal_terms_cancel_before_detection(self):
        gates, phase = fixture(4, 2)
        gates[4:4] = [("CCZ", 0, 1, 2)] * 2 + [("T", 3), ("TDG", 3)]
        plan = compile_weight_iqp(4, gates, 0)
        self.assertEqual(plan.phase, phase)
        with self.assertRaises(ValueError):
            plan.event({4: 0}, lambda *_: None, {})
        with self.assertRaises(ValueError):
            plan.scalar(-1, lambda *_: None, {})

    def test_width_callback_and_public_exact_sampling_path(self):
        gates, phase = fixture(6, 4)
        plan = compile_weight_iqp(6, gates, 37)
        callback = WidthEliminator(WidthConfig(max_width=3))
        exact = plan.event({0: 1, 2: 0, 5: 1}, callback, {})
        expected = [ExactAmplitude(truth_amplitude(6, phase, y, 37), 12).squared_abs()
                    for y in range(64) if y & 37 == 33]
        self.assertEqual((exact.a, exact.b),
                         (sum((x.a for x in expected), Fraction(0)),
                          sum((x.b for x in expected), Fraction(0))))
        simulator = UnifiedSimulator(6, gates, input_state=37,
                                     config=SimulatorConfig(enable_width_reduction=True,
                                                            width_limit=3))
        self.assertIsNotNone(simulator.weight_iqp)
        outcomes = simulator.sample(64, seed=821)
        self.assertEqual(outcomes, simulator.sample(64, seed=821))
        self.assertTrue(all(simulator.probability(outcome) > 0 for outcome in outcomes))
        self.assertGreater(simulator.engine.stats["weight_iqp_event_hits"], 0)
        self.assertGreater(simulator.engine.stats["weight_iqp_scalar_hits"], 0)
        self.assertEqual(simulator.engine.stats["branches"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
