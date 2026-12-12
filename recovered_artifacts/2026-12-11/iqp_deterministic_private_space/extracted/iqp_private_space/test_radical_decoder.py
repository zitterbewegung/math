"""Reproducible independent checks for the deterministic radical decoder."""
from itertools import combinations, permutations
from random import Random
from time import perf_counter

from radical_decoder import (char_coefficient, columns, jacobson_radical, pack, private_space,
                            restricted_tensor, span, support, combine, nullspace)


def pencil_tensor(controls, pairs, companion_tail, residual=False, degree=4):
    n = controls + 2 * degree * len(pairs)
    t = [[0] * n for _ in range(n)]
    def toggle(i, j, k):
        for a, b, c in permutations((i, j, k)):
            t[a][b] ^= 1 << c
    for e, (a, b) in enumerate(pairs):
        w = controls + 2 * degree * e
        for j in range(degree):
            toggle(a, w+j, w+degree+j)
            entries = [j+1] if j < degree - 1 else support(companion_tail)
            for i in entries:
                toggle(b, w+i, w+degree+j)
    if residual:
        toggle(0, 1, 2)
    return t


def hashable_basis(n, seed):
    rng = Random(seed)
    cols = [1 << i for i in range(n)]
    for _ in range(11 * n):
        a, b = rng.sample(range(n), 2)
        cols[a] ^= cols[b]
    return cols


def brute_coeff(a, n, k):
    m = columns(a, n)
    c = 0
    for p in combinations(range(n), k):
        for q in permutations(p):
            c ^= int(all((m[j] >> i & 1) for i, j in zip(p, q)))
    return c


def check_coeffs():
    rng = Random(17)
    total = 0
    for n in range(1, 7):
        mats = [rng.getrandbits(n*n) for _ in range(20)]
        for m in mats:
            for k in range(1, n + 1):
                assert char_coefficient(m,n,k) == brute_coeff(m,n,k)
                total += 1
    print("determinant coefficients checked by principal minor permutations", total, flush=True)


def check_radical():
    # A acts by four copies of its natural module; ordinary trace and e_2 both vanish.
    for repeat in (1, 2, 4, 8):
        n = 2 * repeat
        a = []
        for i, j in ((0,0), (0,1), (1,1)):
            cols = [0] * n
            for r in range(repeat):
                cols[2*r+j] = 1 << (2*r+i)
            a.append(pack(cols,n))
        assert jacobson_radical(a,n) == [a[1]]
    print("upper triangular algebra, multiplicities 1,2,4,8 passed", flush=True)


def check_case(r, pairs, tail, residual, seed, label, degree=4):
    original = pencil_tensor(r,pairs,tail,residual,degree)
    n = len(original)
    cols = hashable_basis(n,seed) if seed is not None else [1 << i for i in range(n)]
    t = restricted_tensor(original, cols)
    expected = nullspace([sum(((v >> i)&1) << j for j,v in enumerate(cols))
                          for i in range(r)], n)
    start = perf_counter()
    space, rounds = private_space(t)
    assert len(space) == len(expected) == len(span(space+expected))
    print(f"{label}: n={n} hidden={seed is not None} private={len(space)} "
          f"rounds={rounds} seconds={perf_counter()-start:.3f}", flush=True)
    return rounds


if __name__ == "__main__":
    check_coeffs()
    check_radical()
    check_case(2,[(0,1)],0b0011,False,98,"six-dimensional irreducible cubic",degree=3)
    check_case(2,[(0,1)],0b0011,False,412,"separable quartic")
    check_case(3,[(0,1),(1,2)],0b0101,True,None,"repeated irreducible")
    rounds = check_case(3,[(0,1),(1,2)],0b0101,True,812,"scrambled repeated irreducible")
    assert len(rounds)==2 and rounds[0]["image"]>16
    mixed = check_case(5, [(0,1),(1,2),(3,4)], 0b0101, True, 618,
                       "mixed active and inactive modules")
    assert (len(mixed) == 2
            and mixed[0]["image"] - mixed[1]["n"] == 8)
    zero = [[0] * 3 for _ in range(3)]
    assert private_space(zero)[0] == []
    print("off-promise zero tensor gives empty candidate; its low-rank span is the whole space")
