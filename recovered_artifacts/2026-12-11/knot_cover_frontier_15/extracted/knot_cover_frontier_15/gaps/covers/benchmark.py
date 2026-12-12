"""Run the fixed degrees 2–5 on a case file and independently audit them."""

import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
from time import perf_counter
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--unresolved", type=Path, help="a frozen summary with an unknown ID list")
    args = parser.parse_args()
    t = perf_counter()
    import snappy
    import spherogram
    import sympy
    import low_index
    import cover_homology as ch
    import raw_replay
    startup = perf_counter() - t
    data = args.cases.read_bytes()
    records = json.loads(data)
    if args.unresolved:
        wanted = set(json.loads(args.unresolved.read_text())["unknown"])
        records = [row for row in records if row["id"] in wanted]
        if {r["id"] for r in records} != wanted:
            raise ValueError("missing frozen input")
    runs = []
    for case in records:
        pair = case["pair"]
        start = perf_counter()
        cert = ch.discover(pair)
        discover_s = perf_counter() - start
        start = perf_counter()
        independ = raw_replay.discover(pair)
        replay_s = perf_counter() - start
        match = cert == independ
        runs.append({"id": case["id"], "expected": case["expected"],
                     "discovery_s": discover_s, "raw_comparison_s": replay_s,
                     "independent_agreement": match, "certificate": cert})
        print(case["id"], cert and cert["separating_degree"], match, round(discover_s, 4),
              round(replay_s, 4), flush=True)
    report = {"cases_sha256": hashlib.sha256(data).hexdigest(), "python": sys.version,
              "snappy": snappy.__version__, "spherogram": spherogram.__version__,
              "sympy": sympy.__version__, "low_index": low_index.__version__,
              "degrees": ch.DEGREES, "import_seconds": startup,
              "resolved": sum(r["certificate"] is not None for r in runs),
              "all_independently_agree": all(r["independent_agreement"] for r in runs),
              "median_discovery_s": median(r["discovery_s"] for r in runs),
              "median_raw_comparison_s": median(r["raw_comparison_s"] for r in runs),
              "runs": runs}
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    if not report["all_independently_agree"]:
        raise SystemExit("independent comparison failed")


if __name__ == "__main__":
    main()
