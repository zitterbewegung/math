"""Compare a local-first decision policy with direct verified geometry on identical braids."""
import argparse
from collections import Counter
import hashlib
import importlib.metadata
import json
import multiprocessing
import os
from pathlib import Path
import platform
import random
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
STRATEGIES = ("local_first", "geometry_only")
DECISIONS = {"equivalent", "inequivalent"}


def run_worker(sender, case, stage, saved):
    """Receive only the identifier, input braids and, for replay, the proof."""
    start = time.perf_counter()
    try:
        if stage == "local":
            import knot_solver
            if saved is None:
                cert = knot_solver.solve(case["pair"], limit=1000)
                row = ({"status": "success", "decision": cert["verdict"], "certificate": cert}
                       if cert else {"status": "unknown", "reason": "no certificate"})
            else:
                decision = knot_solver.replay(case["pair"], saved)
                row = {"status": "success", "decision": decision}
        else:
            import compare
            mode = "discover" if saved is None else "replay"
            result = compare.solve(case, saved, mode)
            row = {"status": "success", **result}
    except Exception as exc:
        row = {"status": "error", "reason": f"{type(exc).__name__}: {exc}"}
    row["worker_s"] = time.perf_counter() - start
    try:
        sender.send(row)
    finally:
        sender.close()


def bounded(ctx, case, stage, saved, budget):
    """Wall-clock deadline for the complete response, including fork and IPC."""
    start = time.perf_counter()
    end = start + budget
    receiver, sender = ctx.Pipe(duplex=False)
    process = ctx.Process(target=run_worker, args=(sender, case, stage, saved))
    process.start()
    sender.close()
    row = {"status": "timeout"}
    try:
        if receiver.poll(max(0, end - time.perf_counter())):
            try:
                answer = receiver.recv()
            except EOFError:
                answer = {"status": "error", "reason": "worker did not return"}
            if time.perf_counter() <= end:
                row = answer
    finally:
        receiver.close()
        if row["status"] == "timeout" and process.is_alive():
            process.kill()
        process.join()
    return {"stage": stage, "budget_s": budget, "wall_s": time.perf_counter() - start, **row}


def run_strategy(ctx, case, strategy, local_s, geometry_s):
    start = time.perf_counter()
    attempts = []
    stages = ("local", "geometry") if strategy == "local_first" else ("geometry",)
    for stage in stages:
        budget = local_s if stage == "local" else geometry_s
        response = bounded(ctx, case, stage, None, budget)
        cert = response.pop("certificate", None)
        attempts.append(response)
        if cert is not None or response["status"] == "error":
            break
    discovery_s = time.perf_counter() - start
    row = {"strategy": strategy, "discovery_s": discovery_s, "attempts": attempts,
           "certificate": cert, "chosen_stage": stage if cert is not None else None,
           "discovery_decision": response.get("decision", "unknown")}
    if cert is not None:
        # Re-fork the import-only parent. No triangulation, local solver caches,
        # or memory allocated by the successful discovery child is reused.
        replay = bounded(ctx, case, stage, cert, geometry_s)
        verified = replay["status"] == "success" and replay["decision"] == row["discovery_decision"]
        row.update(replay=replay, replay_s=replay["wall_s"],
                   decision=replay["decision"] if verified else "unknown")
    else:
        row.update(replay=None, replay_s=None, decision="unknown")
    row["discovery_plus_replay_s"] = time.perf_counter() - start
    return row


