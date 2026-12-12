"""Find the least connected-cover homology separation degree for two torus knots.

Usage: python pair_degree.py 6 5 12 5
Use (1,1) for the unknot. Signed parameters include spatial mirror images.
A null degree represents equality of the cover spectra in every degree.
"""
import argparse
from dataclasses import dataclass
import json
import math


def least_factor(n):
    if n % 2 == 0:
        return 2
    for k in range(3, math.isqrt(n) + 1, 2):
        if n % k == 0:
            return k
    return n


@dataclass(frozen=True)
class Parameters:
    low_side: int
    high_side: int
    low_prime: int
    high_prime: int


def absolute_type(pair):
    if type(pair) not in (list, tuple) or len(pair) != 2 or any(type(x) is not int for x in pair):
        raise ValueError('provide two integer torus parameters')
    p, q = map(abs, pair)
    if math.gcd(p, q) != 1:
        raise ValueError('torus parameters must be coprime for a knot')
    return None if 1 in (p, q) else tuple(sorted((p, q)))


def parameters(canonical):
    if canonical is None:
        return None
    p, q = canonical
    a, b = least_factor(p), least_factor(q)
    return Parameters(p, q, a, b) if a < b else Parameters(q, p, b, a)


def prime_factors_below(n, bound):
    """Yield distinct prime factors strictly below the bound by exact trial division."""
    k = 2
    while k*k <= n and k < bound:
        if n % k == 0:
            yield k
            while n % k == 0:
                n //= k
        k = 3 if k == 2 else k+2
    if 1 < n < bound:
        yield n


def first_gcd_difference_until(p1, p2, bound):
    """Find the least d<bound with gcd(d,p1) != gcd(d,p2), or return bound."""
    common = math.gcd(p1, p2)
    # The remaining cofactors are coprime. Their prime factors are exactly the
    # primes with unequal input valuations, including those dividing common.
    best = bound
    for cofactor in (p1//common, p2//common):
        for prime in prime_factors_below(cofactor, best):
            common_part, power = common, prime
            while common_part % prime == 0 and power < best:
                common_part //= prime
                power *= prime
            best = min(best, power)
    return best


def rank_one_group(knot, degree):
    """The unique rank-one group at relevant degrees. Compress repeated factors."""
    summands = []
    if knot is not None:
        if degree > knot.high_prime:
            raise ValueError('degree is outside the rank-one uniqueness proof')
        if degree == knot.high_prime:
            order, copies = knot.low_side, degree - 1
        else:
            order, copies = knot.high_side, math.gcd(degree, knot.low_side) - 1
        if copies:
            summands.append({'order': order, 'copies': copies})
    return {'free_rank': 1, 'finite_cyclic_factors': summands}


def compare(left, right):
    """Return the first separating degree and its two unique rank-one H1 groups."""
    left_type, right_type = absolute_type(left), absolute_type(right)
    if left_type == right_type:
        return {'degree': None, 'reason': 'same absolute torus type', 'rank_one_groups': None}
    x, y = parameters(left_type), parameters(right_type)
    if x is None or y is None:
        degree = (y if x is None else x).low_prime
        reason = 'unknot comparison'
    elif x.low_prime != y.low_prime:
        degree = min(x.low_prime, y.low_prime)
        reason = 'different least parameter primes'
    elif x.high_side != y.high_side:
        degree = x.low_prime
        reason = 'different opposite parameters at the common least prime'
    else:
        degree = first_gcd_difference_until(x.low_side, y.low_side, x.high_prime)
        reason = ('first noncyclic degree' if degree == x.high_prime
                  else 'first differing prime power below the first noncyclic degree')
    groups = [rank_one_group(k, degree) for k in (x, y)]
    if groups[0] == groups[1]:
        raise ArithmeticError('distinct rank-one groups expected')
    return {'degree': degree, 'reason': reason, 'rank_one_groups': groups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parameters', type=int, nargs=4, metavar=('P', 'Q', 'R', 'S'))
    args = parser.parse_args()
    try:
        result = compare(args.parameters[:2], args.parameters[2:])
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
