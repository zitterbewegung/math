"""Checks with independently retained hidden basis and direct rank enumeration."""
from itertools import combinations
from time import perf_counter
from random import Random

from check_extension import make_family, pullback_basis
from geometry import slices, contract
from radical_decoder import combine, span
from derivation_polynomial import identity_private_space, private_space
from fast_basis import fast_transform
from fibre import random_basis


def frobenius_example(seed):
    # t^4+t^2+1=(t^2+t+1)^2, giving a nonsemisimple repeated-root pencil.
    d, n = 4, 10
    f = set()
    for i in range(d):
        f.add(1 | (1 << (2+i)) | (1 << (2+d+i)))
        targets = [i+1] if i+1 < d else [0, 2]
        for j in targets:
            f.add(2 | (1 << (2+i)) | (1 << (2+d+j)))
    cols = random_basis(n, Random(seed))
    return n, fast_transform(f, cols), [pullback_basis(cols)[2:]]


def same(first, second):
    return len(span(first)) == len(span(second)) == len(span(first + second))


def nonidentifiable_four_space():
    # The elements 0, 1, t, 1+t use t²=t+1; addition is XOR.
    def mul(a, b):
        table = ((0,0,0,0), (0,1,2,3), (0,2,3,1), (0,3,1,2))
        return table[a][b]

    def trace(a):
        return a ^ mul(a,a)

    def dot(normal, v):
        return (mul(normal[0], v & 3) ^ mul(normal[1], (v >> 2) & 3)
                ^ mul(normal[2], v >> 4))

    f = set()
    for i, j, k in combinations(range(6), 3):
        if len({i//2, j//2, k//2}) == 3:
            value = mul(mul(1 << (i % 2), 1 << (j % 2)), 1 << (k % 2))
            if trace(value):
                f.add((1 << i) | (1 << j) | (1 << k))
    t = slices(f, 6)
    assert all(len(span(contract(t, x))) == 4 for x in range(1,64))
    witnesses = set()
    for a in range(1,64):
        normal = [a & 3, (a >> 2) & 3, a >> 4]
        pivot = next(k for k in range(3) if normal[k])
        if normal[pivot] != 1:
            continue
        points = tuple(x for x in range(64) if not dot(normal, x))
        private = span(points)
        assert len(private) == 4
        witnesses.add(points)
        ctrl0 = 1 << (2*pivot)
        ctrl1 = ctrl0 << 1
        assert not combine(contract(t,ctrl0), ctrl1)
        for x, y, z in combinations(private,3):
            assert not ((combine(contract(t,x),y) & z).bit_count() & 1)
        for c in (ctrl0, ctrl1, ctrl0 ^ ctrl1):
            m = contract(t, c)
            rows = [sum(((combine(m, x) & y).bit_count() & 1) << i
                        for i, y in enumerate(private)) for x in private]
            assert len(span(rows)) == 4
    assert len(witnesses) == 21
    print("All 63 nonzero contractions have rank four; 21 distinct hidden "
          "four-spaces have three nonsingular private pencil members.", flush=True)


def main():
    cases = [
        ("six", make_family(2, [(0, 1)], 6, 21)),
        ("eight", make_family(2, [(0, 1)], 8, 37)),
        ("inseparable", frobenius_example(31)),
        ("shared", make_family(3, [(0, 1), (1, 2)], 6, 47)),
        ("repeated", make_family(3, [(0, 1), (1, 2), (0, 1)], 6, 91)),
        ("four-controls", make_family(4, [(0, 1), (1, 2), (2, 3)], 8, 78)),
    ]
    print("case,n,derivations,first_derived,second_derived,private,seconds", flush=True)
    for label, (n, f, groups) in cases:
        t = slices(f, n)
        start = perf_counter()
        result, meta = private_space(t)
        end = perf_counter()
        assert same(result, sum(groups, []))
        if n <= 10:
            all_low = [x for x in range(1 << n) if len(span(contract(t,x)))<=4]
            assert same(result, all_low)
        print(f"{label},{n},{meta['derivations']},{meta['first_derived']},"
              f"{meta['second_derived']},{len(result)},{end-start:.6f}", flush=True)
    n, f, groups = cases[0][1]
    t = slices(f, n)
    start = perf_counter()
    ans, info = identity_private_space(t)
    assert same(ans, sum(groups, []))
    print(f"Full matrix-identity audit on n={n}: {info}, "
          f"{perf_counter()-start:.6f}s.", flush=True)
    nonidentifiable_four_space()


if __name__ == "__main__":
    main()
