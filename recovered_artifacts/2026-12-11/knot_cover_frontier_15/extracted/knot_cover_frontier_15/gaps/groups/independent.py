"""Independent direct braid-action audit of the three symmetric-group witnesses.

The independent evaluator has no imports from the finite-group solver or the
signed diagram package. It enumerates all initial strand tuples with strand
zero pinned, obtains actual fixed tuples and tracks their longitude images.
"""
import argparse
from collections import Counter
from functools import lru_cache
from itertools import permutations
import json
from pathlib import Path
from time import perf_counter

import numpy as np


def compose(f, g):
    return tuple(f[v] for v in g)


def invert(f):
    return tuple(f.index(v) for v in range(len(f)))


@lru_cache(maxsize=3)
def tables(x):
    orbit = sorted({compose(invert(g), compose(x, g)) for g in permutations(range(len(x)))})
    ids = {v: i for i, v in enumerate(orbit)}
    inv = [invert(c) for c in orbit]
    pos = np.array([[ids[compose(z, compose(a, y))] for y, z in zip(orbit, inv)]
                    for a in orbit], dtype=np.int16)
    neg = np.array([[ids[compose(y, compose(a, z))] for y, z in zip(orbit, inv)]
                    for a in orbit], dtype=np.int16)
    return ids[x], orbit, inv, pos, neg


def basepoint_longitude(top, word, orbit, inverse, pos, neg):
    n = len(top)
    degree = len(orbit[0])
    identity = tuple(range(degree))
    factors = [identity] * n
    labels, strands = list(top), list(range(n))
    for g in word:
        i = abs(g)-1
        a, b = labels[i:i+2]
        if g > 0:
            under, conjugator = strands[i], orbit[b]
            labels[i:i+2] = b, pos[a, b]
        else:
            under, conjugator = strands[i+1], inverse[a]
            labels[i:i+2] = neg[b, a], a
        factors[under] = compose(factors[under], conjugator)
        strands[i], strands[i+1] = strands[i+1], strands[i]
    assert list(top) == labels
    longitude, strand, visited = identity, 0, set()
    while strand not in visited:
        visited.add(strand)
        longitude = compose(longitude, factors[strand])
        strand = strands.index(strand)
    if len(visited) != n:
        raise ValueError('expected a knot braid')
    exponent = sum(1 if g > 0 else -1 for g in word)
    correction = inverse[top[0]] if exponent >= 0 else orbit[top[0]]
    for _ in range(abs(exponent)):
        longitude = compose(longitude, correction)
    return longitude


def direct(braid, x, cap):
    width, word = braid
    pin, colors, inverses, pos, neg = tables(tuple(x))
    q = len(colors)
    end = q**(width-1)
    if end > cap:
        return None
    counts = Counter()
    for start in range(0, end, 32768):
        rank = np.arange(start, min(start+32768, end), dtype=np.int64)
        original = [np.full(rank.size, pin, dtype=np.int16)]
        for _ in range(width-1):
            original.append(rank % q)
            rank = rank // q
        strands = original.copy()
        for g in word:
            i = abs(g)-1
            a, b = strands[i:i+2]
            if g > 0:
                strands[i:i+2] = b, pos[a,b]
            else:
                strands[i:i+2] = neg[b,a], a
        closed = np.logical_and.reduce([u == v for u, v in zip(original, strands)])
        for top in zip(*(u[closed] for u in original)):
            counts[basepoint_longitude(top, word, colors, inverses, pos, neg)] += 1
    return [[list(g), count] for g, count in sorted(counts.items())]


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('log', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--cap', type=int, default=6_000_000)
    args = p.parse_args()
    now = perf_counter()
    rows = []
    for line in args.log.read_text().splitlines():
        item = json.loads(line)
        cert = item['certificate']
        if not cert:
            continue
        meridian = cert['target']['meridian']
        values = [direct(b, meridian, args.cap) for b in cert['pair']]
        for value, claimed in zip(values, cert['polynomials']):
            if value is not None and value != claimed:
                raise AssertionError((item['id'], value, claimed))
        rows.append({'id': item['id'], 'checked_endpoints': sum(v is not None for v in values),
                     'direct_polynomials': values})
    args.out.write_text(json.dumps({'max_strand_tuples': args.cap, 'wall_s': perf_counter()-now,
                                    'rows': rows}, indent=2)+'\n')
