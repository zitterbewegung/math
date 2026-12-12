"""Run against an independent copy of the 55-row input panel."""
import argparse
import copy
import json
from pathlib import Path

if __package__:
    from .supplement import HERE, replay
else:
    from supplement import HERE, replay


def must_reject(pair, certificate):
    try:
        replay(pair, certificate)
    except ValueError:
        return
    raise AssertionError('malformed proof accepted')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', type=Path)
    args = parser.parse_args()
    inputs = {row['id']: row['pair'] for row in json.loads(args.panel.read_text())}
    saved = json.loads((HERE/'certificates.json').read_text())
    for row in saved:
        cert = row['certificate']
        pair = inputs[row['id']]
        if replay(pair, cert) != 'equivalent':
            raise AssertionError('valid proof failed')
        wrong = copy.deepcopy(pair)
        wrong[1][1][0] *= -1
        must_reject(wrong, cert)
        if cert['method'] == 'closed-braid-word-paths':
            damaged = copy.deepcopy(cert)
            damaged['meeting_point'][1][0] *= -1
            must_reject(pair, damaged)
            damaged = copy.deepcopy(cert)
            changed = next(step for path in damaged['paths'] for step in path
                           if step['move'][0] == 'rewrite')
            changed['move'][3] = [1, 1, 1, 1, 1, 1]
            must_reject(pair, damaged)
        else:
            assert cert['method'] == 'reduced-stabilized-conjugacy'
            damaged = copy.deepcopy(cert)
            damaged['conjugator'].append(1)
            must_reject(pair, damaged)
        print(row['id'], 'validity, input binding and tampering checks passed')


if __name__ == '__main__':
    main()
