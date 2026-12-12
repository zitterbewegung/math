"""Optional filter-only comparison. Production search never imports this module."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
from no_poly_table.search import KnotTable
from gaps.covers.cover_homology import normalize
from forward.data.exact_polynomials import alexander_vector, jones_vector

SEED = 2701701
ARMS = ('quandles_and_covers','alexander_and_jones')


def vector(raw):
    value = json.loads(raw)
    if type(value) is int:
        return (0,0,value)
    lo,hi,*coeffs = value
    if len(coeffs) != hi-lo+1:
        raise ValueError('bad reference polynomial')
    return lo,hi,*coeffs


def polynomial_catalog(path):
    index = defaultdict(list)
    with path.open(encoding='utf-8',newline='') as handle:
        rows = csv.DictReader(handle,delimiter='|')
        next(rows)
        for row in rows:
            if not 3 <= int(row['crossing_number']) <= 12:
                continue
            _,_,*a = vector(row['alexander_polynomial_vector'])
            sign = sum(a)
            if abs(sign)!=1:
                raise ValueError('invalid Alexander evaluation at one')
            alexander = (0,len(a)-1,*(sign*c for c in a))
            jones = vector(row['jones_polynomial_vector'])
            index[alexander,jones].append(row['name'])
    return index


def polynomial_filter(braid, reference):
    checked = normalize([braid,braid])[0]
    key = tuple(alexander_vector(checked)),tuple(jones_vector(checked))
    return list(reference.get(key,[]))


def summary(records):
    result = {}
    for arm in ARMS:
        rows = [r[arm] for r in records]
        per_query = [median(r['elapsed_ms']) for r in rows]
        result[arm] = dict(median_query_ms=median(per_query),max_query_median_ms=max(per_query),
            max_observed_ms=max(max(r['elapsed_ms']) for r in rows),
            sum_query_medians_ms=sum(per_query),correct_name_present=sum(r['expected_present'] for r in rows),
            candidate_count_histogram=dict(sorted(Counter(len(r['candidates']) for r in rows).items())))
    result['queries'] = len(records)
    result['identical_candidate_sets'] = sum(set(r[ARMS[0]]['candidates'])==set(r[ARMS[1]]['candidates']) for r in records)
    result['quandle_filter_faster_on_query_median'] = sum(median(r[ARMS[0]]['elapsed_ms'])<median(r[ARMS[1]]['elapsed_ms']) for r in records)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv',type=Path,required=True,help='database-knotinfo 2026.11.2 complete CSV')
    parser.add_argument('--passes',type=int,default=5)
    parser.add_argument('--out',type=Path,default=HERE/'filter_comparison.json')
    args = parser.parse_args()
    if args.passes<3:
        parser.error('use at least three measured passes')
    index = json.loads((HERE/'index.json').read_text())
    if sha256(args.csv.read_bytes()).hexdigest() != index['csv_sha256']:
        raise ValueError('expected the same source CSV as the published quandle index')
    data_path = HERE/'queries.json'
    source = json.loads(data_path.read_text())
    inputs = [r['query'] for r in source]
    t = perf_counter()
    table = KnotTable()
    q_setup = perf_counter()-t
    t = perf_counter()
    polynomials = polynomial_catalog(args.csv)
    p_setup = perf_counter()-t
    if set(table.by_name) != {name for bucket in polynomials.values() for name in bucket}:
        raise ValueError('candidate catalogs cover different names')
    calls = {ARMS[0]:lambda braid:table.filter_braid(braid)['candidates'],
             ARMS[1]:lambda braid:polynomial_filter(braid,polynomials)}
    observations = [{arm:{'elapsed_ms':[],'candidates':None} for arm in ARMS} for _ in inputs]
    for sweep in range(args.passes+1):
        order = list(range(len(inputs)))
        Random(SEED+sweep).shuffle(order)
        for i in order:
            for arm in (ARMS if (sweep+i)%2 == 0 else ARMS[::-1]):
                t = perf_counter()
                candidates = calls[arm](inputs[i])
                elapsed_ms = 1000*(perf_counter()-t)
                entry = observations[i][arm]
                if sweep == 0:
                    entry['candidates'] = candidates
                else:
                    if candidates != entry['candidates']:
                        raise ValueError('filter output changed between timing passes')
                    entry['elapsed_ms'].append(elapsed_ms)
    # Query labels enter only after both arms complete all sweeps.
    for row, observation in zip(source,observations):
        observation.update(id=row['id'],group=row['group'],expected=row['expected_name'])
        for arm in ARMS:
            observation[arm]['expected_present'] = row['expected_name'] in observation[arm]['candidates']
    groups = {k:summary([r for r in observations if r['group']==k]) for k in sorted({r['group'] for r in observations})}
    output = dict(method='Exact candidate filters over the same 2977 representatives. Wall-clock timings after one uncounted warmup sweep. Each query median is taken over recorded passes.',
        schedule=dict(seed=SEED,measured_passes=args.passes,query_order='shuffled per sweep',arm_order='alternated by sweep and query index'),
        environment=dict(python=sys.version,platform=platform.platform(),packages={n:version(n) for n in ['numpy','sympy','regina']},
            database_knotinfo='2026.11.2',source_csv_sha256=index['csv_sha256'],query_sha256=sha256(data_path.read_bytes()).hexdigest(),
            openblas_threads=os.getenv('OPENBLAS_NUM_THREADS'),omp_threads=os.getenv('OMP_NUM_THREADS')),
        index_setup_seconds={ARMS[0]:q_setup,ARMS[1]:p_setup},
        setup_scope='Quandle arm loads the saved counts and covers and builds the adaptive query tree. Polynomial arm loads the tabulated coefficient pairs and builds a dictionary. Initial generation of those source data and imports are excluded.',
        table_reference=dict(names=len(table.by_name),polynomial_distinct_vectors=len(polynomials),
            polynomial_unique_names=sum(len(v)==1 for v in polynomials.values()),
            polynomial_largest_bucket=max(map(len,polynomials.values()))),
        groups=groups,pooled=summary(observations),records=observations)
    args.out.write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(dict(groups=groups,pooled=output['pooled'],setup=output['index_setup_seconds'])))


if __name__ == '__main__':
    main()
