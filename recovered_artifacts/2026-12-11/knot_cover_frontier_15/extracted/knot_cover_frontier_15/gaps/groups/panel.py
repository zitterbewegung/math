import argparse
import json
from pathlib import Path
from time import perf_counter
from catalogue import catalogue
from colouring import Target, make_witness, verify

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def run(specs, max_class, output):
    all_cases = json.loads((ROOT/'forward/data/combined.json').read_text())
    unknown = json.loads((ROOT/'recovery/portfolio_results.json').read_text())['unknown']
    active = {r['id']: r['pair'] for r in all_cases if r['id'] in unknown}
    with open(output, 'w', buffering=1) as stream:
        for name, target in catalogue(specs, max_class):
            start = perf_counter()
            group = Target(target)
            setup = perf_counter() - start
            print(name, len(group.colors), len(active), flush=True)
            for id_, pair in list(active.items()):
                start = perf_counter()
                cert = make_witness(pair, group)
                elapsed = perf_counter() - start
                row = {'id': id_, 'name': name, 'class_size': len(group.colors),
                       'target_setup_s': setup, 'search_s': elapsed, 'certificate': cert}
                if cert:
                    start = perf_counter()
                    verify(pair, cert)
                    row['replay_s'] = perf_counter() - start
                    del active[id_]
                    print('FOUND', id_, name, row['replay_s'], flush=True)
                stream.write(json.dumps(row) + '\n')
            if not active:
                break
    print('Unresolved', sorted(active))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--specs', nargs='+', default=['S4','S5','P7','S6','P11','P13','S7'])
    parser.add_argument('--max-class', type=int, default=360)
    parser.add_argument('--out', type=Path, default=HERE/'search.jsonl')
    args = parser.parse_args()
    run(args.specs, args.max_class, args.out)
