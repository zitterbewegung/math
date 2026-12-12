"""Count Fox p-colorings by strand matrices, then benchmark table candidate buckets.

    python no_poly_table/fox.py --index no_poly_table/index.json
    python no_poly_table/fox.py --braid '[2,[1,1,1]]'

Counts include the p constant colorings. A differing coordinate rules out isotopy.
"""
import argparse
import hashlib
import itertools
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
PRIMES = (3, 5, 7, 11, 13, 17, 19, 23, 29, 31)
MODULUS = math.prod(PRIMES)


def checked_braid(braid):
    if type(braid) not in (list, tuple) or len(braid) != 2:
        raise ValueError('expected [strand count, word]')
    n, w = braid
    if type(n) is not int or n < 1 or type(w) not in (tuple, list):
        raise ValueError('invalid braid shape')
    permutation = list(range(n))
    for g in w:
        if type(g) is not int or not 0 < abs(g) < n:
            raise ValueError('invalid braid generator')
        i = abs(g) - 1
        permutation[i], permutation[i+1] = permutation[i+1], permutation[i]
    j = permutation[0]
    visited = 1
    while j != 0:
        j = permutation[j]
        visited += 1
    if visited != n:
        raise ValueError('requires a one-component braid closure')
    return n, w


def rank_mod(rows, columns, prime):
    """Rank of a rectangular matrix over F_p by row elimination."""
    mat = [[x % prime for x in row] for row in rows]
    rank = 0
    for j in range(columns):
        pivot = next((i for i in range(rank, len(mat)) if mat[i][j]), None)
        if pivot is None:
            continue
        mat[pivot], mat[rank] = mat[rank], mat[pivot]
        inv = pow(mat[rank][j], -1, prime)
        for i in range(rank + 1, len(mat)):
            if mat[i][j]:
                factor = mat[i][j] * inv
                for k in range(j, columns):
                    mat[i][k] = (mat[i][k] - factor * mat[rank][k]) % prime
        rank += 1
    return rank


def fox_counts(braid):
    """Return the ten total Fox counts in PRIMES order, using no seed enumeration."""
    n, word = checked_braid(braid)
    # Translation fixes every crossing relation. Anchor top color zero on strand 0.
    top = [[int(i == j + 1) for j in range(n - 1)] for i in range(n)]
    bottom = top.copy()
    for g in word:
        i = abs(g) - 1
        left, right = bottom[i], bottom[i + 1]
        if g > 0:
            bottom[i] = right
            bottom[i + 1] = [(2*y - x) % MODULUS for x, y in zip(left, right)]
        else:
            bottom[i] = [(2*x - y) % MODULUS for x, y in zip(left, right)]
            bottom[i + 1] = left
    # Keep all n closure equations after anchoring the n-1 variables.
    closure = [[b - a for a, b in zip(u, v)] for u, v in zip(top, bottom)]
    return tuple(p ** (n - rank_mod(closure, n - 1, p)) for p in PRIMES)


def brute_count(braid, p):
    """Direct full-color enumeration, used only as a small-input test oracle."""
    n, word = checked_braid(braid)
    count = 0
    for seed in itertools.product(range(p), repeat=n):
        colors = list(seed)
        for g in word:
            i = abs(g) - 1
            over, under = (i + 1, i) if g > 0 else (i, i + 1)
            colors[under] = (2 * colors[over] - colors[under]) % p
            colors[i], colors[i + 1] = colors[i + 1], colors[i]
        count += (tuple(colors) == seed)
    return count


def self_check():
    examples = [(1, []), (2, [1]), (2, [1]*3), (2, [-1]*3), (2, [1]*5),
                (3, [1, -2, 1, -2]), (3, [-1, 2, -1, 2]), (3, [1, 1, 1, -2]),
                (3, [1, 1, 1, 2, 2, 2])]
    for b in examples:
        observed = fox_counts(b)
        for j, p in enumerate(PRIMES[:4]):
            if observed[j] != brute_count(b, p):
                raise AssertionError((b, p))
    if fox_counts(examples[-1])[0] != 27 or fox_counts(examples[2])[0] != 9:
        raise AssertionError('expected p-ranks for trefoil and its connected sum')
    return {'braids': len(examples), 'primes': list(PRIMES[:4]),
            'successful_brute_comparisons': len(examples) * 4}


