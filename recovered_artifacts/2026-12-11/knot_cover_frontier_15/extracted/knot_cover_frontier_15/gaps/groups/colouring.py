"""Exact finite permutation-group colouring polynomials for a braid knot.

A target is specified by a list of generating permutations and one meridian.
All group and quandle operations below act on exact integer permutations.
"""
from collections import Counter, deque
from functools import lru_cache
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'recovery' / 'diagram'))
from bridge_check import braid_diagram


def multiply(a, b):
    """Composition a after b."""
    return tuple(a[i] for i in b)


def inverse(a):
    result = [0] * len(a)
    for i, j in enumerate(a):
        result[j] = i
    return tuple(result)


def conjugate(x, y):
    return multiply(inverse(y), multiply(x, y))


def conjugacy_class(x, generators):
    queue = deque([x])
    seen = {x}
    while queue:
        current = queue.popleft()
        for g in generators:
            other = conjugate(current, g)
            if other not in seen:
                seen.add(other)
                queue.append(other)
    return tuple(sorted(seen))


class Target:
    def __init__(self, target):
        if (not isinstance(target, dict) or set(target) != {'generators', 'meridian'}
                or not isinstance(target['generators'], list) or not isinstance(target['meridian'], list)
                or not all(isinstance(g, list) for g in target['generators'])):
            raise ValueError('expected a permutation meridian and generating list')
        generators = tuple(map(tuple, target['generators']))
        x = tuple(target['meridian'])
        domain = list(range(len(x)))
        if not x or len(x) > 255 or not generators or any(
                any(type(i) is not int for i in g) or sorted(g) != domain
                for g in (x, *generators)):
            raise ValueError('invalid permutation target')
        # Membership of x in the ambient group is unnecessary: using <gens,x>
        # makes every supplied permutation target mathematically well defined.
        self.colors = conjugacy_class(x, (*generators, x))
        self.pin = self.colors.index(x)
        self.target = target
        self.identity = tuple(domain)
        self.inverse = [inverse(y) for y in self.colors]
        q = len(self.colors)
        dtype = np.int32 if q > 32767 else np.int16
        self.pos = np.empty((q, q), dtype=dtype)
        self.neg = np.empty_like(self.pos)
        colors = np.array(self.colors, dtype=np.uint8)
        indices = np.arange(q)
        row = np.dtype((np.void, colors.shape[1]))
        keys = colors.view(row).ravel()
        for j, y in enumerate(self.colors):
            yi = np.array(self.inverse[j], dtype=np.uint8)
            conjugated = np.ascontiguousarray(yi[colors[:, list(y)]])
            positions = keys.searchsorted(conjugated.view(row).ravel())
            self.pos[:, j] = positions
            self.neg[positions, j] = indices


def wirtinger(braid):
    gauss = braid_diagram(braid)
    m = len(gauss) // 2
    if m == 0:
        return ()
    # Begin immediately before an undercrossing. At the last undercrossing
    # we return to arc zero. The relation order is the trip round the knot.
    first = next(i for i, x in enumerate(gauss) if not x & 2)
    gauss = gauss[first:] + gauss[:first]
    under, over, arc = [], {}, 0
    for v in gauss:
        crossing = v // 4
        if v & 2:
            over[crossing] = arc
        else:
            after = (arc + 1) % m
            under.append((arc, after, crossing, 1 if v & 1 else -1))
            arc = after
    return tuple((a, b, over[c], s) for a, b, c, s in under)


def plan(relations, seeds):
    known = set(seeds)
    remaining = list(relations)
    operations = []
    while remaining:
        keep = []
        for a, b, c, sign in remaining:
            if c in known and a in known:
                check = b in known
            elif c in known and b in known:
                a, b, sign = b, a, -sign
                check = False
            else:
                keep.append((a, b, c, sign))
                continue
            known.add(b)
            operations.append((a, b, c, sign, check))
        if len(keep) == len(remaining):
            return None
        remaining = keep
    return tuple(operations)


