"""Run and replay the frozen holdout at its predeclared common-lift settings."""
import argparse
import json
import multiprocessing
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import lift


def worker(tx, pair, policy, saved):
    started = perf_counter()
    try:
        if saved is None:
            cert, stats = lift.discover(pair, extra=policy["extra"], cap=policy["cap"],
                                        max_tests=policy["max_tests"])
            row = {"verdict": "equivalent" if cert else "unknown",
                   "certificate": cert, "stats": stats}
        else:
            row = {"verdict": lift.replay(pair, saved)}
    except Exception as exc:
        row = {"verdict": "error", "detail": f"{type(exc).__name__}: {exc}"}
    row["compute_s"] = perf_counter() - started
    tx.send(row)
    tx.close()


def bounded(pair, policy, saved=None):
    ctx = multiprocessing.get_context("fork")
    rx, tx = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=worker, args=(tx, pair, policy, saved))
    started = perf_counter()
    end = started + policy["deadline_s"]
    proc.start()
    tx.close()
    result = {"verdict": "timeout"}
    try:
        if rx.poll(max(0, end - perf_counter())):
            try:
                candidate = rx.recv()
                if perf_counter() <= end:
                    result = candidate
            except EOFError:
                result = {"verdict": "error", "detail": "worker closed channel"}
    finally:
        if result["verdict"] == "timeout" and proc.is_alive():
            proc.kill()
        proc.join()
        rx.close()
    return {**result, "wall_s": perf_counter() - started}


def run(out):
    from sage import all as sage_all
    from sage.version import version as sage_version
    if sage_version != "10.10":
        raise ValueError(f"SageMath 10.10 requested, found {sage_version}")
    protocol = json.loads((HERE / "selection.json").read_text())
    with out.open("w") as output:
        for case in json.loads((HERE / "cases.json").read_text()):
            found = bounded(case["pair"], protocol["initial_search"])
            cert = found.get("certificate")
            verified = None
            if cert is not None:
                verified = bounded(case["pair"], protocol["initial_search"], cert)
                if verified["verdict"] != case["expected"]:
                    raise ValueError(case["id"])
            row = {"id": case["id"], "search": found, "replay": verified}
            print(json.dumps(row, separators=(",", ":")), file=output, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "lift_runs.jsonl")
    args = parser.parse_args()
    run(args.output)


if __name__ == "__main__":
    main()
