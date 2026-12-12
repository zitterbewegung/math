"""Exercise fixed-budget finite group search per pair, including all misses."""
import argparse
import json
from pathlib import Path
from time import perf_counter
from solver import discover, target, verify


def run(cases, output):
    start = perf_counter()
    for index in range(3):
        target(index)
    setup = perf_counter() - start
    with output.open('w') as stream:
        for row in cases:
            start = perf_counter()
            witness = discover(row['pair'])
            elapsed = perf_counter()-start
            record = {'id': row['id'], 'family': row['family'], 'verdict': 'unknown',
                      'search_s': elapsed, 'shared_target_setup_s': setup,
                      'certificate': witness}
            if witness is not None:
                start = perf_counter()
                record['verdict'] = verify(row['pair'], witness)
                record['replay_s'] = perf_counter()-start
            stream.write(json.dumps(record)+'\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cases', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--unknown', type=Path, help='restrict to IDs named by this legacy summary')
    args = p.parse_args()
    rows = json.loads(args.cases.read_text())
    if args.unknown:
        selected = set(json.loads(args.unknown.read_text())['unknown'])
        rows = [r for r in rows if r['id'] in selected]
    run(rows, args.output)
