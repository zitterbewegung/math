"""Search finite-quandle coloring profiles of explicit closed braids (Python 3)."""
import argparse
import itertools
import json
from collections import defaultdict
from pathlib import Path


def default_knots():
    return {"unknot": [1, []], "trefoil": [2, [1]*3],
            "figure-eight": [3, [1,-2,1,-2]], "T(2,9)": [2, [1]*9],
            "T(3,5)": [3, [1,2]*5], "T(3,7)": [3, [1,2]*7]}


def default_tables():
    def affine(q, t):
        return [[(t*x+(1-t)*y) % q for y in range(q)] for x in range(q)]
    return {"R3": affine(3,-1), "R5": affine(5,-1), "A7": affine(7,2),
            "R9": affine(9,-1)}


def inverse_columns(table):
    q = len(table)
    labels = set(range(q))
    if not q or any(len(row) != q for row in table):
        raise ValueError("Expected a nonempty square quandle table")
    if any({row[y] for row in table} != labels for y in labels):
        raise ValueError("Noninvertible right translation")
    for x in labels:
        if table[x][x] != x:
            raise ValueError("Idempotence failed")
        for y,z in itertools.product(labels, repeat=2):
            if table[table[x][y]][z] != table[table[x][z]][table[y][z]]:
                raise ValueError("Self-distributivity failed")
    return [[next(x for x in labels if table[x][y] == z) for y in range(q)]
            for z in range(q)]


def count(braid, table, inverse):
    width, word = braid
    if width < 1 or any(not 0 < abs(g) < width for g in word):
        raise ValueError("Invalid braid")
    perm = list(range(width))
    for g in word:
        i = abs(g)-1
        perm[i],perm[i+1] = perm[i+1],perm[i]
    orbit = set()
    i = 0
    while i not in orbit:
        orbit.add(i)
        i = perm[i]
    if len(orbit) != width:
        raise ValueError("Closure has multiple components")
    total = 0
    for initial in itertools.product(range(len(table)), repeat=width):
        colors = list(initial)
        for g in word:
            i = abs(g)-1
            x,y = colors[i:i+2]
            colors[i:i+2] = (y,table[x][y]) if g > 0 else (inverse[y][x],x)
        total += tuple(colors) == initial
    return total


def search(knots, tables):
    counts = {k:{} for k in knots}
    for t,table in tables.items():
        inverse = inverse_columns(table)
        for k,braid in knots.items():
            counts[k][t] = count(braid,table,inverse)
    # Each node is a partition. Generate it by adding one test at a time.
    start = (tuple(sorted(knots)),)
    nodes = [start]
    ids = {start:0}
    transitions = []
    for i,partition in enumerate(nodes):
        for t in tables:
            blocks = []
            for block in partition:
                groups = defaultdict(list)
                for k in block:
                    groups[counts[k][t]].append(k)
                blocks.extend(tuple(group) for group in groups.values())
            refined = tuple(sorted(blocks))
            if refined == partition:
                continue
            if refined not in ids:
                ids[refined] = len(nodes)
                nodes.append(refined)
            transitions.append([i,t,ids[refined]])
    examples = []
    unresolved = []
    for a,b in itertools.combinations(knots,2):
        witnesses = [t for t in tables if counts[a][t] != counts[b][t]]
        if not witnesses:
            unresolved.append([a,b])
            continue
        t = min(witnesses,key=lambda t:len(tables[t]))
        for h in knots:
            if h in (a,b):
                continue
            # Counterexample to 'matching the intermediate on one test suffices'.
            for u in tables:
                if counts[a][u] == counts[b][u] != counts[h][u]:
                    examples.append(dict(pair=[a,b],intermediate=h,misleading_test=u,
                                         separating_test=t))
                    break
    return dict(counts=counts, partitions=nodes, strict_refinements=transitions,
                cancellation_examples=examples, unresolved_pairs=unresolved)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--knots", type=Path, help="JSON name -> [width,signed word]")
    parser.add_argument("--tables", type=Path, help="JSON name -> zero-based right quandle table")
    args = parser.parse_args()
    knots = json.loads(args.knots.read_text()) if args.knots else default_knots()
    tables = json.loads(args.tables.read_text()) if args.tables else default_tables()
    print(json.dumps(search(knots,tables),indent=2))
