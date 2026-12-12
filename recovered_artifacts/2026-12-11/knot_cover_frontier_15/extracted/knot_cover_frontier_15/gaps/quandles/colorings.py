"""Exact finite connected quandle counts via underarc propagation on closed braids."""
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'recovery' / 'diagram'))
from bridge_check import braid_diagram


def validate(columns):
    """Check the three quandle axioms and transitivity before pinning a color."""
    n = len(columns)
    q = np.asarray(columns)
    if n < 1 or q.shape != (n, n) or q.dtype.kind not in 'iu':
        raise ValueError('expected square integer table')
    if not np.all(np.sort(q, axis=1) == np.arange(n)) or not np.array_equal(np.diag(q), np.arange(n)):
        raise ValueError('columns must permute the colors and fix the diagonal')
    for translation in q:
        if not np.array_equal(translation[q], q[translation[:, None], translation]):
            raise ValueError('self-distributivity fails')
    seen = {0}
    pending = [0]
    while pending:
        new = set(map(int, q[:, pending.pop()])) - seen
        seen.update(new)
        pending.extend(new)
    if len(seen) != n:
        raise ValueError('pinning requires a transitive action')
    return q, np.argsort(q, axis=1)


def relations(braid):
    visits = braid_diagram(braid)
    n = len(visits) // 2
    if not n:
        return 1, ()
    over, under = {}, {}
    arc = 0
    for visit in visits:
        crossing = visit >> 2
        if visit & 2:
            over[crossing] = arc
        else:
            after = (arc + 1) % n
            # Write every relation as S_over(source) = target.
            under[crossing] = (arc, after) if visit & 1 else (after, arc)
            arc = after
    return n, tuple((over[k], *under[k]) for k in range(n))


def propagation(presentation, seeds):
    known = set(seeds)
    assignments = []
    pending = list(presentation)
    while True:
        rest = []
        for over, source, target in pending:
            if over in known and target not in known and source in known:
                assignments.append((False, over, source, target))
                known.add(target)
            elif over in known and source not in known and target in known:
                assignments.append((True, over, target, source))
                known.add(source)
            else:
                rest.append((over, source, target))
        if len(pending) == len(rest):
            return known, assignments, rest
        pending = rest


@lru_cache(None)
def compile_plan(nstrands, word):
    n, eq = relations((nstrands, word))
    for size in range(1, n + 1):
        for seeds in combinations(range(n), size):
            known, assignments, checks = propagation(eq, seeds)
            if len(known) == n:
                return n, seeds, assignments, checks
    raise AssertionError('all arcs as seeds always suffice')


def indices(n, count, chunk):
    for start in range(0, n ** count, chunk):
        values = np.arange(start, min(start + chunk, n ** count), dtype=np.int64)
        yield values, [(values // n ** k) % n for k in range(count)]


def count_colors(braid, checked, chunk=32768):
    table, inverse = checked
    q = len(table)
    n, seeds, steps, checks = compile_plan(braid[0], tuple(braid[1]))
    accepted = 0
    for indices_in_chunk, guesses in indices(q, len(seeds) - 1, chunk):
        arcs = [None] * n
        arcs[seeds[0]] = 0
        for arc, color in zip(seeds[1:], guesses):
            arcs[arc] = color
        for invert, over, source, target in steps:
            operation = inverse if invert else table
            arcs[target] = operation[arcs[over], arcs[source]]
        valid = np.ones(len(indices_in_chunk), dtype=bool)
        for over, source, target in checks:
            valid &= table[arcs[over], arcs[source]] == arcs[target]
        accepted += int(np.count_nonzero(valid))
    return q * accepted


def count_braid(braid, checked, chunk=32768):
    """Independent replay: enumerate initial strand colors and braid fixed points."""
    table, inverse = checked
    q = len(table)
    n, word = braid
    accepted = 0
    for indices_in_chunk, guesses in indices(q, n - 1, chunk):
        initial = [0, *guesses]
        colors = initial.copy()
        for letter in word:
            k = abs(letter) - 1
            x, y = colors[k:k+2]
            if letter > 0:
                colors[k:k+2] = y, table[y, x]
            else:
                colors[k:k+2] = inverse[x, y], x
        valid = np.ones(len(indices_in_chunk), dtype=bool)
        for before, after in zip(initial, colors):
            valid &= before == after
        accepted += int(np.count_nonzero(valid))
    return q * accepted
