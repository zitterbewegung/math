"""Independent finite checks of the two readout formulas in Theorem 1."""
from fractions import Fraction
from itertools import combinations
from math import isqrt
from random import Random

from verify import add_walsh_shift, brute_gap, evaluate, quadratic_gap, toggle


def parity_bias(terms, n, mask):
    """Interpolate the degree-two derivative from zero, units and pairs."""
    def derivative(x):
        return evaluate(terms, x) ^ evaluate(terms, x ^ mask)

    constant = derivative(0)
    polynomial = {0} if constant else set()
    singles = [derivative(1 << i) for i in range(n)]
    for i, value in enumerate(singles):
        if value ^ constant:
            polynomial.add(1 << i)
    for i, j in combinations(range(n), 2):
        pair = (1 << i) | (1 << j)
        if derivative(pair) ^ singles[i] ^ singles[j] ^ constant:
            polynomial.add(pair)
    return Fraction(quadratic_gap(n, polynomial), 1 << n)


def exact_event(rows, b, biases):
    result = 0
    for t in range(1 << len(rows)):
        mask = 0
        for i, row in enumerate(rows):
            if t & (1 << i):
                mask ^= row
        sign = 1 - 2 * ((b & t).bit_count() % 2)
        result += sign * biases[mask]
    return result / (1 << len(rows))


def check_readouts():
    rng = Random(142315)
    n = 6
    rows = [0b110011, 0b011110, 0b000111]
    parity_checks = event_checks = 0
    for _ in range(10):
        terms = {m for m in range(1 << n)
                 if m.bit_count() <= 3 and rng.randrange(2)}
        probabilities = [
            Fraction(brute_gap(n, add_walsh_shift(terms, y))**2, 1 << (2*n))
            for y in range(1 << n)
        ]
        biases = [parity_bias(terms, n, a) for a in range(1 << n)]
        for a, bias in enumerate(biases):
            expected = sum(p * (1 - 2 * ((y & a).bit_count() % 2))
                           for y, p in enumerate(probabilities))
            assert bias == expected
            parity_checks += 1
        for b in range(1 << len(rows)):
            expected = sum(p for y, p in enumerate(probabilities)
                           if all((row & y).bit_count() % 2 == ((b >> i) & 1)
                                  for i, row in enumerate(rows)))
            assert exact_event(rows, b, biases) == expected
            event_checks += 1
    return parity_checks, event_checks


def count_circuit(a, gates):
    accepting = 0
    for x in range(1 << a):
        bits = [(x >> i) & 1 for i in range(a)]
        for op, i, j in gates:
            bits.append((1 ^ bits[i]) if op == 'not' else (bits[i] & bits[j]))
        accepting += bits[-1]
    return accepting


def counting_cubic(a, gates):
    g = len(gates)
    terms = set()
    for j, (op, u, v) in enumerate(gates):
        multiplier = 1 << (a + g + j)
        toggle(terms, multiplier | (1 << (a + j)))
        if op == 'not':
            toggle(terms, multiplier)
            toggle(terms, multiplier | (1 << u))
        else:
            toggle(terms, multiplier | (1 << u) | (1 << v))
    final = 1 << (a + 2*g)
    toggle(terms, final)
    toggle(terms, final | (1 << (a + g - 1)))
    return a + 2*g + 1, terms


def check_counting():
    rng = Random(16302)
    # Two controls ensure zero and full acceptance counts are tested as well.
    contradiction = [('not', 0, 0), ('and', 0, 3)]
    circuits = [contradiction, contradiction + [('not', 4, 0)]]
    a = 3
    for _ in range(24):
        gates = []
        for j in range(rng.randrange(1, 5)):
            gates.append((rng.choice(['and','not']),
                          rng.randrange(a+j), rng.randrange(a+j)))
        circuits.append(gates)
    counts = set()
    for gates in circuits:
        n, terms = counting_cubic(a, gates)
        assert max(term.bit_count() for term in terms) <= 3
        k = count_circuit(a, gates)
        gap = brute_gap(n, terms)
        assert gap == k * (1 << (len(gates)+1))
        probability = Fraction(gap**2, 1 << (2*n))
        square = probability * (1 << (2*(a+len(gates))))
        assert square.denominator == 1 and isqrt(square.numerator) == k
        counts.add(k)
    return len(circuits), sorted(counts)


if __name__ == '__main__':
    parities, events = check_readouts()
    print('Exact output parity comparisons:', parities)
    print('Exact three-linear-readout event comparisons:', events)
    cases, counts = check_counting()
    print('Counting reductions checked:', cases)
    print('Distinct counts recovered:', counts)
    print('All comparisons passed exactly.')
