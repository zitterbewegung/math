"""Independent exact statevector tests of the combined coherent compiler.

The oracle applies gate matrices directly. It does not use the phase compiler,
contraction rules, algebraic inverse, exact-value conversion, or production
cyclotomic multiplication. All comparisons use integer coefficient tuples.
"""
from fractions import Fraction
from itertools import product
from random import Random
import unittest

from unified_qsim import SimulatorConfig, UnifiedSimulator
from unified_qsim.values import ExactReal, exact_bernoulli
from unified_qsim.vendor.loader import load_module


ZERO = (0, 0, 0, 0)
ONE = (1, 0, 0, 0)
ROOT_TWO = (0, 1, 0, -1)


def plus(a, b):
    return tuple(x + y for x, y in zip(a, b))


def negate(a):
    return tuple(-x for x in a)


def times(a, b):
    # Direct degree-six polynomial multiplication, then w^4=-1 reduction.
    coefficients = [0] * 7
    for i in range(4):
        for j in range(4):
            coefficients[i + j] += a[i] * b[j]
    for power in range(6, 3, -1):
        coefficients[power - 4] -= coefficients[power]
    return tuple(coefficients[:4])


def rotate(a, exponent):
    out = ZERO
    for power, coefficient in enumerate(a):
        degree = (power + exponent) % 8
        term = [0] * 4
        term[degree % 4] = coefficient if degree < 4 else -coefficient
        out = plus(out, tuple(term))
    return out


def conjugate(a):
    out = ZERO
    for power, coefficient in enumerate(a):
        out = plus(out, rotate((coefficient, 0, 0, 0), -power))
    return out


def sqrt_scale(a, exponent):
    for _ in range(exponent):
        a = times(a, ROOT_TWO)
    return a


def matrix_reference(n, gates, input_state=0):
    state = [ZERO for _ in range(1 << n)]
    state[input_state] = ONE
    exponent = 0
    angles = {"Z": 4, "S": 2, "SDG": 6, "T": 1, "TDG": 7}
    for name, *q in gates:
        if name == "H":
            bit = 1 << q[0]
            out = state.copy()
            for x in range(1 << n):
                if not x & bit:
                    out[x] = plus(state[x], state[x | bit])
                    out[x | bit] = plus(state[x], negate(state[x | bit]))
            state, exponent = out, exponent + 1
        elif name in {"X", "Y", "CNOT", "CX", "CCX", "SWAP"}:
            out = [ZERO for _ in state]
            for x, amplitude in enumerate(state):
                y = x
                if name == "SWAP":
                    if ((x >> q[0]) ^ (x >> q[1])) & 1:
                        y ^= (1 << q[0]) | (1 << q[1])
                elif name in {"X", "Y"}:
                    y ^= 1 << q[0]
                    if name == "Y":
                        amplitude = rotate(amplitude, 6 if x >> q[0] & 1 else 2)
                elif all(x >> control & 1 for control in q[:-1]):
                    y ^= 1 << q[-1]
                out[y] = amplitude
            state = out
        elif name in angles:
            bit = 1 << q[0]
            state = [rotate(value, angles[name]) if x & bit else value
                     for x, value in enumerate(state)]
        elif name in {"CZ", "CCZ", "MCZ"}:
            mask = sum(1 << wire for wire in q)
            state = [negate(value) if x & mask == mask else value
                     for x, value in enumerate(state)]
        else:
            raise AssertionError(f"oracle does not support {name}")
    norm = ZERO
    for value in state:
        norm = plus(norm, times(value, conjugate(value)))
    if norm != (1 << exponent, 0, 0, 0):
        raise AssertionError("independent reference failed normalization")
    return state, exponent


def reference_mass(state, exponent, event=(), z_wires=()):
    total = ZERO
    for x, amplitude in enumerate(state):
        if any((x >> q & 1) != bit for q, bit in event):
            continue
        square = times(amplitude, conjugate(amplitude))
        if sum(x >> q & 1 for q in z_wires) % 2:
            square = negate(square)
        total = plus(total, square)
    if total[2] or total[1] != -total[3]:
        raise AssertionError("oracle probability is not real")
    return (Fraction(total[0], 1 << exponent),
            Fraction(total[1], 1 << exponent))


def hidden_window(seed=1):
    # Only the fixture generator sees the hidden linear transformation. The
    # simulator receives ordinary gates, without dimensions or certificates.
    algebra = load_module("algebra")
    hidden = load_module("hidden")
    n, f = load_module("shared").family(1)
    f = hidden.transform(f, hidden.random_basis(n, Random(seed)))
    diagonal = [({1: "Z", 2: "CZ", 3: "CCZ"}[t.bit_count()], *algebra.bits(t))
                for t in sorted(f) if t]
    h = [("H", q) for q in range(n)]
    return n, h, diagonal


