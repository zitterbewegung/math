"""Broader positive-only searches on the fixed missing Vogel pairs; fresh proof replay."""
import argparse
import json
import multiprocessing as mp
from pathlib import Path
import sys
from time import monotonic

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from no_poly_table.proof import replay
from bridge_search import search, reconnections


def missing_pairs():
    panel = json.loads((ROOT/"no_poly_table/vogel_results.json").read_bytes())
    reps = {r["name"]:r["braid"] for r in json.loads((ROOT/"no_poly_table/index.json").read_bytes())["rows"]}
    missing = panel["source_crosswalk"]["corrected_twelve_names"]["names_without_expected_match"]
    for row in panel["rows"]:
        if row["name"] in missing:
            for variant in row["variants"]:
                yield row["name"], variant["handedness"], [variant["query"], reps[row["name"]]]


def one(item):
    name, side, pair = item
    log = HERE / f"{name}-{side}.json"
    history = []
    start = monotonic()
    stages = [
        dict(layers=16,width=8,slack=1,growth=1),
        dict(layers=18,width=32,slack=1,growth=1),
        dict(layers=20,width=64,slack=2,growth=1),
        dict(layers=20,width=96,slack=2,growth=2),
    ]
    data = dict(name=name, sign=side, pair=pair, method="wider-beams", attempts=history, status="unknown")
    for parameters in stages:
        elapsed = monotonic()-start
        if elapsed >= 58.5: break
        recv, send = mp.Pipe(duplex=False)
        def work(sender):
            try:
                witness = search(pair, **parameters)
                sender.send(("complete", witness))
            except Exception as err:
                sender.send(("error", repr(err)))
            finally:
                sender.close()
        t = monotonic()
        job = mp.get_context('fork').Process(target=work,args=(send,))
        job.start()
        send.close()
        try:
            if recv.poll(max(0, start + 58.5 - monotonic())):
                status, witness = recv.recv()
            else:
                status, witness = "timeout", None
        finally:
            if job.is_alive(): job.kill()
            job.join()
            recv.close()
        history.append(dict(parameters=parameters,seconds=monotonic()-t,status=status))
        if status == "error":
            raise RuntimeError(witness)
        if witness:
            cert = dict(method="diagram-bridge", pair=pair, verdict="equivalent", witness=witness)
            checked = replay(pair, json.loads(json.dumps(cert)), seconds=1)
            if checked["verdict"] != "equivalent":
                raise ValueError("independent proof replay failed")
            data.update(status="verified",certificate=cert,fresh_replay=checked)
        data["total_seconds"] = monotonic()-start
        log.write_text(json.dumps(data, separators=(",",":"))+"\n")
        print(name,side,parameters["width"],status,data["status"],round(monotonic()-start,3),flush=True)
        if witness: break


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers",type=int,default=1)
    args=p.parse_args()
    ctx=mp.get_context("fork")
    active=[]
    waiting=list(missing_pairs())
    while active or waiting:
        while waiting and len(active)<args.workers:
            job=ctx.Process(target=one,args=(waiting.pop(0),));job.start();active.append(job)
        job=active.pop(0);job.join()
        if job.exitcode:
            raise RuntimeError("experiment worker failed")


if __name__ == "__main__":
    main()
