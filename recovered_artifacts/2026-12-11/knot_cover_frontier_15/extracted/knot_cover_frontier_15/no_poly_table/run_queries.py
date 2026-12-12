"""Measure the lookup using the query braid alone, then score using the withheld table name."""
from collections import Counter
import json
from statistics import median
from time import perf_counter
from search import HERE, KnotTable


def main():
    start = perf_counter()
    table = KnotTable()
    setup_seconds = perf_counter()-start
    queries = json.loads((HERE/'queries.json').read_text())
    controls = [{'id': 'unknot', 'query': [1, []]}, {'id': 'positive-two-braid-13', 'query': [2, [1]*13]}]
    queries += [dict(row, group='outside', expected_name=None) for row in controls]
    scored = []
    for row in queries:
        result = table.lookup(row['query'])
        if result['match'] is not None and result['match'] != row['expected_name']:
            raise ValueError((row['id'], result))
        if row['expected_name'] is not None and row['expected_name'] not in result['candidates']:
            raise ValueError(('correct candidate filtered out', row['id']))
        scored.append(dict(id=row['id'], group=row['group'], expected=row['expected_name'], **result))
    stats = {}
    for group in sorted({r['group'] for r in scored}):
        sample = [r for r in scored if r['group'] == group]
        stats[group] = dict(n=len(sample), verified=sum(r['status']=='verified' for r in sample),
                            unique_candidates=sum(len(r['candidates'])==1 for r in sample),
                            median_quandles=median(len(r['coloring_tests']) for r in sample),
                            median_filter_ms=1000*median(r['filter_seconds'] for r in sample),
                            median_total_ms=1000*median(r['total_seconds'] for r in sample),
                            unknown=[r['id'] for r in sample if r['status']=='unknown'],
                            stages=dict(Counter(a['stage'] for r in sample for a in r['attempts']
                                                if a['verdict']=='equivalent')))
    (HERE/'query_results.json').write_text(json.dumps(scored, separators=(',',':'))+'\n')
    document = dict(setup_seconds=setup_seconds, summary=stats)
    (HERE/'query_summary.json').write_text(json.dumps(document,indent=2)+'\n')
    print(json.dumps(document,indent=2))


if __name__ == '__main__':
    main()
