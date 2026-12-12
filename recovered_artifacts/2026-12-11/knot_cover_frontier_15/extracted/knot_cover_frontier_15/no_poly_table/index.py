"""Index the first KnotInfo braid of all 2,977 prime table knots through 12 crossings.

Build: python no_poly_table/index.py build --csv /path/to/knotinfo_data_complete.csv
Query: python no_poly_table/index.py query path/to/braid.json
A query is an oriented single-component closed braid [strand_count, signed_word].
"""
import argparse
from collections import Counter
import csv
import hashlib
from itertools import combinations
import json
import math
from multiprocessing import get_context
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from gaps.covers.cover_homology import normalize
from gaps.quandles.colorings import count_colors, validate

EXPECTED_COUNTS = {3:1, 4:1, 5:2, 6:3, 7:7, 8:21, 9:49, 10:165, 11:552, 12:2176}
KNOTINFO_VERSION = '2026.11.2'


def load_catalog():
    selected = json.loads((ROOT/'gaps/results/profile.json').read_text())['minimum_subcatalog']
    path = ROOT/'gaps/quandles'
    available = json.loads((path/'tables.json').read_text())
    available.update(json.loads((path/'retrospective/tables.json').read_text()))
    return {name:validate(available[name]) for name in selected}


def quandle_profile(braid, catalog):
    verified, _ = normalize([braid, braid])
    return tuple(count_colors(verified, table) for table in catalog.values())


def lookup(braid, index, catalog):
    if index['tables'] != list(catalog):
        raise ValueError('index and query tables disagree')
    profile = list(quandle_profile(braid, catalog))
    names = [r['name'] for r in index['rows'] if r['profile'] == profile]
    return {'profile':profile, 'candidates':names}


def rows_from_csv(path):
    with path.open(encoding='utf-8',newline='') as handle:
        reader = csv.DictReader(handle, delimiter='|')
        next(reader)  # display labels below the machine-readable field names
        for row in reader:
            crossings = int(row['crossing_number'])
            if 3 <= crossings <= 12:
                words = json.loads(row['braid_notation'])
                word = words[0] if isinstance(words[0],list) else words
                yield row['name'], crossings, [max(map(abs,word))+1, word]


def distribution(profiles, columns):
    buckets = Counter(tuple(p[i] for i in columns) for p in profiles)
    multiplicities = Counter(buckets.values())
    ties = sum(count * math.comb(size,2) for size,count in multiplicities.items())
    total_pairs = math.comb(len(profiles),2)
    return dict(distinct_profiles=len(buckets), singleton_names=multiplicities[1],
                ambiguous_names=len(profiles)-multiplicities[1], largest_bucket=max(multiplicities),
                unresolved_pairs=ties, separated_pairs=total_pairs-ties,
                total_pairs=total_pairs, bucket_size_histogram=dict(sorted(multiplicities.items())))


def summarize(index):
    names = index['tables']
    rows = index['rows']
    profiles = [r['profile'] for r in rows]
    best = []
    prefixes = []
    for n in range(1,len(names)+1):
        options = []
        for cols in combinations(range(len(names)),n):
            metrics = distribution(profiles,cols)
            options.append((cols,metrics))
            if cols == tuple(range(n)):
                prefixes.append(dict(tables=names[:n],**metrics))
        cols, metrics = min(options, key=lambda item:(item[1]['unresolved_pairs'],item[0]))
        best.append(dict(tables=[names[i] for i in cols],**metrics))
    cross_sections = {}
    for crossing in EXPECTED_COUNTS:
        eligible = [r['profile'] for r in rows if r['crossings'] <= crossing]
        cross_sections[str(crossing)] = distribution(eligible,range(len(names)))
    return dict(representatives=len(rows),crossing_histogram=dict(sorted(Counter(r['crossings'] for r in rows).items())),
                full=prefixes[-1],fitted_order_prefixes=prefixes,
                minimum_unresolved_pairs_among_subsets_of_each_cardinality=best,
                all_seven_by_maximum_crossing=cross_sections)


def build(csv_path):
    start = perf_counter()
    catalog = load_catalog()
    rows = []
    for name, crossings, braid in rows_from_csv(csv_path):
        rows.append(dict(name=name,crossings=crossings,braid=braid,profile=list(quandle_profile(braid,catalog))))
    if Counter(r['crossings'] for r in rows) != EXPECTED_COUNTS or len({r['name'] for r in rows}) != len(rows):
        raise ValueError('incomplete or duplicated KnotInfo representatives')
    elapsed = perf_counter()-start
    index = dict(schema=1, scope='First KnotInfo braid representative of each prime knot name with 3–12 crossings',
                 csv_sha256=hashlib.sha256(csv_path.read_bytes()).hexdigest(),tables=list(catalog),rows=rows)
    return index, elapsed


