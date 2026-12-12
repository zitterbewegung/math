"""Exact positive checker for oriented, one-component braid closures on S².

A visit is 4*crossing + 2*(over) + (positive). Crossings are numbered
from zero. The signs and choice of overstrand specify the oriented rotation
system. Inputs and every intermediate diagram are required to be classical.
"""

def renumber(word):
    table = {}
    return tuple(4 * table.setdefault(x >> 2, len(table)) + (x & 3) for x in word)


def canonical(word):
    word = tuple(word)
    if not word:
        return ()
    best_start = min(x & 3 for x in word)
    return min(renumber(word[k:] + word[:k]) for k, x in enumerate(word)
               if (x & 3) == best_start)


def braid_diagram(braid):
    strands, word = braid
    if type(strands) is not int or strands < 1:
        raise ValueError('invalid strand count')
    at = list(range(strands))
    paths = [[] for _ in at]
    for j, g in enumerate(word):
        if type(g) is not int or not 0 < abs(g) < strands:
            raise ValueError('invalid generator')
        k = abs(g) - 1
        positive = int(g > 0)
        # Spherogram's braid view puts the right incoming strand over for
        # a positive generator. Crossings retain their generator signs.
        paths[at[k]].append(4*j + 2*(1-positive) + positive)
        paths[at[k+1]].append(4*j + 2*positive + positive)
        at[k], at[k+1] = at[k+1], at[k]
    following = [0] * strands
    for bottom, starting in enumerate(at):
        following[starting] = bottom
    visits, seen, start = [], set(), 0
    while start not in seen:
        seen.add(start)
        visits.extend(paths[start])
        start = following[start]
    if len(seen) != strands:
        raise ValueError('checker requires a single knot component')
    return canonical(visits)


def faces(word, opened):
    """Return left face of each half-edge. Edge e has darts 2e and 2e+1.

    Edges are traversed forward in strand order at their even darts.
    A rotation is counterclockwise in the signed Gauss convention.
    """
    m = len(word)
    if not m and not opened:
        return []
    edges = m + int(opened)
    ro = [None] * (2 * edges)
    visits = {}
    for j, x in enumerate(word):
        if type(x) is not int or x < 0:
            raise ValueError('malformed visit')
        incoming = 2*((j if opened else (j-1) % edges)) + 1
        outgoing = 2*((j+1) if opened else j)
        v = visits.setdefault(x >> 2, {})
        if x & 2 in v:
            raise ValueError('repeated over/under role')
        v[x & 2] = (incoming, outgoing, x & 1)
    for v in visits.values():
        if set(v) != {0, 2}:
            raise ValueError('missing crossing visit')
        oi, oo, os = v[2]
        ui, uo, us = v[0]
        if us != os:
            raise ValueError('inconsistent crossing sign')
        cycle = [oo, uo, oi, ui] if os else [oo, ui, oi, uo]
        for k, dart in enumerate(cycle):
            ro[dart] = cycle[k-1]
    if opened:
        ro[0] = 0
        ro[-1] = 2*edges-1
    fs, count = [-1]*len(ro), 0
    for i in range(len(ro)):
        if fs[i] == -1:
            k = i
            while fs[k] == -1:
                fs[k] = count
                k = ro[k ^ 1]
            count += 1
    vertices = len(visits) + 2 * int(opened)
    if vertices - edges + count != 2:
        raise ValueError('non-spherical Gauss diagram')
    return fs


def cut(word, start, size, over):
    """Delete a one-sided embedded bridge, leaving a directed open interval."""
    m = len(word)
    if type(start) is not int or type(size) is not int or type(over) is not bool:
        raise ValueError('invalid cut')
    if not 0 <= start < max(1, m) or not 0 <= size <= m//2:
        raise ValueError('invalid cut position or length')
    opened = word[start:] + word[:start]
    bridge = opened[:size]
    if any(bool(x & 2) != over for x in bridge):
        raise ValueError('mixed over/under bridge')
    removed = {x >> 2 for x in bridge}
    return renumber(x for x in opened[size:] if x >> 2 not in removed)


def verify(pair, certificate):
    a, b = map(braid_diagram, pair)
    path = [a] + [tuple(w) for w in certificate['intermediate']] + [b]
    moves = certificate['cuts']
    if len(moves) != len(path)-1:
        raise ValueError('wrong move count')
    for w in path:
        faces(w, False)
    for s, t, move in zip(path, path[1:], moves):
        if move is None:
            if canonical(s) != canonical(t):
                raise ValueError('different oriented sphere diagrams')
            continue
        p, q, over = move
        if cut(s, *p, over) != cut(t, *q, over):
            raise ValueError('different directed open cores')
    return True
