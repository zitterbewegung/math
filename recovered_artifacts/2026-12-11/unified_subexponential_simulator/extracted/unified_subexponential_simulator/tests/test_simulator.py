"""Independent gate-level checks of the complete public simulator."""
import itertools
import math
import random
import unittest
from fractions import Fraction

import numpy as np

from unified_qsim import (BudgetExceeded, Circuit, ExactReal,
                          SimulatorConfig, UnifiedSimulator)
from unified_qsim.ir import constrain
from unified_qsim.values import exact_bernoulli


def dense_state(n, gates, input_state=0):
    """Independent direct matrix action, with no phase-polynomial routines."""
    vector = np.zeros(1 << n, dtype=complex)
    vector[input_state] = 1
    for gate in gates:
        name, *q = gate
        if name == "CX":
            name = "CNOT"
        out = np.zeros_like(vector)
        if name == "H":
            for x in range(1 << n):
                a = (x >> q[0]) & 1
                out[x & ~(1 << q[0])] += vector[x] / math.sqrt(2)
                out[x | (1 << q[0])] += (-1 if a else 1) * vector[x] / math.sqrt(2)
        elif name in {"X", "Y", "CNOT", "CCX", "SWAP"}:
            for x in range(1 << n):
                target, factor = x, 1
                if name in {"X", "Y"}:
                    target ^= 1 << q[0]
                    if name == "Y":
                        factor = -1j if (x >> q[0]) & 1 else 1j
                elif name == "CNOT" and (x >> q[0]) & 1:
                    target ^= 1 << q[1]
                elif name == "CCX" and all((x >> j) & 1 for j in q[:2]):
                    target ^= 1 << q[2]
                elif name == "SWAP" and ((x >> q[0]) ^ (x >> q[1])) & 1:
                    target ^= (1 << q[0]) | (1 << q[1])
                out[target] += factor * vector[x]
        else:
            angle = {"Z": math.pi, "S": math.pi / 2, "SDG": -math.pi / 2,
                     "T": math.pi / 4, "TDG": -math.pi / 4,
                     "CZ": math.pi, "CCZ": math.pi, "MCZ": math.pi}[name]
            for x in range(1 << n):
                out[x] = vector[x] * (np.exp(1j * angle) if all((x >> j) & 1 for j in q) else 1)
        vector = out
    return vector


