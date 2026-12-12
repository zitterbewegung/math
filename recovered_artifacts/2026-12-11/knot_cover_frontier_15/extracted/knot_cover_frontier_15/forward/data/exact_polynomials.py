"""Full knot Jones polynomial via an integer Laurent-polynomial bracket transfer."""
from collections import Counter, defaultdict
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
from alexander import coefficients
from bracket_certify import validate
from frontier import closure_loops, join_bottom


def _add_scaled(target, source, shift, sign):
    for power, coeff in source.items():
        target[power + shift] += sign * coeff


def jones_vector(braid):
    """Return [lo, hi, coefficients lo..hi] in t=A^-4, V(unknot)=1."""
    validate(braid)
    n, word = braid
    identity = tuple(range(n, 2 * n)) + tuple(range(n))
    states = {identity: {0: 1}}
    writhe = 0
    for letter in word:
        sign = 1 if letter > 0 else -1
        writhe += sign
        bottom = n + abs(letter) - 1
        updated = defaultdict(Counter)
        for pairing, polynomial in states.items():
            _add_scaled(updated[pairing], polynomial, sign, 1)
            joined, loop = join_bottom(pairing, bottom, bottom + 1)
            if loop:
                for delta_power in (-2, 2):
                    _add_scaled(updated[joined], polynomial, -sign + delta_power, -1)
            else:
                _add_scaled(updated[joined], polynomial, -sign, 1)
        states = updated
    normalized = Counter()
    for pairing, polynomial in states.items():
        exponent = closure_loops(pairing, n) - 1
        sign = -1 if (exponent + writhe) % 2 else 1
        for k in range(exponent + 1):
            power = 4 * k - 2 * exponent - 3 * writhe
            _add_scaled(normalized, polynomial, power, sign * comb(exponent, k))
    if any(power % 4 for power, coeff in normalized.items() if coeff):
        raise ValueError('nonintegral Jones degree for knot')
    jones = {-power // 4: coeff for power, coeff in normalized.items() if coeff}
    low, high = min(jones), max(jones)
    return [low, high] + [jones.get(k, 0) for k in range(low, high + 1)]


def alexander_vector(braid):
    """Normalize lowest degree to zero and value at one to +1."""
    validate(braid)
    values = coefficients(braid)
    return [0, len(values) - 1] + values
