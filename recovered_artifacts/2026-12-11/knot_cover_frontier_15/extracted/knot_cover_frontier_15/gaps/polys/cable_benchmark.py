"""Screen a panel at A=2 mod 101, optionally cross-check selected IDs in Q."""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

from cable_jones import A, BASE, PRIME, cable, discover, replay, value, weight_sectors
sys.path.insert(0, str(BASE / "forward" / "engine"))
from frontier import bracket


def cross_check(braid):
    result, peak = bracket(cable(braid))
    exact = Fraction(result)
    residue = exact.numerator * pow(exact.denominator, -1, PRIME) % PRIME
    return dict(exact=result, residue=residue, peak_pairings=peak)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--cross-check-unknowns", type=Path,
                        help="A prior benchmark JSON containing unknown IDs for optional rational arithmetic.")
    args = parser.parse_args()
    data = args.cases.read_bytes()
    extra = set(json.loads(args.cross_check_unknowns.read_bytes())["unknown"]) if args.cross_check_unknowns else set()
    rows = []
    start = perf_counter()
    value([1, []])
    prepare = perf_counter()-start
    with args.out.open("w") as log:
        for case in json.loads(data):
            pair = case["pair"]
            weight_sectors.cache_clear()
            start = perf_counter()
            proof = discover(pair)
            elapsed = perf_counter()-start
            verified_s = None
            if proof:
                weight_sectors.cache_clear()
                start = perf_counter()
                if replay(pair, json.loads(json.dumps(proof))) != case["expected"]:
                    raise ValueError(case["id"])
                verified_s = perf_counter()-start
            status = "distinguished" if proof else "outside-width" if max(b[0] for b in pair)>5 else "tie"
            row = dict(id=case["id"], pair=pair, status=status, discovery_s=elapsed,
                       certificate=proof, replay_s=verified_s)
            if case["id"] in extra:
                start = perf_counter()
                checks = [cross_check(b) for b in pair]
                exact_s = perf_counter()-start
                modular = [value(b) for b in pair]
                if [c["residue"] for c in checks] != modular:
                    raise ValueError("Temperley-Lieb implementations disagree")
                row["independent_Q_check"] = dict(sides=checks, wall_s=exact_s)
                row["modular_values"] = modular
            rows.append(row)
            print(json.dumps(row, separators=(",", ":")), file=log, flush=True)
    timings = [r["discovery_s"] for r in rows if r["status"] != "outside-width"]
    summary = dict(input_sha256=hashlib.sha256(data).hexdigest(), A=A, prime=PRIME, max_width=5,
                   import_warmup_s=prepare, counts=dict(Counter(r["status"] for r in rows)),
                   median_attempt_s=median(timings), sum_attempt_s=sum(timings),
                   independent_rational_checks=sum("independent_Q_check" in r for r in rows))
    args.out.with_suffix(".summary.json").write_text(json.dumps(summary, indent=2)+"\n")


if __name__ == "__main__":
    main()