_AUDIT_TABLES = None


def init_audit():
    global _AUDIT_TABLES
    _AUDIT_TABLES = load_catalog()


def audit_row(work):
    from gaps.quandles.alternate import scalar_count
    name, _, braid = work
    verified, _ = normalize([braid,braid])
    return name, [scalar_count(verified,table) for table in _AUDIT_TABLES.values()]


def audit(index, csv_path, workers):
    if workers < 1:
        raise ValueError('expected at least one audit worker')
    if hashlib.sha256(csv_path.read_bytes()).hexdigest() != index['csv_sha256']:
        raise ValueError('source CSV differs from the recorded version')
    if list(load_catalog()) != index['tables']:
        raise ValueError('index table order differs from the fitted catalog')
    rows = list(rows_from_csv(csv_path))
    if [(r['name'],r['crossings'],r['braid']) for r in index['rows']] != rows:
        raise ValueError('representative names, metadata or literal inputs differ from source')
    start = perf_counter()
    with get_context('spawn').Pool(workers, initializer=init_audit) as pool:
        repeated = dict(pool.imap_unordered(audit_row,rows,chunksize=6))
    expected = {row['name']:row['profile'] for row in index['rows']}
    if repeated != expected:
        raise ValueError('independent scalar count mismatch')
    digest = hashlib.sha256(json.dumps(repeated,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return dict(algorithm='Independent scalar segment-wiring CSP on source braids',workers=workers,
                representatives=len(repeated),matched_endpoint_counts=len(repeated)*len(index['tables']),
                profile_digest_sha256=digest,seconds_including_worker_setup=perf_counter()-start)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command',required=True)
    builder = commands.add_parser('build',help='create the index and exact collision statistics')
    builder.add_argument('--csv',type=Path,help='path to the KnotInfo pipe-delimited complete CSV')
    builder.add_argument('--index',type=Path,default=HERE/'index.json')
    builder.add_argument('--summary',type=Path,default=HERE/'index_summary.json')
    query = commands.add_parser('query',help='find all published representatives sharing the input counts')
    query.add_argument('braid',type=Path,help='JSON [width, signed_word]')
    query.add_argument('--index',type=Path,default=HERE/'index.json')
    checker = commands.add_parser('audit',help='recompute every table entry from the source with the scalar coloring solver')
    checker.add_argument('--csv',type=Path,required=True)
    checker.add_argument('--index',type=Path,default=HERE/'index.json')
    checker.add_argument('--workers',type=int,default=1)
    checker.add_argument('--record',type=Path,help='save audit results into an existing summary for this exact index')
    args = parser.parse_args()
    if args.command == 'audit':
        checked = audit(json.loads(args.index.read_text()),args.csv,args.workers)
        if args.record:
            saved = json.loads(args.record.read_text())
            if saved['index_sha256'] != hashlib.sha256(args.index.read_bytes()).hexdigest():
                raise ValueError('summary belongs to a different index')
            saved['independent_audit'] = checked
            args.record.write_text(json.dumps(saved,indent=2)+'\n')
        print(json.dumps(checked))
        return
    if args.command == 'query':
        print(json.dumps(lookup(json.loads(args.braid.read_text()),json.loads(args.index.read_text()),load_catalog())))
        return
    csv_path = args.csv
    if csv_path is None:
        from importlib.metadata import version
        import database_knotinfo
        if version('database-knotinfo') != KNOTINFO_VERSION:
            raise ValueError(f'install database-knotinfo=={KNOTINFO_VERSION} or supply --csv')
        csv_path = Path(database_knotinfo.__file__).parent/'csv_data/knotinfo_data_complete.csv'
    index, seconds = build(csv_path)
    args.index.write_text(json.dumps(index,separators=(',',':'))+'\n')
    stats = summarize(index)
    stats['index_generation_seconds'] = seconds
    stats['timing_scope'] = 'Single process; table validation, CSV parsing, braid validation, and all coloring counts. Excludes imports, JSON writing, and summary.'
    stats['source_csv_sha256'] = index['csv_sha256']
    stats['index_sha256'] = hashlib.sha256(args.index.read_bytes()).hexdigest()
    args.summary.write_text(json.dumps(stats,indent=2)+'\n')
    print(json.dumps({'representatives':len(index['rows']),'seconds':seconds,'full':stats['full']}))


if __name__ == '__main__':
    main()
