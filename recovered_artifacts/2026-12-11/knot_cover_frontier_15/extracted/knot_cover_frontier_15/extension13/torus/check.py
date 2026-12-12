"""Check low-degree torus-knot cover formulas from raw braids and two-generator presentations.

Run with SnapPy, low-index and Regina installed. With no flag, compares exact
results with the shipped JSON. Use --write to regenerate that file.
"""
import argparse
import json
import math
from collections import Counter
from importlib.metadata import version
from pathlib import Path

import regina
import snappy
from sympy import Matrix, ZZ
from sympy.matrices.normalforms import smith_normal_form

HERE = Path(__file__).resolve().parent
# (p, q, maximum degree, also verify via the standard closed braid exterior)
EXAMPLES = [(2, 3, 3, True), (3, 5, 5, True), (4, 9, 3, True),
            (9, 25, 5, True), (5, 7, 7, True), (7, 11, 7, True),
            (7, 13, 7, True), (11, 13, 7, True), (25, 49, 7, False)]


def least_prime(n):
    if type(n) is not int or n < 2:
        raise ValueError('least_prime expects an integer greater than one')
    for k in range(2, math.isqrt(n) + 1):
        if n % k == 0:
            return k
    return n


def oriented_parameters(p, q):
    if math.gcd(p, q) != 1:
        raise ValueError('torus knot parameters must be coprime')
    a, b = least_prime(p), least_prime(q)
    return (p, q, a, b) if a < b else (q, p, b, a)


def cyclic_factors(p, q, d):
    """Invariant factors of the connected cyclic cover, for any d."""
    u, v = math.gcd(d, p), math.gcd(d, q)
    left, right = [p//u] * (v-1), [q//v] * (u-1)
    size = max(len(left), len(right))
    left = [1]*(size-len(left)) + left
    right = [1]*(size-len(right)) + right
    # p and q are coprime, so combine coprime prime-power summands from the right.
    torsion = [x*y for x, y in zip(left, right) if x*y > 1]
    return torsion + [0]*(1+(u-1)*(v-1))


def cycle_types(total, allowed, maximum):
    """Partitions describing cycle lengths of permutations with x^p=1."""
    if total == 0:
        yield ()
        return
    for k in allowed:
        if k <= min(maximum, total):
            for tail in cycle_types(total-k, allowed, k):
                yield (k,) + tail


def first_noncyclic_spectrum(p, q):
    p, q, _, b = oriented_parameters(p, q)
    spectra = Counter()
    allowed = [k for k in range(1,b+1) if p % k == 0]
    for cycles in cycle_types(b, allowed, b):
        k = len(cycles)
        denominator = math.prod(length**count * math.factorial(count)
                                for length, count in Counter(cycles).items())
        conjugacy_size = math.factorial(b)//denominator
        multiplicity = 1 if k == b else conjugacy_size//b
        # Lifted graph has k+1 vertices and b edges. Each distinct x-vertex
        # gives one linear relation; its parallel edges repeat that relation.
        matrix = Matrix.zeros(k, k+1)
        for i, length in enumerate(cycles):
            matrix[i,i] = p//length
            matrix[i,k] = -(q//b)
        smith = smith_normal_form(matrix, domain=ZZ)
        torsion = [abs(int(smith[i,i])) for i in range(k) if abs(smith[i,i]) > 1]
        spectra[tuple(torsion + [0]*(1+b-k))] += multiplicity
    return [[list(factors), count] for factors, count in sorted(spectra.items())]


def histogram(factors):
    return [[list(ds), freq] for ds, freq in sorted(Counter(map(tuple, factors)).items())]


def regina_spectrum(group, d):
    entries = []
    for subgroup in group.enumerateCovers(d):
        h = subgroup.abelianisation()
        factors = [int(str(h.invariantFactor(i))) for i in range(h.countInvariantFactors())]
        entries.append(factors + [0]*h.rank())
    return histogram(entries)


def snappy_spectrum(exterior, d):
    covers = exterior.covers(d, method='low_index', cover_type='all')
    return histogram([int(i) for i in c.homology().elementary_divisors()] for c in covers)


def run():
    data = []
    for p, q, max_degree, test_braid in EXAMPLES:
        _, _, first_h1, first_multiple = oriented_parameters(p, q)
        group = regina.GroupPresentation(2, [f'a^{p}b^-{q}'])
        # (s_1 ... s_{m-1})^n closes to T(m,n); using m=min(p,q) saves crossings.
        m, n = sorted((p, q))
        braid = [m, list(range(1, m))*n]
        exterior = snappy.Link(braid_closure=braid[1]).exterior(with_hyperbolic_structure=False) if test_braid else None
        records = []
        for d in range(2, max_degree + 1):
            spec = regina_spectrum(group, d)
            if exterior is not None and snappy_spectrum(exterior, d) != spec:
                raise AssertionError(f'degree {d} implementations differ on T({p},{q})')
            if d < first_multiple and spec != [[cyclic_factors(p, q, d), 1]]:
                raise AssertionError((p, q, d, spec))
            count = sum(row[1] for row in spec)
            if d == first_multiple and spec != first_noncyclic_spectrum(p, q):
                raise AssertionError('first noncyclic spectrum differs from cycle-type formula')
            if d == first_multiple and count < 2:
                raise AssertionError('expected a noncyclic cover in addition to the cyclic cover')
            if d <= first_h1 and (spec == [[[0], 1]]) != (d < first_h1):
                raise AssertionError('first separation degree mismatch')
            records.append({'degree': d, 'covers': count, 'spectrum': spec})
        cyclic_audit = []
        if exterior is not None:
            for d in range(2, 16):
                covers = exterior.covers(d, cover_type='cyclic')
                actual = [list(map(int, c.homology().elementary_divisors())) for c in covers]
                if actual != [cyclic_factors(p, q, d)]:
                    raise AssertionError(('cyclic', p, q, d, actual))
                cyclic_audit.append({'degree': d, 'factors': actual[0]})
        data.append({'p': p, 'q': q, 'first_homology_distinction_theorem': first_h1,
                     'first_cover_count_distinction_theorem': first_multiple,
                     'also_verified_from_raw_braid': test_braid, 'observations': records, 'cyclic_checks': cyclic_audit})
    return {'versions': {k: version(k) for k in ('regina', 'snappy', 'spherogram', 'low-index', 'sympy')},
            'observations': data}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    data = run()
    output = HERE/'checks.json'
    if args.write:
        output.write_text(json.dumps(data, indent=2)+'\n')
    elif data != json.loads(output.read_text()):
        raise ValueError('observations differ from the saved record')
    n = sum(len(x['observations']) for x in data['observations'])
    raw = sum(len(x['observations']) for x in data['observations'] if x['also_verified_from_raw_braid'])
    print(f'{n} enumerated spectra, {raw} also reconstructed from braid exteriors')


if __name__ == '__main__':
    main()
