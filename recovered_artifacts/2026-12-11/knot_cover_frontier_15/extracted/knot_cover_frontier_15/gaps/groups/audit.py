"""Replay finite-group certificates against the literal inputs from each panel."""
import json
from pathlib import Path

from colouring import verify

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(path):
    return json.loads(path.read_text())


def cases(path):
    return {record['id']:record['pair'] for record in read(path)}


def logs(path):
    return (json.loads(s) for s in path.read_text().splitlines())


def check(rows, pairs):
    count = 0
    for row in rows:
        if proof := row['certificate']:
            if verify(pairs[row['id']], proof) != 'inequivalent':
                raise ValueError(row['id'])
            count += 1
    return count


if __name__ == '__main__':
    original = cases(ROOT/'forward/data/combined.json')
    holdout = cases(HERE.parent/'holdout/cases.json')
    rest = cases(HERE.parent/'holdout/remaining/cases.json')
    for file, lookup in [('development.jsonl',original), ('holdout.jsonl',holdout),
                         ('remaining_fixed.jsonl',rest), ('remaining_expanded.jsonl',holdout|rest),
                         ('census_followup.jsonl',rest), ('search.jsonl',original)]:
        print(file, check(logs(HERE/file), lookup))
    print('followup.json', check(read(HERE/'followup.json'),holdout))
    example = read(HERE/'example_certificate.json')
    print('example', verify(read(HERE/'example_pair.json'),example))
    published = read(HERE/'published_example.json')
    print('Eisermann Example 2.18', verify(published['pair'], published))
