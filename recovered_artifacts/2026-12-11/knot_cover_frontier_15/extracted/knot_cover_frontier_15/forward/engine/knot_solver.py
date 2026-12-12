"""Compare two oriented knot closures and replay a returned certificate."""
import argparse
import json
from pathlib import Path

import solver
from closure_normal import closure_proof, replay_normal
from fast_solver import merged


def solve(pair, limit=1000, *, baseline=False):
    if len(pair) != 2:
        raise ValueError("expected a pair of braid closures")
    solver.bracket = merged
    return solver.solve(pair, limit, closure_stage=None if baseline else closure_proof)


def replay(pair, certificate):
    if certificate["method"] == "garside-closure":
        return replay_normal(pair, certificate)
    solver.bracket = merged
    return solver.replay(pair, certificate)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair", type=Path)
    parser.add_argument("--verify", type=Path)
    parser.add_argument("--limit", type=int, default=1000,
                        help="number of legacy search iterations after the front end")
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    pair = json.loads(args.pair.read_text())
    if args.verify:
        print(replay(pair, json.loads(args.verify.read_text())))
    else:
        result = solve(pair, args.limit, baseline=args.baseline)
        if result:
            replay(pair, result)
        print(json.dumps(result or {"status": "inconclusive"}, indent=2))
