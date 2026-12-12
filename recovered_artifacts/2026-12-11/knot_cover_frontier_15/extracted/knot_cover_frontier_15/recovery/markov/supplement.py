"""Verify the saved unequal-width witnesses against a separately supplied panel.

The standalone verifier runs with the Python standard library. Proof discovery
for the stabilized conjugacy certificate uses a separately installed SageMath.
"""
import argparse
import json
import statistics
from pathlib import Path
from time import perf_counter

if __package__:
    from .replay_words import verify as verify_words
    from .stabilized.hybrid import verify as verify_hybrid
else:
    from replay_words import verify as verify_words
    from stabilized.hybrid import verify as verify_hybrid


HERE = Path(__file__).resolve().parent


def replay(pair, certificate):
    """Return 'equivalent' after independently checking the supplied pair."""
    method = certificate.get('method')
    if method == 'closed-braid-word-paths':
        return verify_words(pair, certificate)
    if method == 'reduced-stabilized-conjugacy':
        return verify_hybrid(pair, certificate)
    raise ValueError('unrecognized certificate method')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', type=Path)
    parser.add_argument('--certificates', type=Path, default=HERE/'certificates.json')
    parser.add_argument('--timings', type=Path)
    parser.add_argument('--repetitions', type=int, default=5)
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error('repetitions must be positive')

    inputs = {r['id']:r['pair'] for r in json.loads(args.panel.read_text())}
    results = []
    for row in json.loads(args.certificates.read_text()):
        pair = inputs[row['id']]
        times = []
        for _ in range(args.repetitions):
            start = perf_counter()
            verdict = replay(pair, row['certificate'])
            times.append(perf_counter() - start)
        result = {'id':row['id'], 'method':row['certificate']['method'],
                  'verdict':verdict, 'replay_seconds':times,
                  'median_replay_seconds':statistics.median(times)}
        results.append(result)
        print(row['id'], verdict, f"{result['median_replay_seconds']:.6f}s median")
    if args.timings:
        args.timings.write_text(json.dumps(results,indent=2)+'\n')


if __name__ == '__main__':
    main()
