"""Audit exact pair degrees using raw braid exterior covers. POSIX, per-braid deadline 30 s."""
import argparse
from collections import Counter
from importlib.metadata import version
from itertools import combinations_with_replacement
import json
import math
import multiprocessing as mp
from pathlib import Path

import snappy

from pair_degree import compare, first_gcd_difference_until

HERE = Path(__file__).resolve().parent


def native_spectra(pair, cap):
    p, q = pair
    # Preserve the interchange and signs in the input, including swapped controls.
    # For the trivial one-strand diagram make a single Markov stabilization.
    strands, exponent = abs(p), abs(q)
    if strands == 1:
        word = [1]
    else:
        sign = 1 if p*q > 0 else -1
        word = [sign*i for i in range(1, strands)] * exponent
    exterior = snappy.Link(braid_closure=word).exterior(with_hyperbolic_structure=False)
    spectra = []
    for degree in range(2, cap + 1):
        covers = exterior.covers(degree, method='low_index', cover_type='all')
        counts = Counter(tuple(map(int, c.homology().elementary_divisors())) for c in covers)
        spectra.append([[list(factors), count] for factors, count in sorted(counts.items())])
    return {'parameters': list(pair), 'braid': [max(map(abs, word))+1, word], 'spectra_from_degree_two': spectra}


def worker(sender, pair, cap):
    try:
        sender.send((True, native_spectra(pair, cap)))
    except Exception as exc:
        sender.send((False, repr(exc)))
    finally:
        sender.close()


def bounded_native(pair, cap):
    ctx = mp.get_context('fork')
    receiver, sender = ctx.Pipe(False)
    job = ctx.Process(target=worker, args=(sender, pair, cap))
    job.start()
    sender.close()
    try:
        if not receiver.poll(30):
            raise TimeoutError(f'30-second native limit reached for {pair}')
        ok, data = receiver.recv()
        if not ok:
            raise RuntimeError((pair, data))
        return data
    finally:
        receiver.close()
        job.join(1)
        if job.is_alive():
            job.kill()
            job.join()
        job.close()


def numeric_audit():
    checks = 0
    for p, q in combinations_with_replacement(range(2, 126), 2):
        for cap in (2, 3, 4, 5, 7, 11, 27, 35):
            reference = next((d for d in range(2, cap) if math.gcd(d, p) != math.gcd(d, q)), cap)
            if first_gcd_difference_until(p, q, cap) != reference:
                raise AssertionError((p, q, cap))
            checks += 1
    return checks


def unique_rank_one_record(hist):
    rank_one = [(ds, multiplicity) for ds, multiplicity in hist if ds.count(0) == 1]
    if len(rank_one) != 1 or rank_one[0][1] != 1:
        raise AssertionError(('unique rank-one cover expected', hist))
    return rank_one[0][0]


def encode_group(group):
    factors = []
    for block in group['finite_cyclic_factors']:
        factors.extend([block['order']] * block['copies'])
    return factors + [0]*group['free_rank']


def run():
    cases = [(p, q) for p in range(2, 8) for q in range(p+1, 8) if math.gcd(p, q) == 1]
    cases += [(1, 1), (1, -9), (3, 2), (-2, 3), (6, 5), (12, 5), (14, 5),
              (2, 11), (4, 11), (8, 11), (3, 11), (9, 11)]
    extra_depths = {(4, 11): 8, (8, 11): 8, (3, 11): 9, (9, 11): 9}
    endpoints = [bounded_native(pair, extra_depths.get(pair, 5)) for pair in cases]
    results, reasons = [], Counter()
    for i, j in combinations_with_replacement(range(len(cases)), 2):
        left, right = (endpoints[t]['spectra_from_degree_two'] for t in (i, j))
        observed = next((d for d, (x, y) in enumerate(zip(left, right), 2) if x != y), None)
        answer = compare(cases[i], cases[j])
        if compare(cases[j], cases[i])['degree'] != observed or answer['degree'] != observed:
            raise AssertionError((cases[i], cases[j], observed, answer))
        if observed is not None:
            actual = [unique_rank_one_record(spec[observed-2]) for spec in (left, right)]
            if actual != [encode_group(g) for g in answer['rank_one_groups']]:
                raise AssertionError((cases[i], cases[j], actual, answer))
        reasons[answer['reason']] += 1
        results.append({'endpoints': [i, j], 'native_first_difference': observed,
                        'native_degree_cap': min(len(left), len(right)) + 1})
    return {'versions': {n: version(n) for n in ('snappy', 'low-index', 'spherogram')},
            'per_braid_worker_limit_seconds': 30, 'gcd_subroutine_direct_scan_cases': numeric_audit(),
            'pair_comparisons': len(results), 'reason_counts': dict(reasons), 'endpoints': endpoints,
            'pairs': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    data = run()
    output = HERE/'pair_checks.json'
    if args.write:
        output.write_text(json.dumps(data, separators=(',', ':'))+'\n')
    elif data != json.loads(output.read_text()):
        raise ValueError('computed spectra differ from the saved data')
    print(data['pair_comparisons'], 'pair comparisons;', data['gcd_subroutine_direct_scan_cases'], 'gcd checks')


if __name__ == '__main__':
    main()
