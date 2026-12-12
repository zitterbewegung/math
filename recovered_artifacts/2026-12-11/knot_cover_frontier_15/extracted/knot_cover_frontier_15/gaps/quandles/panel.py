"""Run the four frozen tables on literal pairs in a JSON panel."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

from colorings import count_colors, validate

HERE = Path(__file__).resolve().parent


def catalog():
    frozen = json.loads((HERE / 'protocol.json').read_text())
    source = (HERE / 'tables.json').read_bytes()
    if hashlib.sha256(source).hexdigest() != frozen['table_file_sha256']:
        raise ValueError('frozen table hash mismatch')
    tables = json.loads(source)
    return {name: validate(tables[name]) for name in frozen['order']}


def evaluate(pair, tables, counter=count_colors):
    if len(pair) != 2:
        raise ValueError('expected two braid inputs')
    counts = {name: [counter(b, table) for b in pair] for name, table in tables.items()}
    first = next((name for name, (x,y) in counts.items() if x != y), None)
    status = 'inequivalent' if first else 'unknown'
    return {'verdict': status, 'table': first, 'counts': counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', type=Path)
    parser.add_argument('--pair', action='store_true', help='input is a single pair [[width, word], [width, word]]')
    parser.add_argument('--verify', type=Path, help='independently verify a previously saved single-pair result')
    args = parser.parse_args()
    if args.verify and not args.pair:
        parser.error('--verify requires --pair')
    obj = json.loads(args.cases.read_text())
    tables = catalog()
    if args.pair:
        if args.verify:
            from alternate import scalar_count
            expected = json.loads(args.verify.read_text())
            result = evaluate(obj, tables, scalar_count)
            if expected != result:
                raise ValueError('reported counts or verdict disagree with independent replay')
            print(json.dumps({'verified': True, **result}))
            return
        print(json.dumps(evaluate(obj, tables)))
        return
    for row in obj:
        t = perf_counter()
        result = evaluate(row['pair'], tables)
        print(json.dumps({'id': row['id'], **result, 'seconds': perf_counter()-t}), flush=True)


if __name__ == '__main__':
    main()