def distribution(keys):
    buckets = Counter(keys)
    hist = Counter(buckets.values())
    ties = sum(math.comb(k, 2) * v for k, v in hist.items())
    n = len(keys)
    return {'representatives': n, 'distinct_profiles': len(buckets),
            'singleton_names': hist[1], 'ambiguous_names': n-hist[1],
            'largest_bucket': max(hist), 'total_pairs': math.comb(n, 2),
            'unresolved_pairs': ties, 'separated_pairs': math.comb(n, 2)-ties,
            'candidate_count_mean_over_table_names': (n + 2*ties)/n,
            'bucket_size_histogram': dict(sorted(hist.items()))}


def timing(times):
    ordered = sorted(times)
    return {'total_seconds': sum(times)/1e9, 'median_ms': statistics.median(times)/1e6,
            'p95_ms': ordered[math.ceil(.95 * len(ordered))-1]/1e6,
            'max_ms': ordered[-1]/1e6}


def build_summary(index_path, queries=None):
    index = json.loads(index_path.read_bytes())
    rows = index['rows']
    if len(rows) != 2977 or len({r['name'] for r in rows}) != 2977:
        raise ValueError('expected 2977 distinct census names')
    audit = self_check()
    buckets = defaultdict(list)
    keys, elapsed = [], []
    start = perf_counter_ns()
    for r in rows:
        t = perf_counter_ns()
        profile = fox_counts(r['braid'])
        elapsed.append(perf_counter_ns() - t)
        keys.append(profile)
        buckets[profile].append(r['name'])
    build_time = (perf_counter_ns() - start)/1e9
    quandle_keys = [tuple(row['profile']) for row in rows]
    stats = {'primes': PRIMES, 'source_csv_sha256': index['csv_sha256'],
             'source_index_sha256': hashlib.sha256(index_path.read_bytes()).hexdigest(),
             'brute_force_check': audit, 'fox': distribution(keys),
             'seven_quandles': distribution(quandle_keys),
             'fox_and_seven_quandles': distribution(list(zip(keys, quandle_keys))),
             'index_build_from_decoded_braids_seconds': build_time,
             'profile_time_per_table_braid': timing(elapsed),
             'timing_scope': 'Warm Python process, one pass of 2977 validated braid profiles. Index build includes bucket insertion, excludes source file parsing, verification and reporting.',
             'per_prime_count_histogram': {p: dict(sorted(Counter(k[j] for k in keys).items()))
                                           for j, p in enumerate(PRIMES)}}
    if queries is not None:
        raw = queries.read_bytes()
        query_data = json.loads(raw)
        samples = query_data if isinstance(query_data, list) else query_data['queries']
        output, query_times = [], []
        for r in samples:
            begin = perf_counter_ns()
            profile = fox_counts(r['query'])
            candidates = buckets.get(profile, [])
            query_times.append(perf_counter_ns()-begin)
            output.append({'id': r['id'], 'group': r['group'], 'candidate_count': len(candidates),
                           'true_name_retained': r['expected_name'] in candidates})
        groups = {}
        for group in sorted({r['group'] for r in output}):
            items = [r for r in output if r['group'] == group]
            sizes = [r['candidate_count'] for r in items]
            groups[group] = {'queries': len(items), 'true_name_retained': sum(r['true_name_retained'] for r in items),
                             'candidate_count_median': statistics.median(sizes), 'candidate_count_max': max(sizes),
                             'singleton_queries': sizes.count(1)}
        stats['primed_queries'] = {'source_sha256': hashlib.sha256(raw).hexdigest(),
                                  'profile_and_bucket_lookup': timing(query_times), 'groups': groups, 'results': output}
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--braid', help='JSON string containing a single closed braid')
    parser.add_argument('--index', type=Path, default=HERE/'index.json')
    parser.add_argument('--queries', type=Path)
    parser.add_argument('--output', type=Path, default=HERE/'fox_summary.json')
    args = parser.parse_args()
    if args.braid is not None:
        print(json.dumps({'primes': PRIMES, 'counts': fox_counts(json.loads(args.braid))}))
    else:
        stats = build_summary(args.index, args.queries)
        args.output.write_text(json.dumps(stats, indent=2) + '\n')
        print(json.dumps(stats['fox']))


if __name__ == '__main__':
    main()
