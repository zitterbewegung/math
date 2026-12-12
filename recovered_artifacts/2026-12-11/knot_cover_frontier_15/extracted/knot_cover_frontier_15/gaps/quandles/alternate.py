"""Independent scalar coloring counter on Wirtinger arcs with early pruning.

Build the arc presentation by wiring successive braid levels. Branch and enforce
constraints as soon as each seed color is chosen. No traversal of a Gauss word
or NumPy coloring kernels are used.
"""
from functools import lru_cache
from itertools import combinations


def braid_relations(width, word):
    # Each underpass creates one new label. Overpassing strands keep theirs.
    current = list(range(width))
    relations = []
    for offset, letter in enumerate(word):
        i = abs(letter) - 1
        if not 0 <= i < width - 1:
            raise ValueError('generator outside braid width')
        left, right = current[i:i + 2]
        new = width + offset
        if letter > 0:
            relations.append((right, left, new))
            current[i:i + 2] = right, new
        else:
            relations.append((left, new, right))
            current[i:i + 2] = new, left
    parent = list(range(width + len(word)))

    def root(index):
        while parent[index] != index:
            index = parent[index]
        return index

    for top, bottom in enumerate(current):
        parent[root(bottom)] = root(top)
    labels = {x: i for i, x in enumerate(sorted({root(k) for k in range(len(parent))}))}
    return len(labels), tuple(tuple(labels[root(v)] for v in eq) for eq in relations)


def extend(known, pending):
    actions = []
    while True:
        new = []
        for eq in pending:
            over, before, after = eq
            if over not in known or (before not in known and after not in known):
                new.append(eq)
            elif before in known and after in known:
                actions.append(('check', *eq))
            elif before in known:
                known.add(after)
                actions.append(('forward', *eq))
            else:
                known.add(before)
                actions.append(('backward', *eq))
        if len(new) == len(pending):
            return actions, new
        pending = new


@lru_cache(None)
def instructions(width, word):
    n, eqs = braid_relations(width, word)
    for size in range(1, n+1):
        for trial in combinations(range(n-1, -1, -1), size):
            known = set()
            pending = eqs
            plan = []
            for seed in trial:
                known.add(seed)
                actions, pending = extend(known, pending)
                plan.append((seed, actions))
            if not pending and len(known) == n:
                return n, plan
    raise AssertionError('no assignment plan')


def scalar_count(braid, checked):
    table, inverse = (tab.tolist() for tab in checked)
    q = len(table)
    n, program = instructions(braid[0], tuple(braid[1]))
    colors = [0] * n

    def search(level):
        if level == len(program):
            return 1
        seed, actions = program[level]
        total = 0
        for value in range(1 if level == 0 else q):
            colors[seed] = value
            for action, over, before, after in actions:
                if action == 'check':
                    if table[colors[over]][colors[before]] != colors[after]:
                        break
                elif action == 'forward':
                    colors[after] = table[colors[over]][colors[before]]
                else:
                    colors[before] = inverse[colors[over]][colors[after]]
            else:
                total += search(level + 1)
        return total

    return q * search(0)
