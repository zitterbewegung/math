"""Verify the saved quandle witnesses from the literal braid words by two methods."""
import argparse
import json
from pathlib import Path
from time import perf_counter

from colorings import ROOT, count_braid, count_colors, validate

HERE = Path(__file__).resolve().parent


def replay(cases, tables, witnesses):
    rows = {row['id']: row['pair'] for row in cases}
    checked = {name: validate(matrix) for name, matrix in tables.items()}
    for ident, witness in witnesses.items():
        tab = checked[witness['table']]
        pair = rows[ident]
        t = perf_counter()
        propagated = [count_colors(item, tab) for item in pair]
        propagation_s = perf_counter() - t
        t = perf_counter()
        fixed = [count_braid(item, tab) for item in pair]
        fixed_s = perf_counter() - t
        if propagated != fixed or fixed != witness['counts'] or fixed[0] == fixed[1]:
            raise ValueError(f'quandle witness failed for {ident}')
        yield dict(id=ident, table=witness['table'], counts=fixed,
                   propagation_seconds=propagation_s, braid_seconds=fixed_s)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cases', type=Path, default=ROOT / 'forward/data/combined.json')
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text())
    tables = json.loads((HERE / 'tables.json').read_text())
    witnesses = json.loads((HERE / 'witnesses.json').read_text())
    for record in replay(cases, tables, witnesses):
        print(json.dumps(record), flush=True)


if __name__ == '__main__':
    main()
