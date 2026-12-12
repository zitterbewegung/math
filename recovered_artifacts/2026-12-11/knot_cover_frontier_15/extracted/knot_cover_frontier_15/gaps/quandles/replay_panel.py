"""Independently replay every pair/table count against the supplied braid words."""
import argparse
import json
from pathlib import Path
from time import perf_counter

from alternate import scalar_count
from panel import catalog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', type=Path)
    parser.add_argument('results', type=Path)
    args = parser.parse_args()
    records = [json.loads(line) for line in args.results.read_text().splitlines()]
    cases = json.loads(args.cases.read_text())
    if [r['id'] for r in records] != [r['id'] for r in cases]:
        raise ValueError('panel and results have different rows')
    checked = catalog()
    for case, row in zip(cases, records):
        t = perf_counter()
        counts = {name: [scalar_count(braid, matrix) for braid in case['pair']]
                  for name, matrix in checked.items()}
        if counts != row['counts']:
            raise ValueError(f"independent count mismatch in {row['id']}")
        first = next((name for name, (x,y) in counts.items() if x != y), None)
        verdict = 'inequivalent' if first else 'unknown'
        if row['table'] != first or row['verdict'] != verdict:
            raise ValueError(f"verdict mismatch in {row['id']}")
        print(json.dumps({'id':row['id'], 'verified':True, 'seconds':perf_counter()-t}),flush=True)


if __name__ == '__main__':
    main()
