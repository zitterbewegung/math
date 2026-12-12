"""Exact deterministic private-space discovery for binary two-control pencil modules.

The input is an alternating three-tensor as T[i][j] = bit mask of k with
T(e_i,e_j,e_k)=1. A returned basis is canonical as a subspace on the
promised class. For arbitrary inputs use an independent geometry verifier.
All matrices are packed column first. Only Python's standard library is used.
"""
from itertools import combinations


def support(x):
    while x:
        b = x & -x
        yield b.bit_length() - 1
        x ^= b


def add(pivots, v):
    while v:
        i = v.bit_length() - 1
        if i not in pivots:
            pivots[i] = v
            return True
        v ^= pivots[i]
    return False


def span(vectors):
    pivots = {}
    for v in vectors:
        add(pivots, v)
    return list(pivots.values())


def nullspace(equations, n):
    pivots = {}
    for row in equations:
        add(pivots, row)
    out = []
    for i in range(n):
        if i not in pivots:
            v = 1 << i
            for j in sorted(pivots):
                if (v & pivots[j]).bit_count() & 1:
                    v |= 1 << j
            out.append(v)
    return out


def combine(columns, coeff):
    out = 0
    for i in support(coeff):
        out ^= columns[i]
    return out


def columns(matrix, n):
    mask = (1 << n) - 1
    return [(matrix >> (n * j)) & mask for j in range(n)]


def pack(cols, n):
    return sum(col << (n * j) for j, col in enumerate(cols))


def product(left_cols, right, n):
    return pack([combine(left_cols, c) for c in columns(right, n)], n)


def images(matrices, n):
    return span(v for m in matrices for v in columns(m, n))


def derivations(t):
    n = len(t)
    equations = ((t[j][k] << (n * i)) ^ (t[i][k] << (n * j)) ^
                 (t[i][j] << (n * k)) for i, j, k in combinations(range(n), 3))
    return nullspace(equations, n * n)


def enveloping(generators, n):
    # Word span using left multiplication by each input generator.
    pivots = {}
    unit = pack([1 << i for i in range(n)], n)
    all_words = [unit]
    add(pivots, unit)
    generator_columns = [columns(g, n) for g in generators]
    for word in all_words:
        for left in generator_columns:
            candidate = product(left, word, n)
            if add(pivots, candidate):
                all_words.append(candidate)
    return list(pivots.values())


def nilpotent_action(ideal, n):
    """Does iterating ideal * module reach zero?"""
    current = [1 << i for i in range(n)]
    mats = [columns(m, n) for m in ideal]
    while current:
        following = span(combine(m, v) for m in mats for v in current)
        if len(following) == len(current):
            return False
        current = following
    return True


def char_coefficient(matrix, n, k):
    """[z^k] det(1+zM) via principal minors for k<=2, Hessenberg for k>2."""
    cols = columns(matrix, n)
    diagonal = [bool(x & (1 << i)) for i, x in enumerate(cols)]
    if k == 1:
        return sum(diagonal) & 1
    if k == 2:
        count = sum(diagonal)
        value = count * (count - 1) // 2
        for j, col in enumerate(cols):
            for i in support(col & ((1 << j) - 1)):
                value ^= (cols[i] >> j) & 1
        return value & 1
    # Work with column masks as row masks of M transposed (same charpoly).
    h = cols
    for col in range(n - 2):
        pivot = next((r for r in range(col + 1, n) if h[r] >> col & 1), None)
        if pivot is None:
            continue
        i = col + 1
        if pivot != i:
            h[pivot], h[i] = h[i], h[pivot]
            for r in range(n):
                if ((h[r] >> pivot) ^ (h[r] >> i)) & 1:
                    h[r] ^= (1 << pivot) | (1 << i)
        for r in range(i + 1, n):
            if h[r] >> col & 1:
                h[r] ^= h[i]
                for a in range(n):
                    if h[a] >> r & 1:
                        h[a] ^= 1 << i
    # Leading principal characteristic polynomials of an upper Hessenberg matrix.
    polynomials = [1]
    for j in range(n):
        p = polynomials[j] << 1
        if h[j] >> j & 1:
            p ^= polynomials[j]
        for i in range(j - 1, -1, -1):
            if not (h[i + 1] >> i & 1):
                break
            if h[i] >> j & 1:
                p ^= polynomials[i]
        polynomials.append(p)
    return (polynomials[-1] >> (n - k)) & 1


def jacobson_radical(algebra, n):
    """Remove simple factors by the 2-adic valuation of their multiplicity.

    For x still in the i-th ideal, the coefficient of z^(2^i) in
    det(1+zxy) is a sum of field traces of matrix traces of x_j y_j,
    over factors with composition multiplicity of valuation exactly i.
    Thus it is bilinear on this ideal times the full algebra. Its left
    kernel removes exactly those factors by nondegeneracy of trace pairing.
    """
    layer = algebra[:]
    k = 1
    while layer and not nilpotent_action(layer, n):
        if k > n:
            raise ArithmeticError("failed determinant-coefficient radical test")
        left = [columns(x, n) for x in layer]
        equations = []
        for y in algebra:
            row = 0
            for i, x in enumerate(left):
                m = product(x, y, n)
                row |= char_coefficient(m, n, k) << i
            equations.append(row)
        basis = nullspace(equations, len(layer))
        layer = [combine(layer, x) for x in basis]
        k *= 2
    return layer


def radical_image(t, history):
    n = len(t)
    if n == 0:
        return []
    d = derivations(t)
    a = enveloping(d, n)
    j = jacobson_radical(a, n)
    u = images(j, n)
    history.append(dict(n=n, derivations=len(d), algebra=len(a), radical=len(j), image=len(u)))
    return u


def restricted_tensor(t, basis):
    n = len(basis)
    c = [[combine(t[j], v) for j in range(len(t))] for v in basis]
    s = [[0] * n for _ in range(n)]
    for i, vi in enumerate(basis):
        for j in range(i + 1, n):
            dual = combine(c[i], basis[j])
            for k in range(j + 1, n):
                if (dual & basis[k]).bit_count() & 1:
                    for x, y, z in ((i, j, k), (i, k, j), (j, k, i)):
                        s[x][y] |= 1 << z
                        s[y][x] |= 1 << z
    return s


def private_space(t):
    """Return (ambient binary basis, trace of the two algebra rounds)."""
    n = len(t)
    if any(len(row) != n for row in t):
        raise ValueError("expected n by n contraction slices")
    history = []
    u = radical_image(t, history)
    s = restricted_tensor(t, u)
    zero = nullspace((v for row in s for v in row), len(u))
    pivots = {}
    for v in zero:
        add(pivots, v)
    lifts = [1 << j for j in range(len(u)) if add(pivots, 1 << j)]
    private = [combine(u, v) for v in zero]
    if lifts:
        q = restricted_tensor(s, lifts)
        coordinates = radical_image(q, history)
        private.extend(combine(u, combine(lifts, v)) for v in coordinates)
    return private, history
