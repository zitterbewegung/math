"""Discover on literal pairs or verify a saved set of JSON Lines certificates."""
import argparse
import json
import time
from pathlib import Path

from bridge_check import braid_diagram, verify
from bridge_search import search


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('cases')
    parser.add_argument('output')
    parser.add_argument('--replay', metavar='CERTIFICATES')
    parser.add_argument('--layers', type=int, default=6)
    parser.add_argument('--width', type=int, default=16)
    parser.add_argument('--slack', type=int, default=1)
    parser.add_argument('--growth', type=int, default=1)
    parser.add_argument('--ids', nargs='*')
    args = parser.parse_args()

    inputs = json.loads(Path(args.cases).read_text())
    by_id = {row['id']: row['pair'] for row in inputs}
    if args.replay:
        rows = [json.loads(s) for s in Path(args.replay).read_text().splitlines()]
        checked = []
        for row in rows:
            if row.get('certificate') is not None:
                checked.append({
                    'id': row['id'],
                    'verified': verify(by_id[row['id']], row['certificate']),
                })
        Path(args.output).write_text(json.dumps(checked, indent=2) + '\n')
        print(f'Independently replayed {len(checked)} supplied certificates')
        return

    with open(args.output, 'w') as out:
        for name, pair in by_id.items():
            if args.ids is not None and name not in args.ids:
                continue
            start = time.perf_counter()
            # The proof language covers one-component inputs.
            try:
                for braid in pair:
                    braid_diagram(braid)
            except ValueError as err:
                row = {'id': name, 'verified': False, 'certificate': None,
                       'reason': str(err), 'discovery_seconds': None, 'replay_seconds': None}
            else:
                cert = search(pair, args.layers, args.width, args.slack, args.growth)
                elapsed = time.perf_counter() - start
                start = time.perf_counter()
                ok = bool(cert and verify(pair, cert))
                replay = time.perf_counter() - start if cert else None
                row = {'id': name, 'discovery_seconds': elapsed, 'verified': ok,
                       'replay_seconds': replay, 'certificate': cert}
            out.write(json.dumps(row, separators=(',', ':'))+'\n')
            out.flush()
            print(name, row['verified'], row['discovery_seconds'], flush=True)


if __name__ == '__main__':
    main()
