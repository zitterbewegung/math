"""Identify an oriented knot from its braid using exact finite colorings and checked moves."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from gaps.covers.cover_homology import normalize
from gaps.quandles.colorings import count_colors
from no_poly_table.index import load_catalog
from no_poly_table.proof import confirm


@dataclass
class Partition:
    rows: list
    coordinate: int | None = None
    children: dict | None = None


def build_partition(rows, coordinates):
    """Choose the split minimizing squared bucket sizes; break ties in fitted table order."""
    best = None
    for i in coordinates:
        groups = defaultdict(list)
        for row in rows:
            groups[row['profile'][i]].append(row)
        if len(groups) > 1:
            score = (sum(len(group)**2 for group in groups.values()), i)
            if best is None or score < best[0]:
                best = score, i, groups
    if best is None:
        return Partition(rows)
    _, selected, groups = best
    remaining = [i for i in coordinates if i != selected]
    return Partition(rows, selected, {k: build_partition(v, remaining) for k, v in groups.items()})


class KnotTable:
    def __init__(self, index_file=HERE/'index.json', cover_file=HERE/'refine.json', fox_first=False, *, extended=False):
        self.confirm = confirm
        if extended:
            from extension13.moves.extended import confirm as confirm_extended
            self.confirm = confirm_extended
        data = index_file.read_bytes()
        index = json.loads(data)
        self.names = index['tables']
        self.catalog = load_catalog()
        if self.names != list(self.catalog):
            raise ValueError('the operation tables differ from the index')
        rows = index['rows']
        self.by_name = {r['name']: r['braid'] for r in rows}
        coordinates = list(range(len(self.names)))
        self.fox_trees = {}
        if fox_first:
            from no_poly_table.fox import fox_counts
            groups = defaultdict(list)
            for row in rows:
                groups[fox_counts(row['braid'])].append(row)
            self.fox_trees = {key: build_partition(group, coordinates) for key, group in groups.items()}
            self.tree = None
        else:
            self.tree = build_partition(rows, coordinates)
        self.cover = json.loads(cover_file.read_text()) if cover_file is not None else None

        if self.cover and self.cover['source_index_sha256'] != sha256(data).hexdigest():
            raise ValueError('the cover refinement belongs to another index')

    def filter_braid(self, braid):
        start = perf_counter()
        braid = normalize([braid, braid])[0]
        node = self.tree
        fox = None
        if self.fox_trees:
            from no_poly_table.fox import fox_counts
            fox = fox_counts(braid)
            node = self.fox_trees.get(fox, Partition([]))
        trace = []
        while node.coordinate is not None:
            table = self.names[node.coordinate]
            value = count_colors(braid, self.catalog[table])
            child = node.children.get(value)
            trace.append({'table': table, 'count': value, 'survivors': len(child.rows) if child else 0})
            if child is None:
                node = Partition([])
                break
            node = child
        candidates = [r['name'] for r in node.rows]
        coloring_seconds = perf_counter() - start
        filtered = candidates
        cover_tests = []
        if self.cover is not None and len(candidates) > 1:
            from no_poly_table.refine import refine_candidates
            filtered, cover_tests = refine_candidates(braid, candidates, self.cover)
        return {'query': braid, 'fox_counts': fox, 'coloring_tests': trace, 'color_candidates': candidates,
                'cover_tests': cover_tests, 'candidates': filtered, 'color_seconds': coloring_seconds,
                'filter_seconds': perf_counter()-start}

    def lookup(self, braid, seconds=1.0):
        start = perf_counter()
        filtered = self.filter_braid(braid)
        attempts = []
        answer = None
        for name in filtered['candidates']:
            result = self.confirm([braid, self.by_name[name]], seconds=seconds)
            attempts.append({'name': name, **result})
            if result['verdict'] == 'equivalent':
                answer = name
                break
        return {**filtered, 'match': answer, 'status': 'verified' if answer else 'unknown',
                'attempts': attempts, 'total_seconds': perf_counter()-start}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('braid', type=Path, help='JSON array [strands, signed generator list]')
    parser.add_argument('--seconds', type=float, default=1.0, help='proof time budget per candidate')
    parser.add_argument('--no-covers', action='store_true')
    parser.add_argument('--fox-first', action='store_true', help='start with ten modular Fox coloring counts')
    parser.add_argument('--filter-only', action='store_true', help='return candidate names without proof search')
    parser.add_argument('--extra-bridge', action='store_true',
                        help='allow a second proof budget for an additional positive diagram search')
    args = parser.parse_args()
    table = KnotTable(cover_file=None if args.no_covers else HERE/'refine.json', fox_first=args.fox_first,
                      extended=args.extra_bridge)
    braid = json.loads(args.braid.read_text())
    result = table.filter_braid(braid) if args.filter_only else table.lookup(braid, args.seconds)
    print(json.dumps(result))