class CoherentIntegrationTests(unittest.TestCase):
    def check_complete(self, n, gates, input_state=0, expected_windows=None):
        reference, exponent = matrix_reference(n, gates, input_state)
        sim = UnifiedSimulator(n, gates, input_state=input_state,
                               config=SimulatorConfig(max_seconds=120.0))
        if expected_windows is not None:
            self.assertEqual(sim.ir.metadata["algebra_windows"], expected_windows)
        total_a = total_b = Fraction(0)
        for outcome, expected in enumerate(reference):
            actual = sim.amplitude(outcome)
            common = max(exponent, actual.sqrt2_exponent)
            self.assertEqual(sqrt_scale(actual.coefficients, common - actual.sqrt2_exponent),
                             sqrt_scale(expected, common - exponent),
                             (n, input_state, outcome))
            probability = sim.probability(outcome)
            target = reference_mass(reference, exponent,
                                    tuple((q, outcome >> q & 1) for q in range(n)))
            self.assertEqual((probability.a, probability.b), target)
            total_a += probability.a
            total_b += probability.b
        self.assertEqual((total_a, total_b), (Fraction(1), Fraction(0)))
        rng = Random(7101)
        for _ in range(12):
            event = {q: rng.randrange(2) for q in range(n) if rng.randrange(2)}
            actual = sim.event_probability(event)
            self.assertEqual((actual.a, actual.b),
                             reference_mass(reference, exponent, tuple(event.items())))
        for wires in ((), tuple(range(n)), tuple(range(0, n, 2))):
            actual = sim.z_expectation(wires)
            self.assertEqual((actual.a, actual.b),
                             reference_mass(reference, exponent, z_wires=wires))
        return sim

    def test_window_with_complex_boundaries_and_entangled_input(self):
        n, h, d = hidden_window(948)
        gates = [("H", 0), ("CNOT", 0, 5), ("T", 5), ("S", 1),
                 ("H", 3), ("Y", 4)] + h + d + h
        gates += [("CNOT", 2, 5), ("T", 0), ("S", 3), ("H", 1),
                  ("CCX", 1, 3, 5), ("H", 5), ("SWAP", 0, 4), ("TDG", 2)]
        self.check_complete(n + 1, gates, input_state=0b100101, expected_windows=1)

    def test_overlapping_windows_preserve_coherence(self):
        _, h, d = hidden_window(17)
        _, _, e = hidden_window(19)
        second_h = [(name, q + 1) for name, q in h]
        second_d = [(gate[0], *(q + 1 for q in gate[1:])) for gate in e]
        gates = [("H", 0), ("CNOT", 0, 5)] + h + d + h
        gates += [("CNOT", 3, 0)] + second_h + second_d + second_h
        gates += [("T", 3), ("H", 0), ("CNOT", 4, 0), ("H", 5)]
        self.check_complete(6, gates, input_state=37, expected_windows=2)

    def test_shared_hadamard_boundary_and_nonzero_input(self):
        n, h, d = hidden_window(101)
        self.check_complete(n, h + d + h + d + h, input_state=19, expected_windows=1)

    def test_global_phase_and_irrational_probabilities(self):
        gates = [("Y", 0), ("X", 0), ("H", 1), ("T", 1), ("H", 1),
                 ("CNOT", 1, 2), ("S", 2), ("H", 2), ("TDG", 0)]
        sim = self.check_complete(3, gates, input_state=0, expected_windows=0)
        probability = sim.event_probability({1: 0})
        self.assertEqual((probability.a, probability.b),
                         (Fraction(1, 2), Fraction(1, 4)))

    def test_fully_hidden_noncommuting_algebra_scalar_integration(self):
        source = load_module("families").coupled_gf4(2, seed=241, scramble=True)
        algebra = load_module("algebra")
        h = [("H", q) for q in range(source.n)]
        d = [({1: "Z", 2: "CZ", 3: "CCZ"}[t.bit_count()], *algebra.bits(t))
             for t in sorted(source.f) if t]
        # Disable window rewrites to exercise the same certificate as a scalar
        # contraction rule inside the common engine, rather than the frontend.
        sim = UnifiedSimulator(source.n, h + d + h,
                               config=SimulatorConfig(enable_windows=False, max_seconds=120.0))
        state, exponent = matrix_reference(source.n, h + d + h)
        for outcome in (0, 1, 17, 511, 1023):
            actual = sim.amplitude(outcome)
            common = max(exponent, actual.sqrt2_exponent)
            self.assertEqual(sqrt_scale(actual.coefficients, common - actual.sqrt2_exponent),
                             sqrt_scale(state[outcome], common - exponent))
        self.assertGreater(sim.engine.stats["closure_hits"], 0)

    def test_exact_conditional_sampling_law_on_all_prefixes(self):
        gates = [("H", 0), ("T", 0), ("H", 0), ("CNOT", 0, 1),
                 ("H", 2), ("CCZ", 0, 1, 2), ("T", 2), ("H", 2)]
        sim = self.check_complete(3, gates)
        for length in range(3):
            for values in product((0, 1), repeat=length):
                event = dict(enumerate(values))
                parent = sim.event_probability(event)
                zero = sim.event_probability(event | {length: 0})
                one = sim.event_probability(event | {length: 1})
                self.assertEqual((zero + one).a, parent.a)
                self.assertEqual((zero + one).b, parent.b)
                if parent > 0:
                    ratio = zero / parent
                    self.assertTrue(0 <= ratio <= 1)
                    self.assertEqual((ratio * parent).a, zero.a)
                    self.assertEqual((ratio * parent).b, zero.b)
        support = {x for x in range(8) if sim.probability(x) > 0}
        self.assertTrue(set(sim.sample(128, seed=913)) <= support)

    def test_exact_bernoulli_refines_an_irrational_boundary(self):
        class Bits:
            def __init__(self, words):
                self.words, self.calls = iter(words), 0
            def getrandbits(self, count):
                self.calls += 1
                if count != 32:
                    raise AssertionError("unexpected bit width")
                return next(self.words)

        p = ExactReal(Fraction(1, 2), Fraction(1, 4))
        # floor(2^32*(2+sqrt(2))/4), independently fixed decimal interval.
        boundary = 3665983897
        below, above = Bits([boundary, 0]), Bits([boundary, (1 << 32) - 1])
        self.assertTrue(exact_bernoulli(p, below))
        self.assertFalse(exact_bernoulli(p, above))
        self.assertEqual((below.calls, above.calls), (2, 2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
