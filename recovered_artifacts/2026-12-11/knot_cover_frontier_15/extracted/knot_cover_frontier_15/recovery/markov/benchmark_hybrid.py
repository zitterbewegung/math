"""Time capped hybrid discovery on the six unequal-width independent positives.

Invoke with SageMath's Python. Each row uses only its two input braids for
search. The independent-positive filter selects the evaluation stratum.
"""
import argparse
import gc
import json
import statistics
from pathlib import Path
from time import perf_counter

import sage.all
from stabilized.hybrid import canonical, discover, verify
from word_search import replacements


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--seconds', type=float, default=1.0)
    parser.add_argument('--repetitions', type=int, default=3)
    args = parser.parse_args()
    rows = []
    cases = json.loads(args.cases.read_text())
    for case in cases:
        pair = case['pair']
        if case['family'] != 'independent_positive' or pair[0][0] == pair[1][0]:
            continue
        trials = []
        cert = None
        for _ in range(args.repetitions):
            canonical.cache_clear()
            replacements.cache_clear()
            gc.collect()
            stats = {}
            start = perf_counter()
            candidate = discover(pair, seconds=args.seconds, stats=stats)
            elapsed = perf_counter() - start
            if candidate is not None:
                verdict = verify(pair, candidate)
                cert = candidate
            else:
                verdict = 'unknown'
            trials.append({**stats, 'seconds':elapsed, 'outcome':verdict})
        median_time = statistics.median(t['seconds'] for t in trials)
        rows.append({'id':case['id'], 'trials':trials, 'median_seconds':median_time,
                     'certificate':cert})
        args.output.write_text(json.dumps(rows,indent=2)+'\n')
        print(case['id'], [r['outcome'] for r in trials],
              f'{median_time:.4f}s median', flush=True)


if __name__ == '__main__':
    main()
