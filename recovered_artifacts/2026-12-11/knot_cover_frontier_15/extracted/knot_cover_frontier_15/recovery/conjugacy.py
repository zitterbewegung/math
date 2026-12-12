"""Find a braid conjugator in Sage, then verify it without Sage.

Usage from the directory containing recovery and forward (Sage 10.10,
libbraiding, numpy, sympy installed):

    python recovery/conjugacy.py benchmark --out recovery/conjugacy_runs.jsonl
    python recovery/conjugacy.py verify path/to/pair.json path/to/certificate.json

Discovery uses the convention u*d = d*v. Paths connect the two input
braids to u and v by individually checkable closure-preserving moves.
"""

import argparse
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
FORWARD = HERE.parent / "forward"
sys.path.insert(0, str(FORWARD / "engine"))
METHOD = "braid-conjugator-v1"


def _validate_pair(pair):
    from certify import validate

    if not isinstance(pair, list) or len(pair) != 2:
        raise ValueError("expected two input braids")
    for braid in pair:
        validate(braid)


def conjugator(left, right):
    """Return signed Artin indices d with left*d = d*right, or None."""
    (n, u), (m, v) = left, right
    if n != m:
        return None
    if n < 3:
        # B1 is trivial, and in B2 the exponent sum identifies the element.
        if sum(1 if g > 0 else -1 for g in u) == sum(1 if g > 0 else -1 for g in v):
            return []
        return None

    from sage.all import BraidGroup

    braid_group = BraidGroup(n)
    d = braid_group(u).conjugating_braid(braid_group(v))
    if d is None:
        return None
    return [int(letter) for letter in d.Tietze()]


def _find(pair, normalized):
    from simplify import normalize

    _validate_pair(pair)
    paths = [normalize(b) if normalized else [b] for b in pair]
    left, right = [path[-1] for path in paths]
    if left[0] != right[0]:
        return "different_strand_counts", None
    d = conjugator(left, right)
    if d is None:
        return "no_braid_conjugator", None
    return "equivalent", {
        "method": METHOD,
        "paths": paths,
        "conjugator": d,
        "verdict": "equivalent",
    }


def discover(pair, normalized=False):
    """Return a verified closure-equivalence certificate or None."""
    _, certificate = _find(pair, normalized)
    if certificate is not None:
        replay(pair, certificate)
    return certificate


def replay(pair, certificate):
    """Check elementary moves and the Garside equality u*d = d*v."""
    from certify import forward_step, validate
    from garside import equivalent

    _validate_pair(pair)
    if certificate.get("method") != METHOD or certificate.get("verdict") != "equivalent":
        raise ValueError("wrong certificate method or verdict")
    paths = certificate.get("paths")
    if not isinstance(paths, list) or len(paths) != 2:
        raise ValueError("expected two paths")
    for braid, path in zip(pair, paths):
        if not isinstance(path, list) or not path or path[0] != braid:
            raise ValueError("incorrect path start")
        for state in path:
            validate(state)
        for src, dst in zip(path, path[1:]):
            if not (forward_step(src, dst) or forward_step(dst, src)):
                raise ValueError("invalid closure move")
    (n, u), (m, v) = [path[-1] for path in paths]
    if n != m:
        raise ValueError("conjugacy requires matching strand counts")
    d = certificate.get("conjugator")
    if not isinstance(d, list) or any(type(i) is not int or not 0 < abs(i) < n for i in d):
        raise ValueError("invalid signed Artin conjugator")
    if not equivalent(n, u + d, d + v):
        raise ValueError("conjugator fails the braid equality u*d = d*v")
    return "equivalent"


def benchmark(cases_file, out_file):
    from garside import _weight
    from sage.all import BraidGroup  # warm package imports before the timed sweep
    from simplify import normalize

    cases = json.loads(cases_file.read_text())
    with out_file.open("w") as output:
        for case in cases:
            if case["expected"] != "equivalent":
                continue
            for normalized in (False, True):
                _weight.cache_clear()
                t0 = time.perf_counter_ns()
                status, cert = _find(case["pair"], normalized)
                elapsed = time.perf_counter_ns() - t0
                verified_ns = None
                if cert is not None:
                    _weight.cache_clear()
                    t0 = time.perf_counter_ns()
                    replay(case["pair"], cert)
                    verified_ns = time.perf_counter_ns() - t0
                row = {
                    "id": case["id"], "normalized": normalized, "status": status,
                    "discovery_ns": elapsed, "replay_ns": verified_ns, "certificate": cert,
                }
                print(json.dumps(row, separators=(",", ":")), file=output, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--extra-python-path", type=Path,
                   help="append a site-packages directory containing optional engine dependencies")
    subs = p.add_subparsers(dest="mode", required=True)
    b = subs.add_parser("benchmark")
    b.add_argument("--cases", type=Path, default=FORWARD / "data/combined.json")
    b.add_argument("--out", type=Path, required=True)
    d = subs.add_parser("discover")
    d.add_argument("pair", type=Path)
    d.add_argument("--normalized", action="store_true")
    v = subs.add_parser("verify")
    v.add_argument("pair", type=Path)
    v.add_argument("certificate", type=Path)
    args = p.parse_args()
    if args.extra_python_path is not None:
        sys.path.append(str(args.extra_python_path))
    if args.mode == "benchmark":
        benchmark(args.cases, args.out)
    elif args.mode == "discover":
        print(json.dumps(discover(json.loads(args.pair.read_text()), args.normalized)))
    else:
        print(replay(json.loads(args.pair.read_text()), json.loads(args.certificate.read_text())))


if __name__ == "__main__":
    main()
