"""Search additional four-braid exchange structures with a bounded block length.

This optional search retains one neighbor per modular fingerprint. All hits
must pass the exact checker in exchange_moves.py. A miss is inconclusive.
"""
import argparse
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from exchange_moves import METHOD, _exchanged, conjugator, replay
from lift import writhe


def block_levels(limit):
    """Store one short word for each computed (SL(2,Z) image, writhe) key."""
    identity = (1, 0, 0, 1, 0)
    frontier = [([], identity)]
    seen = {identity}
    levels = [[[]]]
    for _ in range(limit):
        next_frontier = []
        for word, (a, b, c, d, e) in frontier:
            images = [(1, (a, b+a, c, d+c, e+1)), (-1, (a, b-a, c, d-c, e-1)),
                      (2, (a-b, b, c-d, d, e+1)), (-2, (a+b, b, c+d, d, e-1))]
            for letter, key in images:
                if key not in seen:
                    seen.add(key)
                    next_frontier.append((word + [letter], key))
        levels.append([word for word, _ in next_frontier])
        frontier = next_frontier
    return levels


def matrix(word, t=17, p=1009):
    """Unreduced four-dimensional Burau matrix modulo p."""
    result = [[int(i == j) for j in range(4)] for i in range(4)]
    inverse_t = pow(t, -1, p)
    for g in word:
        i = abs(g) - 1
        for row in result:
            a, b = row[i:i+2]
            if g > 0:
                row[i:i+2] = [((1-t)*a+b) % p, (t*a) % p]
            else:
                row[i:i+2] = [(inverse_t*b) % p, (a+(1-inverse_t)*b) % p]
    return np.array(result, dtype=np.int64)


def fingerprint(word):
    inverse = [-g for g in reversed(word)]
    return tuple(int(m.trace()) % 1009 for m in (matrix(word), matrix(word, 911), matrix(inverse)))


def search(rows, limit):
    # A four-strand knot braid has odd word length by permutation sign.
    targets = defaultdict(lambda: defaultdict(list))
    for case in rows:
        for side, (n, word) in enumerate(case["pair"]):
            if n != 4 or not len(word) % 2:
                raise ValueError("expected four-braid knot inputs")
            key = fingerprint(word)
            targets[writhe(word)][key[0]].append((case["id"], side, word, key))
    levels = block_levels(limit - 1)
    neighbors = defaultdict(dict)

    @lru_cache(maxsize=None)
    def groups(length, right):
        by_writhe = defaultdict(list)
        for word in levels[length]:
            if right:
                if all(abs(g) == 1 for g in word):
                    continue
                word = [g + (1 if g > 0 else -1) for g in word]
            elif abs(word[0]) != 1 or abs(word[-1]) != 1:
                continue
            by_writhe[writhe(word)].append(word)
        result = {}
        for e, words in by_writhe.items():
            matrices = [matrix(word) for word in words]
            if right:
                matrices = [m.T for m in matrices]
            result[e] = (words, np.array(matrices).reshape(-1, 16))
        return result

    tested = 0
    hits = 0
    for length in range(3, limit + 1, 2):
        for left_length in range(1, length):
            left = groups(left_length, False)
            right = groups(length - left_length, True)
            for left_writhe, (alpha_words, alpha_matrices) in left.items():
                for right_writhe, (beta_words, beta_matrices) in right.items():
                    relevant = targets.get(left_writhe + right_writhe)
                    if not relevant:
                        continue
                    # trace(AB) = dot(flatten(A), flatten(transpose(B)))
                    traces = (alpha_matrices @ beta_matrices.T) % 1009
                    tested += traces.size
                    for trace, selected in relevant.items():
                        for i, j in zip(*np.nonzero(traces == trace)):
                            alpha, beta = alpha_words[i], beta_words[j]
                            start = alpha + beta
                            key = fingerprint(start)
                            for case_id, side, source, target_key in selected:
                                if key != target_key:
                                    continue
                                d = conjugator([4, source], [4, start])
                                if d is None:
                                    continue
                                hits += 1
                                bucket = neighbors[case_id, side]
                                for turns in (-2, -1, 1, 2):
                                    end = _exchanged(alpha, beta, turns)
                                    move = dict(alpha=alpha, beta=beta, turns=turns, conjugator=d)
                                    bucket.setdefault(fingerprint(end), (end, move))

    results = []
    for case in rows:
        case_id, pair = case["id"], case["pair"]
        sides = [neighbors[case_id, i].copy() for i in (0, 1)]
        counts = [len(s) for s in sides]
        for side, (_, word) in zip(sides, pair):
            side[fingerprint(word)] = (word, None)
        cert = None
        for key in sorted(sides[0].keys() & sides[1].keys()):
            (left, a), (right, b) = (s[key] for s in sides)
            if a is None and b is None:
                continue
            d = conjugator([4, left], [4, right])
            if d is not None:
                cert = dict(method=METHOD, verdict="equivalent", pair=pair, moves=[a, b], conjugator=d)
                replay(pair, cert)
                break
        results.append(dict(id=case_id, neighbors_by_fingerprint=counts, certificate=cert))
    return dict(max_total_block_length=limit, candidate_block_pairs=tested,
                input_to_decomposition_conjugators=hits, results=results)


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=root / "forward/alternate/exchange_benchmark.json")
    parser.add_argument("--ids", nargs="+", required=True)
    parser.add_argument("--max-length", type=int, default=13, choices=range(3, 14))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = [case for case in json.loads(args.cases.read_text()) if case["id"] in args.ids]
    if {r["id"] for r in rows} != set(args.ids):
        raise ValueError("unknown input id")
    from sage.all import BraidGroup
    BraidGroup(4)
    start = perf_counter()
    result = search(rows, args.max_length)
    result["seconds"] = perf_counter() - start
    args.out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
