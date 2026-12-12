"""Classical left Garside normal form for the Artin braid group.

Simple factors are permutations written as bottom-position -> top-label tuples.
For a simple braid a, appending generator i swaps its adjacent bottom entries.
The pair (a,b) is left weighted when no atom starting b can extend a simply.

Background: S. Caruso, Groups Geom. Dyn. 11 (2017), 533–547, §2,
https://ems.press/content/serial-article-files/29827 (starting and finishing
sets and uniqueness of the left normal form). This implementation normalizes
using adjacent atom transfers. It needs no permutation-group package.
"""

from functools import lru_cache


@lru_cache(maxsize=16384)
def _weight(left, right):
    """Move left divisors of right into left while the left factor is simple."""
    a, b = list(left), list(right)
    positions = [0] * len(b)
    for pos, label in enumerate(b):
        positions[label] = pos
    while True:
        for i in range(len(a) - 1):
            # Right multiplication extends a; left multiplication shortens b.
            if a[i] < a[i + 1] and positions[i] > positions[i + 1]:
                j, k = positions[i], positions[i + 1]
                a[i], a[i + 1] = a[i + 1], a[i]
                b[j], b[k] = b[k], b[j]
                positions[i], positions[i + 1] = k, j
                break
        else:
            return tuple(a), tuple(b)


def normal_form(n, word):
    """Return (Delta exponent, tuple of proper positive simple permutations).

    n is the number of strands, including identities. word consists of signed,
    one-based Artin generator indices. The return value is canonical for fixed n.
    """
    if type(n) is not int or n < 1:
        raise ValueError("strand count must be a positive integer")
    letters = tuple(word)
    if any(type(g) is not int or not 0 < abs(g) < n for g in letters):
        raise ValueError("generator index outside the signed Artin alphabet")
    identity = tuple(range(n))
    delta = identity[::-1]
    factors = []
    power = 0
    # sigma_i^-1 = Delta^-1 (Delta sigma_i^-1). Moving each negative
    # Delta to the front conjugates preceding factors, reflecting i to n-i.
    for g in reversed(letters):
        i = abs(g)
        if power % 2:
            i = n - i
        if g > 0:
            factor = list(identity)
        else:
            factor = list(delta)
            power -= 1
        factor[i - 1], factor[i] = factor[i], factor[i - 1]
        factor = tuple(factor)
        if factor != identity:
            factors.append(factor)
    factors.reverse()

    # Every atom transfer strictly decreases the sum of the factor lengths
    # weighted by their positions. Revisit the preceding boundary after each
    # change. Once all adjacent boundaries are left weighted the list is normal.
    i = 0
    while i + 1 < len(factors):
        a, b = _weight(factors[i], factors[i + 1])
        if a == factors[i]:
            i += 1
            continue
        factors[i] = a
        if b == identity:
            factors.pop(i + 1)
        else:
            factors[i + 1] = b
        i = max(0, i - 1)
    leading = 0
    while leading < len(factors) and factors[leading] == delta:
        leading += 1
    return power + leading, tuple(factors[leading:])


def equivalent(n, u, v):
    """Test equality of two signed generator words on the same strands."""
    return normal_form(n, u) == normal_form(n, v)
