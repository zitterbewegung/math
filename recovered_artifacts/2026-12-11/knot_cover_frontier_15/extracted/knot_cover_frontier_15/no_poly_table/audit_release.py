"""Audit both lookup trees on all named rows and replay archived positive query proofs."""
from collections import Counter
import json
from search import HERE, KnotTable
from no_poly_table.fox import fox_counts
from no_poly_table.proof import replay


def table_audit(index, table):
    steps = Counter()
    for row in index['rows']:
        name = row['name']
        node = (table.fox_trees[fox_counts(row['braid'])] if table.fox_trees else table.tree)
        count = 0
        while node.coordinate is not None:
            node = node.children[row['profile'][node.coordinate]]
            count += 1
        steps[count] += 1
        candidates = [item['name'] for item in node.rows]
        for degree in table.cover['degrees']:
            if len(candidates) <= 1:
                break
            d = str(degree)
            value = table.cover['spectra'][name][d]
            candidates = [n for n in candidates if table.cover['spectra'][n][d] == value]
        if candidates != [name]:
            raise ValueError((name, candidates))
    return dict(sorted(steps.items()))


def main():
    index = json.loads((HERE/'index.json').read_text())
    plain = KnotTable()
    print('representatives by number of ordinary quandle coordinates requested')
    print('quandle first', table_audit(index, plain))
    print('Fox first', table_audit(index, KnotTable(fox_first=True)))
    queries = {row['id']: row for row in json.loads((HERE/'queries.json').read_text())}
    results = json.loads((HERE/'query_results.json').read_text())
    seen = set()
    for record in results:
        key = record['id']
        if key not in queries:
            if record['status'] != 'unknown':
                raise ValueError('outside control produced a match')
            continue
        q = queries[key]
        if key in seen or record['query'] != q['query'] or record['match'] != q['expected_name']:
            raise ValueError(key)
        attempt = next(x for x in record['attempts'] if x['verdict']=='equivalent')
        pair = [q['query'], plain.by_name[record['match']]]
        if replay(pair, attempt['certificate'], seconds=5)['verdict'] != 'equivalent':
            raise ValueError(key)
        seen.add(key)
    if seen != set(queries):
        raise ValueError('missing query results')
    print(f'{len(seen)} archived positive query proofs verified')


if __name__ == '__main__':
    main()
