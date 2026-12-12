"""Log actual pairs, both coefficient lists, discovery and separate recomputation."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from homfly import distinguish, measure, replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    data = args.cases.read_bytes()
    start = perf_counter()
    measure([[2, [1]], [2, [-1]]])
    setup = perf_counter() - start
    run_times = []
    replays = []
    results = []
    with args.out.open("w") as log:
        for case in json.loads(data):
            pair = case["pair"]
            start = perf_counter()
            polys = measure(pair)
            cert = distinguish(pair, polys)
            wall = perf_counter() - start
            run_times.append(wall)
            replay_time = None
            if cert:
                start = perf_counter()
                verdict = replay(pair, json.loads(json.dumps(cert)))
                replay_time = perf_counter() - start
                replays.append(replay_time)
                if verdict != case["expected"]:
                    raise ValueError("disagreement for " + case["id"])
            results.append(bool(cert))
            row = dict(id=case["id"], pair=pair, coefficients=polys, distinguishes=bool(cert),
                       discovery_s=wall, replay_s=replay_time)
            print(json.dumps(row, separators=(",", ":")), file=log, flush=True)
    summary = dict(cases_sha256=hashlib.sha256(data).hexdigest(), pairs=len(results),
                   distinguished=sum(results), ties=len(results)-sum(results), import_warmup_s=setup,
                   median_discovery_s=median(run_times), total_discovery_s=sum(run_times),
                   median_replay_s=median(replays) if replays else None,
                   replay_timing="same process, fresh Link constructed on every call")
    args.out.with_suffix(".summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
