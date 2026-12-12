"""Exact Fox coloring counts for single-component Regina diagrams.

The integer presentation has one variable per arc between undercrossings.
At each crossing it imposes incoming + outgoing - 2 * over = 0.
Its Smith factors count solutions over every Z/nZ, including constant colors.
"""

from math import gcd, prod
from numbers import Integral

import sympy as sp
from sympy.matrices.normalforms import smith_normal_form
from sympy.polys.domains import ZZ


def fox_matrix(link):
    """Return the integral Fox coloring matrix for a Regina knot.

    The zero-crossing unknot has a one-variable zero presentation.
    Links with multiple components are rejected explicitly.
    """
    if link.countComponents() != 1:
        raise ValueError("Fox backend requires exactly one component")
    crossings = link.size()
    if crossings == 0:
        return sp.zeros(1, 1)

    events = []
    strand = link.component(0)
    for _ in range(2 * crossings):
        events.append((strand.crossing().index(), strand.strand()))
        strand = strand.next()
    if strand != link.component(0):
        raise ValueError("Diagram traversal did not close")
    under_events = [crossing for crossing, level in events if level == 0]
    if sorted(under_events) != list(range(crossings)):
        raise ValueError("Traversal did not visit each undercrossing once")

    # Arc c starts immediately after passing under crossing c. Starting
    # with the last undercrossing also handles an initial run of overs.
    current_arc = under_events[-1]
    incoming = {}
    over = {}
    for crossing, level in events:
        if level == 0:
            incoming[crossing] = current_arc
            current_arc = crossing
        else:
            over[crossing] = current_arc

    matrix = sp.zeros(crossings, crossings)
    for crossing in range(crossings):
        matrix[crossing, incoming[crossing]] += 1
        matrix[crossing, crossing] += 1
        matrix[crossing, over[crossing]] -= 2
    return matrix


def smith_diagonal(link):
    """Return absolute Smith factors, retaining zeros for free variables."""
    normal = smith_normal_form(fox_matrix(link), domain=ZZ)
    return tuple(abs(int(normal[i, i])) for i in range(normal.rows))


def count_from_diagonal(diagonal, modulus):
    """Count the kernel modulo modulus from an integer Smith diagonal."""
    if not isinstance(modulus, Integral) or modulus < 1:
        raise ValueError("The coloring modulus must be a positive integer")
    return prod(gcd(modulus, factor) for factor in diagonal)


def coloring_counts(link, moduli=(3, 4, 5, 7, 11, 13, 17)):
    """Return exact counts in the requested modulus order using one SNF."""
    diagonal = smith_diagonal(link)
    return tuple(count_from_diagonal(diagonal, modulus) for modulus in moduli)
