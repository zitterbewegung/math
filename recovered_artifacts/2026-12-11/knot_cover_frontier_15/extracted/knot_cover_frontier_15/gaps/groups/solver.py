"""Three fixed finite-group targets, chosen on the 12 development misses."""
from functools import lru_cache
import argparse
import json
from pathlib import Path

if __package__:
    from .catalogue import perm
    from .colouring import Target, make_witness, verify
else:
    from catalogue import perm
    from colouring import Target, make_witness, verify


@lru_cache(maxsize=3)
def target(index):
    n, cycles = [(5, [(0, 1, 2, 3)]), (5, [(0, 1, 2), (3, 4)]),
                 (6, [(0, 1, 2), (3, 4)])][index]
    return Target({'generators': [list(perm(n, (0, 1))), list(perm(n, tuple(range(n))))],
                   'meridian': list(perm(n, *cycles))})


def discover(pair):
    for index in range(3):
        witness = make_witness(pair, target(index))
        if witness is not None:
            return witness
    return None


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pair', type=Path)
    parser.add_argument('--verify', metavar='certificate', type=Path)
    args = parser.parse_args()
    pair = json.loads(args.pair.read_text())
    if args.verify:
        print(verify(pair, json.loads(args.verify.read_text())))
    else:
        print(json.dumps(discover(pair) or {'verdict': 'unknown'}, indent=2))