class SimulatorTests(unittest.TestCase):
    def test_irrational_probability_and_global_phase(self):
        sim = UnifiedSimulator(Circuit(1).h(0).t(0).h(0))
        self.assertEqual(sim.probability(0), ExactReal(Fraction(1, 2), Fraction(1, 4)))
        self.assertEqual(sim.probability(1), ExactReal(Fraction(1, 2), Fraction(-1, 4)))
        self.assertEqual(sim.z_expectation([0]), ExactReal(0, Fraction(1, 2)))
        y = UnifiedSimulator(Circuit(1).y(0))
        self.assertEqual(y.amplitude(1).coefficients, (0, 0, 1, 0))

    def test_random_circuits_complete_distributions(self):
        rng = random.Random(20261210)
        one = ["H", "H", "X", "Y", "Z", "S", "SDG", "T", "TDG"]
        comparisons = 0
        for n in range(1, 7):
            for case in range(10):
                gates = []
                for _ in range(20):
                    arity = rng.randrange(1, min(3, n) + 1)
                    name = rng.choice(one if arity == 1 else ["CNOT", "CZ", "SWAP"] if arity == 2 else ["CCZ", "CCX"])
                    gates.append((name, *rng.sample(range(n), arity)))
                initial = rng.randrange(1 << n)
                reference = dense_state(n, gates, initial)
                sim = UnifiedSimulator(n, gates, input_state=initial)
                total = ExactReal()
                for x, expected in enumerate(reference):
                    self.assertLess(abs(sim.amplitude(x).to_complex() - expected), 2e-12,
                                    msg=f"n={n}, case={case}, x={x}")
                    p = sim.probability(x)
                    self.assertLess(abs(float(p) - abs(expected) ** 2), 2e-12)
                    total += p
                    comparisons += 1
                self.assertEqual(total, ExactReal(1))
                for _ in range(3):
                    wires = rng.sample(range(n), rng.randrange(n + 1))
                    event = {q: rng.randrange(2) for q in wires}
                    expected = sum(abs(a) ** 2 for x, a in enumerate(reference)
                                   if all(((x >> q) & 1) == b for q, b in event.items()))
                    self.assertLess(abs(float(sim.event_probability(event)) - expected), 3e-12)
                wires = rng.sample(range(n), rng.randrange(n + 1))
                expected = sum(abs(a) ** 2 * (-1) ** sum((x >> q) & 1 for q in wires)
                               for x, a in enumerate(reference))
                self.assertLess(abs(float(sim.z_expectation(wires)) - expected), 3e-12)
        self.assertEqual(comparisons, 1260)

    def test_affine_T_expansion_and_higher_degree(self):
        circuit = Circuit(7)
        for q in range(7):
            circuit.h(q)
        for q in range(1, 7):
            circuit.cx(q, 0)
        circuit.t(0).mcz(0, 1, 2, 3, 4)
        for q in range(7):
            circuit.h(q)
        ref = dense_state(7, circuit.gates)
        sim = UnifiedSimulator(circuit)
        for x, expected in enumerate(ref):
            self.assertLess(abs(sim.amplitude(x).to_complex() - expected), 2e-12)

    def test_large_clifford_without_statevector(self):
        circuit = Circuit(128).h(0)
        for q in range(1, 128):
            circuit.cx(0, q)
        sim = UnifiedSimulator(circuit)
        self.assertEqual(sim.probability(0).as_fraction(), Fraction(1, 2))
        self.assertEqual(sim.probability((1 << 128) - 1).as_fraction(), Fraction(1, 2))
        self.assertEqual(sim.event_probability({127: 1}).as_fraction(), Fraction(1, 2))
        self.assertEqual(sim.event_probability({0: 1, 127: 0}).as_fraction(), 0)
        self.assertEqual(set(sim.sample(32, seed=21)), {0, (1 << 128) - 1})
        self.assertEqual(sim.stats()["contraction"]["branches"], 0)

    def test_sampling_seed_support_and_algebraic_draw(self):
        sim = UnifiedSimulator(Circuit(2).h(0).t(0).h(0).cx(0, 1))
        first = sim.sample(1000, seed=17)
        self.assertEqual(first, sim.sample(1000, seed=17))
        self.assertEqual(set(first), {0, 3})
        # A distributional smoke test; correctness comes from exact conditional identities.
        self.assertLess(abs(first.count(0) / len(first) - float(sim.probability(0))), 0.05)
        rng = random.Random(1)
        self.assertFalse(exact_bernoulli(0, rng))
        self.assertTrue(exact_bernoulli(1, rng))

    def test_exact_comparisons(self):
        for a, b in itertools.product(range(-6, 7), repeat=2):
            value = ExactReal(Fraction(a, 7), Fraction(b, 11))
            expected = a / 7 + b * math.sqrt(2) / 11
            self.assertEqual(value.sign(), (expected > 0) - (expected < 0))
            if value.sign():
                self.assertEqual(value / value, ExactReal(1))

    def test_affine_constraint_normalization(self):
        self.assertIsNone(constrain(2, {}, [(1, 0), (1, 1)]))
        self.assertEqual(constrain(3, {}, [(3, 1), (6, 0)])[0], 1)
        for n in range(5):
            sim = UnifiedSimulator(n, [])
            self.assertEqual(sim.probability(0), ExactReal(1))
            self.assertEqual(sim.event_probability({}), ExactReal(1))

    def test_validation_and_budget_refusal(self):
        for gate in [("RZ", 0), ("M", 0), ("CNOT", 0, 0), ("H", 3), ("CCZ", 0, 1)]:
            with self.assertRaises(ValueError):
                UnifiedSimulator(3, [gate])
        with self.assertRaises(ValueError):
            UnifiedSimulator(1, [], input_state=2)
        with self.assertRaises(ValueError):
            SimulatorConfig(max_query_cache=-1)
        with self.assertRaises(BudgetExceeded):
            UnifiedSimulator(1, [("H", 0), ("H", 0)],
                             config=SimulatorConfig(enable_algebra=False, max_path_variables=1))
        with self.assertRaises(BudgetExceeded):
            UnifiedSimulator(30, []).probabilities()
        sim = UnifiedSimulator(Circuit(2).h(0).cx(0, 1))
        with self.assertRaises(ValueError):
            sim.event_probability({2: 0})
        with self.assertRaises(ValueError):
            sim.probability(-1)
        with self.assertRaises(ValueError):
            sim.sample(-1)


if __name__ == "__main__":
    unittest.main()
