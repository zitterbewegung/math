"""Measure the two-pass bridge method with fresh, wall-clock-limited workers."""
import argparse
from collections import Counter
import hashlib
import json
import multiprocessing
from pathlib import Path
from statistics import median
from time import perf_counter

from deep_pickup import measured_discover, replay


def worker(connection, pair, certificate):
    try:
        if certificate is None:
            cert, stage = measured_discover(pair)
            if cert is None:
                result = {"status": "exhausted"}
            else:
                cert = json.loads(json.dumps(cert))
                result = dict(status="verified", stage=stage, certificate=cert, verdict=replay(pair, cert))
        else:
            result = dict(status="verified", verdict=replay(pair, certificate))
    except Exception as exc:
        result = dict(status="error", error=repr(exc))
    try:
        connection.send(result)
    finally:
        connection.close()


def bounded(pair, seconds, certificate=None):
    context = multiprocessing.get_context("fork")
    start = perf_counter()
    receiver, sender = context.Pipe(duplex=False)
    proc = context.Process(target=worker, args=(sender, pair, certificate))
    proc.start()
    sender.close()
    result = {"status": "timeout"}
    try:
        if receiver.poll(max(0, seconds - (perf_counter()-start))):
            received = receiver.recv()
            if perf_counter()-start < seconds:
                result = received
    finally:
        if proc.is_alive():
            proc.kill()
        proc.join()
        proc.close()
        receiver.close()
    return dict(result, wall_seconds=perf_counter()-start)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cases", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--seconds", type=float, default=1.0)
    args = p.parse_args()
    data = args.cases.read_bytes()
    stats = Counter()
    times = []
    checks = []
    with args.out.open("w") as stream:
        for case in json.loads(data):
            result = bounded(case["pair"], args.seconds)
            cert = result.get("certificate")
            verified = bounded(case["pair"], args.seconds, cert) if cert else None
            if result["status"] == "error" or (cert and (
                    verified.get("verdict") != "equivalent" or case["expected"] != "equivalent")):
                raise ValueError("unexpected result for " + case["id"])
            stats[result.get("stage", result["status"])] += 1
            times.append(result["wall_seconds"])
            if verified:
                checks.append(verified["wall_seconds"])
            row = dict(id=case["id"], pair=case["pair"], expected=case["expected"],
                       discovery=result, fresh_replay=verified)
            print(json.dumps(row, separators=(",", ":")), file=stream, flush=True)
    summary = dict(cases_sha256=hashlib.sha256(data).hexdigest(), input_count=len(times),
                   seconds=args.seconds, counts=dict(stats), median_discovery_s=median(times),
                   total_discovery_s=sum(times), replays=len(checks),
                   median_fresh_replay_s=median(checks) if checks else None)
    args.out.with_suffix(".summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
