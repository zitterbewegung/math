"""Normalized Alexander coefficients, lowest degree first, for a knot braid."""
from sympy import ZZ
from sympy.polys.matrices import DomainMatrix

def coefficients(braid):
    width, word = braid
    if width == 1:
        return [1]
    ring = ZZ.poly_ring("t")
    t = ring.gens[0]
    one, zero = ring.one, ring.zero
    # Retain only the first width-1 columns; the final cofactor drops the last.
    rows = [[one if i == j else zero for j in range(width-1)] for i in range(width)]
    scale = one
    for letter in word:
        i = abs(letter)-1
        a,b = rows[i:i+2]
        if letter > 0:
            rows[i] = [(one-t)*x+t*y for x,y in zip(a,b)]
            rows[i+1] = a
        else:
            # Multiply the full updated matrix by t to clear the inverse's denominator.
            rows = [[t*x for x in row] for row in rows]
            rows[i] = [t*y for y in b]
            rows[i+1] = [x+(t-one)*y for x,y in zip(a,b)]
            scale *= t
    size = width-1
    minor = [[(scale if i==j else zero)-rows[i][j] for j in range(size)]
             for i in range(size)]
    det = DomainMatrix(minor,(size,size),ring).det()
    terms = {power[0]:int(value) for power,value in det.items()}
    values = [terms.get(k,0) for k in range(min(terms),max(terms)+1)]
    sign = sum(values)
    if abs(sign)!=1:
        raise ValueError("invalid knot Alexander normalization")
    return [sign*x for x in values]
