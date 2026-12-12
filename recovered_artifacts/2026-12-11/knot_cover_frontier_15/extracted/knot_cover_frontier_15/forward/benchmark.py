"""Paired timed runs with hard per-stage deadlines. Linux/macOS fork required."""
import argparse
import json
import multiprocessing as mp
import os
import platform
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "engine"))
from garside import _weight
from knot_solver import replay, solve


def timed_solve(connection, pair, baseline, limit):
    _weight.cache_clear()
    start = time.perf_counter()
    try:
        cert = solve(pair, limit, baseline=baseline)
        elapsed = time.perf_counter() - start
        connection.send({"status": "solved" if cert else "inconclusive", "seconds": elapsed,
                         "certificate": cert})
    except Exception as err:
        connection.send({"status":"error", "error": repr(err), "seconds":time.perf_counter()-start})


def timed_replay(connection, pair, cert):
    _weight.cache_clear()
    start = time.perf_counter()
    try:
        result = replay(pair, cert)
        connection.send({"status":"verified", "verdict":result, "seconds":time.perf_counter()-start})
    except Exception as err:
        connection.send({"status":"error", "error":repr(err), "seconds":time.perf_counter()-start})


def guarded(target, args, seconds):
    ctx = mp.get_context("fork")
    receiver, sender = ctx.Pipe(duplex=False)
    process = ctx.Process(target=target, args=(sender, *args))
    process.start()
    sender.close()
    try:
        if receiver.poll(seconds):
            try:
                return receiver.recv()
            except EOFError:
                return {"status": "worker_exit", "seconds": None}
        return {"status":"timeout", "deadline_seconds": seconds, "seconds": None}
    finally:
        if process.is_alive():
            process.terminate()
        process.join()
        receiver.close()


def old_panel(out, repeats):
    cases = json.loads((ROOT / "engine/cases.json").read_text())
    rows = []
    proofs = {}
    for repeat in range(repeats):
        order = [True, False] if repeat % 2 == 0 else [False, True]
        for baseline in order:
            name = "previous" if baseline else "with_normal_form"
            for i, case in enumerate(cases):
                pair = case["pair"]
                _weight.cache_clear()
                start = time.perf_counter()
                cert = solve(pair, 1000, baseline=baseline)
                solved = time.perf_counter() - start
                _weight.cache_clear()
                start = time.perf_counter()
                verdict = replay(pair, cert) if cert else None
                checked = time.perf_counter() - start
                assert verdict == case["expected"], (i, verdict)
                rows.append(dict(repeat=repeat, method=name, case=i, discover_s=solved,
                                 replay_s=checked, certificate_type=cert["method"], verdict=verdict))
                proofs[(name,i)] = cert
    (out / "regression.json").write_text(json.dumps(rows))
    (out / "regression_certificates.json").write_text(json.dumps([
        {"method":n,"index":i,"certificate":cert} for (n,i),cert in proofs.items()]))
    for method in ["previous","with_normal_form"]:
        print(method, {metric:statistics.median(sum(r[metric] for r in rows if
              r["method"]==method and r["repeat"]==i) for i in range(repeats))
              for metric in ["discover_s","replay_s"]}, flush=True)


def heldout(out, casefile, repeats, deadline, iterations):
    cases = json.loads(casefile.read_text())
    if len({r["id"] for r in cases}) != len(cases):
        raise ValueError("duplicate case IDs")
    tasks = [(i, b) for i in range(len(cases)) for b in [False,True]]
    random.Random(1793).shuffle(tasks)
    with (out / (casefile.stem + "_results.jsonl")).open("w") as log:
        for rep in range(repeats):
            for i, baseline in tasks[::1 if rep%2==0 else -1]:
                sample = cases[i]
                row = {"id":sample["id"],"family":sample["family"],"repeat":rep,
                       "method":"previous" if baseline else "with_normal_form"}
                discovery = guarded(timed_solve, (sample["pair"],baseline,iterations), deadline)
                cert = discovery.pop("certificate", None)
                row.update(discovery=discovery, certificate=cert)
                if cert:
                    row["replay"] = guarded(timed_replay,(sample["pair"],cert),deadline)
                    if row["replay"]["status"] == "verified" and row["replay"]["verdict"] != sample["expected"]:
                        raise ValueError((row["id"], row["replay"], sample["expected"]))
                print(json.dumps(row),file=log,flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regression", action="store_true")
    parser.add_argument("--cases", type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--seconds", type=float, default=1.0)
    parser.add_argument("--limit", type=int, default=1000)
    args = parser.parse_args()
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out/"environment.json").write_text(json.dumps({"python":sys.version, "platform":platform.platform(),
          "machine":platform.machine(),"cpu_count":os.cpu_count()},indent=2))
    if args.regression:
        old_panel(out, args.repeats)
    if args.cases:
        heldout(out, args.cases,args.repeats,args.seconds,args.limit)
