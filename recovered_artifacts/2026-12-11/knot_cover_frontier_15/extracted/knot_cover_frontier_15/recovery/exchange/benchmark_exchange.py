"""Measure the bounded four-braid exchange branch and replay the saved records."""
import argparse
import json
from pathlib import Path
from time import perf_counter_ns

from exchange_moves import discover, replay
from garside import _weight


def main():
    root = Path(__file__).resolve().parents[2]
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("discover", "replay"))
    p.add_argument("--cases", type=Path, default=root / "forward/alternate/exchange_benchmark.json")
    p.add_argument("--out", type=Path, default=Path(__file__).with_name("exchange_runs.jsonl"))
    args = p.parse_args()
    rows = json.loads(args.cases.read_text())
    if args.mode == "discover":
        from sage.all import BraidGroup
        BraidGroup(4)
        with args.out.open("w") as stream:
            for row in rows:
                _weight.cache_clear()
                start = perf_counter_ns()
                cert = discover(row["pair"])
                elapsed = perf_counter_ns() - start
                verify_time = None
                if cert is not None:
                    _weight.cache_clear()
                    start = perf_counter_ns()
                    replay(row["pair"], cert)
                    verify_time = perf_counter_ns() - start
                record = {"id": row["id"], "certificate": cert, "discovery_ns": elapsed,
                          "replay_ns": verify_time, "status": "equivalent" if cert else "unknown"}
                print(json.dumps(record, separators=(",", ":")), file=stream, flush=True)
    else:
        saved = [json.loads(line) for line in args.out.read_text().splitlines()]
        for row, record in zip(rows, saved, strict=True):
            if row["id"] != record["id"]:
                raise ValueError("case id mismatch")
            cert = record["certificate"]
            if cert is not None:
                if record["status"] != replay(row["pair"], cert):
                    raise ValueError("verdict mismatch")
            elif record["status"] != "unknown":
                raise ValueError("missing certificate")
        print(f"Verified all {sum(r['certificate'] is not None for r in saved)} supplied proofs.")


if __name__ == "__main__":
    main()
