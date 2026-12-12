"""Reproducible constructive families and an independent inverse reference.

Generators are for tests only: the production recognizer receives n,f alone.
"""
import bootstrap
from dataclasses import dataclass
from random import Random
from algebra import bits, parity
from hidden import random_basis, transform
from backend import (identity, add_matrix, inverse_matrix, matrix_vector,
                     transpose_columns, gf4_block_matrix)


@dataclass
class Family:
    n: int
    f: set
    r: int
    m: int
    M: tuple
    h: set
    columns: tuple

    def canonical_label(self, y):
        # x_canonical=P x_scrambled, so y_canonical=P^-T y_scrambled.
        return matrix_vector(inverse_matrix(self.columns), y)

    def reference_amplitude(self, y):
        z = self.canonical_label(y)
        cm = (1 << self.r) - 1
        private_mask = (1 << self.m) - 1
        w = z & cm
        u = (z >> self.r) & private_mask
        v = z >> (self.r + self.m)
        total = 0
        for c in range(1 << self.r):
            M = self.M[0]
            for i in bits(c):
                M = add_matrix(M, self.M[i + 1])
            inverse = inverse_matrix(M)
            phase = (sum(t & c == t for t in self.h) & 1)
            phase ^= parity(v & matrix_vector(inverse, u)) ^ parity(w & c)
            total += 1 - 2 * phase
        return total, self.r + self.m


def coupled_gf4(r, seed=1, scramble=True, general_coupling=True):
    """n=5r, zero cubic radical, noncommuting relative algebra for r>=2.

    D_i=I+c_i*A, A²+A+I=0. M=D+K with constant left-to-right
    blocks K, so M^-1=D^-1+D^-1 K D^-1 has degree at most two.
    K is dense across the bipartition. Quadratic h couples the controls too.
    """
    if r < 2:
        raise ValueError("at least two controls required")
    rng = Random(seed)
    m = 2 * r
    n = r + 2 * m
    base = list(identity(m))
    split = max(1, r // 2)
    for i in range(split):
        for j in range(split, r):
            if general_coupling:
                # Invertible binary 2x2 blocks; they need not commute with A.
                K = rng.choice(((1, 2), (2, 1), (1, 3), (3, 1), (2, 3), (3, 2)))
            else:
                K = (1, 2)
            for a, row in enumerate(K):
                base[2 * i + a] ^= row << (2 * j)
    matrices = [tuple(base)]
    for i in range(r):
        A = [0] * m
        A[2 * i] = 2 << (2 * i)
        A[2 * i + 1] = 3 << (2 * i)
        matrices.append(tuple(A))
    h = {1 << i for i in range(r) if rng.getrandbits(1)}
    for i in range(r):
        for j in range(i):
            if i == j + 1 or rng.getrandbits(1):
                h.add((1 << i) | (1 << j))
    f = set(h)
    for k, A in enumerate(matrices):
        control = 0 if k == 0 else 1 << (k - 1)
        for i, row in enumerate(A):
            for j in bits(row):
                f.symmetric_difference_update({control | (1 << (r + i)) |
                                               (1 << (r + m + j))})
    columns = tuple(random_basis(n, rng)) if scramble else identity(n)
    if scramble:
        f = transform(f, columns)
    return Family(n, f, r, m, tuple(matrices), h, columns)


def radical_cubic_encoding(r, terms):
    """A four-step nilpotent pencil whose selected inverse entry is cubic.

    Returns (M,u,v). For each cubic term t, a 4x4 path creates its product
    in the (0,3) inverse entry. Then v^T M(c)^-1 u equals the input ANF.
    This is an obstruction to inferring easy simulation from short J alone.
    """
    terms = tuple(terms)
    if any(t.bit_count() != 3 or t >> r for t in terms):
        raise ValueError("expected cubic monomials")
    m = 4 * len(terms)
    M = [list(identity(m))] + [[0] * m for _ in range(r)]
    u = v = 0
    for j, t in enumerate(terms):
        start = 4 * j
        u |= 1 << (start + 3)
        v |= 1 << start
        for edge, c in enumerate(bits(t)):
            M[c + 1][start + edge] ^= 1 << (start + edge + 1)
    return tuple(tuple(A) for A in M), u, v
