"""Recover a hidden two-control private space from infinitesimal symmetries.

Inputs have t[i][j] equal to the binary coefficient mask of T(e_i,e_j,-).
The Lie decoder computes an entire image space with no probes or dimension
hint. The second decoder implements a separate binary matrix identity.
Both output a candidate on general inputs; the mathematical guarantees apply
to the nonsingular binary pencil promise in DERIVATION_IDENTITY.md.
"""
from itertools import combinations
from operator import xor
from functools import reduce

from radical_decoder import add, columns, derivations, product


def bracket(a, b, acols, bcols, n):
    """The matrix Lie bracket over the binary field, in packed coordinates."""
    return product(acols, b, n) ^ product(bcols, a, n)


def derived_basis(g, n):
    """Span of all brackets in g. Bilinearity permits using basis pairs."""
    packed_columns = [columns(m, n) for m in g]
    pivots = {}
    for i, j in combinations(range(len(g)), 2):
        add(pivots, bracket(g[i], g[j], packed_columns[i], packed_columns[j], n))
    return list(pivots.values())


def private_space(t):
    """Return the column image of [g, [[g,g],[g,g]]] and stage dimensions."""
    n = len(t)
    g = derivations(t)
    first = derived_basis(g, n)
    second = derived_basis(first, n)
    gcols = [columns(m, n) for m in g]
    scols = [columns(m, n) for m in second]
    pivots = {}
    for x, xc in zip(g, gcols):
        for y, yc in zip(second, scols):
            for v in columns(bracket(x, y, xc, yc, n), n):
                add(pivots, v)
    return list(pivots.values()), {
        "derivations": len(g), "first_derived": len(first),
        "second_derived": len(second), "private": len(pivots)
    }


def identity_private_space(t, *, max_support=4):
    """Span images of [D²+D,[D²,B]] over derivations D and B.

    max_support=4 is complete; smaller values return guaranteed private
    directions on the promise but can miss directions. This alternate
    implementation favors an elementary independent proof over speed.
    """
    if not 0 <= max_support <= 4:
        raise ValueError("max_support must be between 0 and 4")
    n = len(t)
    g = derivations(t)
    gcols = [columns(m, n) for m in g]
    pivots = {}
    evaluations = 0
    for size in range(1, min(len(g), max_support) + 1):
        for subset in combinations(g, size):
            d = reduce(xor, subset)
            square = product(columns(d, n), d, n)
            outer = square ^ d
            if not square or not outer:
                continue
            squ_cols, out_cols = columns(square, n), columns(outer, n)
            for b, bc in zip(g, gcols):
                inner = bracket(square, b, squ_cols, bc, n)
                if inner:
                    value = bracket(outer, inner, out_cols, columns(inner, n), n)
                    for v in columns(value, n):
                        add(pivots, v)
                evaluations += 1
    return list(pivots.values()), {
        "derivations": len(g), "max_support": max_support,
        "evaluations": evaluations, "private": len(pivots)
    }
