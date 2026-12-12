"""Reproduce the catalog screen and frozen table data from RiG/GAP source files."""
import argparse
import json
from pathlib import Path
import re

import numpy as np

from colorings import ROOT, count_colors, validate

HERE = Path(__file__).resolve().parent
PATTERN = re.compile(r'QUANDLES\[(\d+)\]\.rack\[(\d+)\]\s*:=\s*rec\(\s*size\s*:=\s*\d+,'
                     r'\s*matrix\s*:=\s*(\[.*?\])\s*,?\s*\)', re.S)


def candidates(rig_dir, classes_dir):
    small = rig_dir / 'small'
    result = []
    for src in [small/'quandles.gi', *sorted(small.glob('q*.g'))]:
        for size, ix, matrix in PATTERN.findall(src.read_text()):
            name = f'rig-{size}-{ix}'
            result.append(((int(size),int(ix)), name, np.asarray(json.loads(matrix)) - 1))
    for file in sorted(classes_dir.glob('rigclass-*.json')):
        _, _, size, ix = map(int, file.stem.split('-')[1:])
        result.append(((size,ix), file.stem, np.asarray(json.loads(file.read_text()))))
    return [(name, matrix) for _, name, matrix in sorted(result, key=lambda x:(x[0],x[1]))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rig_dir', type=Path, help='checkout of the pinned RiG commit')
    parser.add_argument('classes_dir', type=Path, help='directory produced by generate_classes.g')
    args = parser.parse_args()
    rows = json.loads((ROOT/'forward/data/combined.json').read_text())
    requested = set(json.loads((ROOT/'recovery/portfolio_results.json').read_text())['unknown'])
    pairs = {r['id']:r['pair'] for r in rows if r['id'] in requested}
    if pairs.keys() != requested:
        raise ValueError('development pair missing')
    available, coverage, reported, hit = {}, {}, {}, set()
    examined = 0
    for name, tab in candidates(args.rig_dir,args.classes_dir):
        try:
            table = validate(tab)
        except ValueError as err:
            if str(err) == 'pinning requires a transitive action':
                continue
            raise
        observed = {ident: [count_colors(b,table) for b in pair] for ident,pair in pairs.items()}
        different = {k for k,(a,b) in observed.items() if a != b}
        examined += 1
        if different:
            available[name] = tab
            coverage[name] = different
            reported[name] = observed
            hit.update(different)
        if requested == hit:
            break
    if hit != requested:
        raise ValueError('some development pairs have no witness')
    remaining = requested.copy()
    chosen = []
    while remaining:
        best = max(coverage, key=lambda k: (len(coverage[k] & remaining),-len(available[k])))
        chosen.append(best)
        remaining -= coverage[best]
    tables = {q: available[q].tolist() for q in chosen}
    witnesses = {}
    for ident in pairs:
        name = next(q for q in chosen if ident in coverage[q])
        witnesses[ident] = {'table':name,'counts':reported[name][ident]}
    if tables != json.loads((HERE/'tables.json').read_text()) or witnesses != json.loads((HERE/'witnesses.json').read_text()):
        raise ValueError('regenerated catalog or counts differ')
    print(json.dumps({'examined_connected_tables':examined,'selected':chosen,'verified':len(witnesses)}))


if __name__ == '__main__':
    main()
