"""Rebuild the independently presented knots and exact polynomial collision panel."""
import argparse
import csv
import json
from collections import defaultdict
from importlib.metadata import version
from itertools import combinations
from pathlib import Path

import database_knotinfo
from spherogram import Link
from spherogram.links.links_base import lookup_DT_code_by_name
from exact_polynomials import alexander_vector, jones_vector


DATA = Path(__file__).resolve().parent
OLD_CONWAY_KT = {'11n_34', '11n_42'}
KNOTINFO = 'https://knotinfo.org/'
SPHEROGRAM = 'https://snappy.computop.org/spherogram.html'


def literature_rows():
    path = Path(database_knotinfo.__file__).parent / 'csv_data' / 'knotinfo_data_complete.csv'
    with path.open() as handle:
        rows = csv.DictReader(handle, delimiter='|')
        next(rows)  # Human-readable heading row.
        return [r for r in rows if 3 <= int(r['crossing_number']) <= 11]


def source_vector(raw):
    value = json.loads(raw)
    if isinstance(value, int):
        return [0, 0, value]
    if len(value) != 3 + value[1] - value[0]:
        raise ValueError(f'bad coefficient vector {value}')
    return value


def polynomials(row):
    a = source_vector(row['alexander_polynomial_vector'])
    j = source_vector(row['jones_polynomial_vector'])
    sign = sum(a[2:])
    if abs(sign) != 1:
        raise ValueError(row['name'])
    a = [0, len(a) - 3] + [sign * c for c in a[2:]]
    return {'alexander': a, 'jones': j}


def braid(word):
    return [1 + max(map(abs, word)), word]


def knotinfo_braid(row):
    word = json.loads(row['braid_notation'])
    if isinstance(word[0], list):
        word = word[0]
    return braid(word)


def check_polys(knot, expected):
    actual = {'alexander': alexander_vector(knot), 'jones': jones_vector(knot)}
    if actual != expected:
        raise ValueError(f'{knot}: {actual} != {expected}')


def positives(rows):
    result = []
    for row in rows:
        if not (5 <= int(row['crossing_number']) <= 7 and row['geometric_type'] == 'hyperbolic'):
            continue
        name = row['name']
        if row['symmetry_type'] not in {'fully amphicheiral', 'reversible'}:
            raise ValueError(f'{name} needs separate comparison of string orientation')
        expected = polynomials(row)
        first = knotinfo_braid(row)
        check_polys(first, expected)
        link = Link(name)
        word = link.braid_word()
        raw = braid(word)
        jones = jones_vector(raw)
        mirror = jones != expected['jones']
        if not mirror and row['symmetry_type'] != 'fully amphicheiral':
            low, high, *coeffs = jones
            if [-high, -low, *reversed(coeffs)] == jones:
                raise ValueError(f'{name} needs separate comparison of spatial orientation')
        second = braid([-x for x in word]) if mirror else raw
        check_polys(second, expected)
        result.append(dict(id=f'pos-{name}', label=name, family='independent_positive',
                           expected='equivalent', pair=[first, second], names=[name, name],
                           sources=[KNOTINFO, SPHEROGRAM], polynomials=expected,
                           symmetry_type=row['symmetry_type'], dt_source=lookup_DT_code_by_name(name),
                           vogel_mirrored=mirror))
    return result


def negatives(rows):
    result = []
    groups = defaultdict(list)
    for row in rows:
        p = polynomials(row)
        groups[tuple(p['alexander']), tuple(p['jones'])].append(row)
    for group in groups.values():
        for left, right in combinations(group, 2):
            names = [left['name'], right['name']]
            if set(names) == OLD_CONWAY_KT:
                continue
            pair = [knotinfo_braid(row) for row in (left, right)]
            p = polynomials(left)
            for knot in pair:
                check_polys(knot, p)
            result.append(dict(id='tie-' + '-'.join(names), label=' / '.join(names),
                               family='alexander_jones_tie', expected='inequivalent',
                               pair=pair, names=names, sources=[KNOTINFO], polynomials=p,
                               dt_names=[r['dt_name'] for r in (left, right)]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='replace cases.json with the regenerated cases')
    args = parser.parse_args()
    for name, pinned in [('database-knotinfo', '2026.11.2'), ('spherogram', '2.4.1'),
                         ('snappy-manifolds', '1.4')]:
        if version(name) != pinned:
            raise ValueError(f'{name} {pinned} needed')
    rows = literature_rows()
    pos, neg = positives(rows), negatives(rows)
    cases = pos + neg
    path = DATA / 'cases.json'
    if args.write:
        path.write_text(json.dumps(cases, indent=2) + '\n')
    elif cases != json.loads(path.read_text()):
        raise ValueError('regenerated corpus differs')
    print(f'{len(pos)} independent positives and {len(neg)} polynomial-tied negatives')


if __name__ == '__main__':
    main()
