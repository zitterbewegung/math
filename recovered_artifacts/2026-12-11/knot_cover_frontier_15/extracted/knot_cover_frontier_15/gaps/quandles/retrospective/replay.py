"""Recount retrospective witnesses. With --certificate, replay an embedded table/pair."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from alternate import scalar_count
from colorings import count_braid, validate
from scan import get_misses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--certificate', type=Path)
    args = parser.parse_args()
    if args.certificate:
        certificate = json.loads(args.certificate.read_text())
        if certificate['convention'] != 'columns[over][under]':
            raise ValueError('unexpected operation convention')
        matrix = validate(certificate['columns'])
        t = perf_counter()
        pair = certificate['pair']
        fixed = [count_braid(b,matrix) for b in pair]
        if fixed != certificate['counts'] or fixed[0] == fixed[1]:
            raise ValueError('direct braid replay failed')
        print(json.dumps({'counts':fixed,'verified':True,'seconds':perf_counter()-t}))
        return
    cases = get_misses()
    results = json.loads((HERE/'results.json').read_text())
    reports = results['hits']
    all_tables = json.loads((HERE/'tables.json').read_text())
    checked = {name:validate(columns) for name,columns in all_tables.items()}
    if set(reports) | set(results['missing']) != cases.keys() or set(reports) & set(results['missing']):
        raise ValueError('inconsistent retrospective case inventory')
    for ident, entry in reports.items():
        t = perf_counter()
        counts = [scalar_count(b,checked[entry['table']]) for b in cases[ident]]
        if counts != entry['counts'] or counts[0] == counts[1]:
            raise ValueError(f'independent replay failed for {ident}')
        print(json.dumps({'id':ident,'table':entry['table'],'counts':counts,'verified':True,'seconds':perf_counter()-t}),flush=True)


if __name__ == '__main__':
    main()
