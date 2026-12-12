"""Audit reduced and unreduced integral Khovanov homology on the 12 previous misses."""
import argparse
import json
import time
from collections import Counter
from pathlib import Path

from khoca import InteractiveCalculator

from floer import braid_diagram

ROOT = Path(__file__).resolve().parents[2]


def profile(braid, calculator):
    braid_diagram(braid)  # Checks generators, strand count and the one-component condition.
    _, word = braid
    if not word:
        return [[[0, 0, 0, 1]], [[0, -1, 0, 1], [0, 1, 0, 1]]]
    parts = []
    for reduced_or_unreduced in calculator(tuple(word)):
        multiplicity = Counter()
        for d, q, torsion, rank in reduced_or_unreduced:
            multiplicity[d, q, torsion] += rank
        if any(r < 0 for r in multiplicity.values()):
            raise ValueError('negative normalized summand multiplicity')
        parts.append([[*k, v] for k, v in sorted(multiplicity.items()) if v])
    if len(parts) != 2:
        raise ValueError('expected two homology groups')
    return parts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('out', type=Path)
    args = p.parse_args()
    source = ROOT / 'recovery' / 'portfolio_results.jsonl'
    old = [json.loads(line) for line in source.read_text().splitlines()]
    gaps = {r['id'] for r in old if r['portfolio']['verdict'] == 'unknown'}
    cases = json.loads((ROOT / 'forward' / 'data' / 'combined.json').read_text())
    calculator = InteractiveCalculator()
    with args.out.open('w') as f:
        for row in cases:
            if row['id'] not in gaps:
                continue
            start = time.perf_counter()
            left, right = (profile(b, calculator) for b in row['pair'])
            record = {'id': row['id'], 'pair': row['pair'], 'profiles': [left, right],
                      'separates': left != right, 'seconds': time.perf_counter() - start}
            f.write(json.dumps(record, separators=(',', ':')) + '\n')
            f.flush()


if __name__ == '__main__':
    main()