def summarize(rows):
    groups = {}
    for strategy in STRATEGIES:
        subset = [r for r in rows if r["strategy"] == strategy]
        group = {
            "n": len(subset),
            "replayed_decisions": dict(Counter(r["decision"] for r in subset)),
            "chosen_stages": dict(Counter(r["chosen_stage"] or "none" for r in subset)),
            "mismatch_ids": [r["id"] for r in subset if r["decision"] in DECISIONS
                             and r["decision"] != r["expected"]],
            "local_attempts": dict(Counter(a["status"] for r in subset for a in r["attempts"]
                                           if a["stage"] == "local")),
            "errors": [r["id"] for r in subset if any(a["status"] == "error" for a in r["attempts"])
                       or (r["replay"] and r["replay"]["status"] == "error")],
        }
        for name in ("discovery_s", "replay_s", "discovery_plus_replay_s"):
            times = [r[name] for r in subset if r[name] is not None]
            group[name] = {"n": len(times), "sum": sum(times), "median": statistics.median(times) if times else None}
        groups[strategy] = group
    keys = {(r["round"], r["id"], r["strategy"]): r for r in rows}
    pairs = [(r, keys[(r["round"], r["id"], "geometry_only")]) for r in rows if r["strategy"] == "local_first"]
    groups["paired"] = {
        "n": len(pairs),
        "local_first_faster_discovery": sum(l["discovery_s"] < g["discovery_s"] for l, g in pairs),
        "median_local_first_minus_geometry_discovery_s": statistics.median(
            l["discovery_s"] - g["discovery_s"] for l, g in pairs),
        "disagreeing_replayed_verdict_ids": [l["id"] for l, g in pairs if l["decision"] != g["decision"]],
    }
    return groups


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cases", type=Path, default=ROOT / "data" / "combined.json")
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    p.add_argument("--rounds", type=int, default=1)
    p.add_argument("--local-seconds", type=float, default=0.100)
    p.add_argument("--geometry-seconds", type=float, default=1.0)
    p.add_argument("--extra-python-path", type=Path, help="Append a fallback location for a missing package")
    args = p.parse_args()
    if min(args.rounds, args.local_seconds, args.geometry_seconds) <= 0:
        p.error("rounds and deadlines must be positive")

    start = time.perf_counter()
    sys.path[:0] = [str(ROOT / "engine"), str(ROOT / "hyper")]
    import snappy
    from snappy.sage_helper import _within_sage
    if not _within_sage:
        p.error("Verified geometry requires SnapPy with SageMath-compatible arithmetic")
    if args.extra_python_path:
        sys.path.append(str(args.extra_python_path))
    import compare
    import knot_solver
    import numpy
    import sympy
    from sage.version import version as sage_version
    startup = time.perf_counter() - start

    cases = json.loads(args.cases.read_bytes())
    if not cases or len({r["id"] for r in cases}) != len(cases):
        p.error("case IDs must be nonempty and unique")
    random.Random(99521).shuffle(cases)
    ctx = multiprocessing.get_context("fork")
    args.out.mkdir(exist_ok=True, parents=True)
    rows = []
    with (args.out / "runs.jsonl").open("w") as log:
        for rep in range(args.rounds):
            for i, item in enumerate(cases):
                case = {"id": item["id"], "pair": item["pair"]}
                order = STRATEGIES if (rep + i) % 2 == 0 else STRATEGIES[::-1]
                for position, strategy in enumerate(order):
                    r = run_strategy(ctx, case, strategy, args.local_seconds, args.geometry_seconds)
                    r.update(id=case["id"], round=rep + 1, position_in_pair=position + 1,
                             pair_index=i, expected=item["expected"], family=item["family"])
                    log.write(json.dumps(r, separators=(",", ":")) + "\n")
                    log.flush()
                    rows.append(r)
    meta = {"cases_sha256": hashlib.sha256(args.cases.read_bytes()).hexdigest(),
            "rounds": args.rounds, "local_seconds": args.local_seconds,
            "geometry_seconds": args.geometry_seconds, "replay_seconds": args.geometry_seconds,
            "import_s_excluded": startup, "python": sys.version, "platform": platform.platform(),
            "packages": {"sage": sage_version, "snappy": snappy.__version__, "numpy": numpy.__version__,
                         "sympy": sympy.__version__, "spherogram": importlib.metadata.version("spherogram")},
            "geometry_algorithm": compare.ALGORITHM, "case_order_shuffle_seed": 99521,
            "cpu_count": os.cpu_count(), "strategies": summarize(rows)}
    (args.out / "summary.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps(meta["strategies"], indent=2))
    if any(meta["strategies"][s]["mismatch_ids"] or meta["strategies"][s]["errors"] for s in STRATEGIES):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