@lru_cache(maxsize=256)
def schedule(relations, max_seeds):
    if not relations:
        return (0,), ()
    for width in range(1, min(max_seeds, len(relations)) + 1):
        for seeds in combinations(range(len(relations)), width):
            ops = plan(relations, seeds)
            if ops is not None:
                return seeds, ops
    return None


def longitude(values, relations, pin_arc, target):
    # Positive update b=y^-1 a y. Following the knot multiplies the
    # conjugators y^sign in traversal order. Their signed exponent sum
    # is the writhe, removed to obtain the preferred longitude.
    result = target.identity
    for _, _, c, sign in relations[pin_arc:] + relations[:pin_arc]:
        color = values[c]
        y = target.colors[color] if sign > 0 else target.inverse[color]
        result = multiply(result, y)
    writhe = sum(r[3] for r in relations)
    x = target.inverse[target.pin] if writhe > 0 else target.colors[target.pin]
    for _ in range(abs(writhe)):
        result = multiply(result, x)
    if conjugate(target.colors[target.pin], result) != target.colors[target.pin]:
        raise ArithmeticError('longitude failed to commute with the meridian')
    return result


def polynomial(braid, target, max_assignments=5_000_000, max_seeds=4):
    relations = wirtinger(braid)
    if not relations:
        return [[list(target.identity), 1]]
    ops = schedule(relations, max_seeds)
    if ops is None:
        return None
    seeds, operations = ops
    q = len(target.colors)
    total = q ** (len(seeds) - 1)
    if total > max_assignments:
        return None
    histogram = Counter()
    for start in range(0, total, 16384):
        stop = min(total, start + 16384)
        index = np.arange(start, stop, dtype=np.int64)
        values = [None] * len(relations)
        values[seeds[0]] = np.full(index.size, target.pin, dtype=target.pos.dtype)
        for seed in seeds[1:]:
            values[seed] = index % q
            index = index // q
        for a, b, c, sign, check in operations:
            value = (target.pos if sign > 0 else target.neg)[values[a], values[c]]
            if check:
                mask = value == values[b]
                if not np.any(mask):
                    break
                if not np.all(mask):
                    values = [None if x is None else x[mask] for x in values]
            else:
                values[b] = value
        else:
            for assignment in zip(*values):
                histogram[longitude(assignment, relations, seeds[0], target)] += 1
    return [[list(g), count] for g, count in sorted(histogram.items())]


def validate_pair(pair):
    if not isinstance(pair, list) or len(pair) != 2:
        raise ValueError('expected two braid knots')
    for braid in pair:
        if not isinstance(braid, list) or len(braid) != 2 or not isinstance(braid[1], list):
            raise ValueError('expected [strand count, list of braid letters]')
    # The permutation, generator range, strand count and knot-component checks
    # are performed as part of the raw braid-to-diagram conversion in polynomial.


def make_witness(pair, target, max_assignments=5_000_000, max_seeds=4):
    validate_pair(pair)
    values = [polynomial(b, target, max_assignments, max_seeds) for b in pair]
    if None in values or values[0] == values[1]:
        return None
    return {'method': 'finite-group-longitude', 'verdict': 'inequivalent',
            'pair': pair, 'target': target.target, 'polynomials': values}


def verify(pair, certificate):
    validate_pair(pair)
    if not isinstance(certificate, dict) or set(certificate) != {
            'target', 'pair', 'polynomials', 'method', 'verdict'}:
        raise ValueError('invalid finite-group certificate header')
    def encoding(value):
        return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
    if encoding(certificate['pair']) != encoding(pair):
        raise ValueError('finite-group certificate belongs to a different input')
    target = Target(certificate['target'])
    expected = make_witness(pair, target)
    if expected is None or encoding(expected) != encoding(certificate):
        raise ValueError('finite-group longitude certificate mismatch')
    return 'inequivalent'
