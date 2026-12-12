"""Compute and replay an F_2 knot Floer obstruction directly from two closed braids."""
import argparse
import json
import sys
from pathlib import Path

from knot_floer_homology import pd_to_hfk

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'recovery' / 'diagram'))
from bridge_check import braid_diagram, renumber

METHOD = 'hat-knot-floer-F2-v1'


def signed_pd(braid):
    """Number arcs in the oriented closure traversal and list quadrants counterclockwise."""
    visits = braid_diagram(braid)
    # Cyclically adjacent visits to a crossing bound a removable monogon on S².
    while visits:
        kink = next((v >> 2 for i, v in enumerate(visits)
                     if v >> 2 == visits[i - 1] >> 2), None)
        if kink is None:
            break
        visits = renumber(v for v in visits if v >> 2 != kink)
    pd = [[None] * 4 for _ in range(len(visits) // 2)]
    for i, v in enumerate(visits):
        over, positive = bool(v & 2), bool(v & 1)
        slot = (3 if positive else 1) if over else 0
        crossing = pd[v >> 2]
        crossing[slot] = i
        crossing[(slot + 2) % 4] = (i + 1) % len(visits)
    return pd


def profile(pd):
    if not pd:
        return {'ranks': [[0, 0, 1]], 'tau': 0, 'nu': 0, 'epsilon': 0}
    floer = pd_to_hfk(pd, prime=2)
    ranks = [[a, m, rank] for (a, m), rank in sorted(floer['ranks'].items())]
    return {'ranks': ranks, **{k: floer[k] for k in ('tau', 'nu', 'epsilon')}}


def endpoints(pair):
    if not isinstance(pair, (tuple, list)) or len(pair) != 2:
        raise ValueError('expected exactly two closed braids')
    return [profile(signed_pd(b)) for b in pair]


def certificate(pair, values):
    if values[0] == values[1]:
        return None
    return {'method': METHOD, 'verdict': 'inequivalent', 'pair': pair, 'profiles': values}


def discover(pair):
    return certificate(pair, endpoints(pair))


def verify(pair, proof):
    expected = discover(pair)
    if expected is None or json.dumps(proof, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError('knot Floer certificate failed replay')
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('pair', type=Path)
    p.add_argument('--verify', type=Path)
    args = p.parse_args()
    pair = json.loads(args.pair.read_text())
    if args.verify:
        verify(pair, json.loads(args.verify.read_text()))
        print(json.dumps({'verdict': 'inequivalent', 'verified': True}))
    else:
        proof = discover(pair)
        print(json.dumps(proof or {'verdict': 'unknown'}))


if __name__ == '__main__':
    main()
