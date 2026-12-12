"""Budgeted strong and warm sampling benchmark."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path
from random import Random
import json
import os
import platform
import resource
import signal
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parent
METHODS = ("module", "qsim", "aer_mps", "tensor", "dd", "walsh")
CAP_MIB = 2200
SHOTS = 1000
SEED = 441
THREADS = {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
           "NUMBA_NUM_THREADS": "1", "RAYON_NUM_THREADS": "1", "NUMEXPR_NUM_THREADS": "1"}


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def emit(stage, **kwargs):
    print(json.dumps(dict(stage=stage, peak_mib=rss(), **kwargs)), flush=True)


def support_check(samples, case):
    n = case["n"]
    parity = []
    for mask, gap in case["check_parity_gaps"]:
        exact = gap / (1 << n)
        odd = sum((s & mask).bit_count() & 1 for s in samples)
        observed_odd = odd / len(samples)
        expected_odd = (1 - exact) / 2
        parity.append(dict(mask=mask, observed_odd=observed_odd, expected_odd=expected_odd,
                           absolute_error=abs(observed_odd-expected_odd)))
    return parity


def worker(method, path):
    case = json.loads(Path(path).read_text())
    n, terms, labels = case["n"], case["anf"], case["outputs"]
    from adapters import adapter, TensorBudget
    start = time.perf_counter
    make = adapter(method)
    emit("boot")
    t = start()
    try:
        plan = make(n, terms)
    except ValueError as e:
        if method == "module" and str(e).startswith(("no verified", "no candidate", "conditional dual", "geometry", "kernel consensus")):
            emit("declined", cold_s=start()-t, reason=str(e))
            return
        raise
    prep = start() - t
    emit("prepared", prep_s=prep, meta=plan.get("meta", {}))
    t = start()
    try:
        probabilities = plan["probabilities"](labels)
    except TensorBudget as e:
        emit("guard", prep_s=prep, cold_s=prep+start()-t, reason=str(e))
        return
    elapsed = start()-t
    float_probs = [float(p) for p in probabilities]
    ref_gaps = case["signed_gaps"]
    errors = {}
    if ref_gaps is not None:
        ref = [Fraction(g*g, 1 << (2*n)) for g in ref_gaps]
        errors["max_abs"] = max(abs(p-float(g)) for p,g in zip(float_probs,ref))
        errors["max_rel_nonzero"] = max((abs(p-float(g))/float(g) for p,g in zip(float_probs,ref) if g), default=0)
        errors["max_leakage_at_zero"] = max((abs(p) for p,g in zip(float_probs,ref) if not g), default=None)
        if method in ("module","walsh"):
            assert probabilities == ref
    emit("cold", prep_s=prep, query_s=elapsed, cold_s=prep+elapsed,
         probabilities=float_probs, exact_fractions=[str(p) for p in probabilities] if method in ("module","walsh") else None,
         **errors)
    t = start()
    try:
        samples = list(plan["sample"](SHOTS))
    except TensorBudget as e:
        emit("guard", warm_attempt_s=start()-t, reason=str(e))
        return
    dt = start()-t
    assert len(samples) == SHOTS and all(0 <= s < 1 << n for s in samples)
    emit("warm", warm_s=dt, shots=len(samples), exact_integer_sampler=method in ("module","walsh"),
         samples=samples, parity=support_check(samples, case))


def busy_rss(pid):
    # Linux RSS is charged once per process, including all native threads.
    try:
        with open(f"/proc/{pid}/status") as stream:
            for line in stream:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1])/1024
    except (FileNotFoundError, ProcessLookupError):
        pass
    return 0


def job(method, case, cpu, result_dir, retry=0):
    key = f"{case.stem}_{method}" + (f"_repeat{retry}" if retry else "")
    log = result_dir / f"{key}.jsonl"
    err = result_dir / f"{key}.stderr"
    outcome = dict(method=method, case=case.stem, cpu=cpu, repeat=retry)
    n = json.loads(case.read_text())["n"]
    if method in ("qsim","walsh") and (24 * (1 << n)) > CAP_MIB * (1 << 20):
        outcome.update(status="dense_state_budget", vector_mib=8*(1 << n)/(1<<20))
        return outcome
    earliest = time.monotonic()
    boot_limit, time_limit = 75, (int(os.environ.get("IQP_OURS_SECONDS",300)) if method=="module"
                                  else int(os.environ.get("IQP_BASE_SECONDS",32)))
    limit = earliest + boot_limit
    last_size = 0
    stage = "startup"
    peak = 0
    with log.open("w") as stdout, err.open("w") as stderr:
        p = subprocess.Popen(["taskset", "-c", str(cpu), sys.executable, __file__, "--worker",
                              method, str(case)], stdout=stdout, stderr=stderr,
                             env=os.environ | THREADS, start_new_session=True)
        while p.poll() is None:
            peak = max(peak, busy_rss(p.pid))
            size = log.stat().st_size
            if size != last_size:
                content = log.read_text()
                found = "warm" if '"stage": "warm"' in content else (
                    "sampling" if '"stage": "cold"' in content else (
                        "setup" if '"stage": "boot"' in content else stage))
                if found != stage:
                    deadline = 75 if found=="warm" else (95 if method=="module" else 45) if found=="sampling" else time_limit
                    limit = time.monotonic() + deadline
                    stage = found
                last_size = size
            if peak > CAP_MIB or time.monotonic() > limit:
                outcome.update(status=("memory_limit" if peak > CAP_MIB else "timeout"), stopped_at=stage)
                try:
                    os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait()
                break
            time.sleep(0.045)
        if p.returncode and "status" not in outcome:
            outcome.update(status="error", error=err.read_text()[-1600:], returncode=p.returncode)
    outcome["elapsed_supervised_s"] = time.monotonic() - earliest
    for line in log.read_text().splitlines():
        row = json.loads(line)
        peak = max(peak, row.pop("peak_mib"))
        tag = row.pop("stage")
        if tag == "guard":
            outcome.update(status="tensor_size_guard", **row)
        if tag == "declined":
            outcome.update(status="declined", **row)
        if tag in ("prepared","cold","warm"):
            outcome.update({k:v for k,v in row.items() if k not in ("samples","exact_fractions","probabilities","meta","parity")})
            if tag=="warm":
                outcome["max_parity_abs_error"] = max((p["absolute_error"] for p in row["parity"]),default=None)
                outcome["status"]="ok"
    outcome["peak_mib"] = peak
    outcome.setdefault("status","no_result")
    return outcome


def main(args):
    result_dir = ROOT/"results"/args.out
    result_dir.mkdir(parents=True, exist_ok=True)
    cpus = sorted(os.sched_getaffinity(0))
    import queue
    slots = queue.Queue()
    for cpu in (args.cpus or cpus[:args.jobs]):
        slots.put(cpu)
    fixtures = sorted((ROOT/"cases").glob("*.json"),key=lambda p:(p.stem.startswith("random"),int(p.stem.lstrip("hiddenrandom"))))
    if args.cases:
        fixtures = [p for p in fixtures if p.stem in args.cases]
    pairs = [(m,p) for p in fixtures for m in args.methods]
    if args.large_first:
        pairs.reverse()
    def run(pair):
        cpu=slots.get()
        try:
            return job(*pair,cpu,result_dir)
        finally:
            slots.put(cpu)
    with (result_dir/"summary.jsonl").open("w") as f, ThreadPoolExecutor(max_workers=slots.qsize()) as pool:
        for t in as_completed([pool.submit(run,pair) for pair in pairs]):
            row=t.result()
            line=json.dumps(row)
            f.write(line+"\n")
            f.flush()
            print(line,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker",nargs=2)
    p.add_argument("--out",default="main")
    p.add_argument("--methods",choices=METHODS,nargs="+",default=list(METHODS))
    p.add_argument("--cases",nargs="+")
    p.add_argument("--jobs",type=int,default=2)
    p.add_argument("--cpus",type=int,nargs="+")
    p.add_argument("--large-first",action="store_true")
    args=p.parse_args()
    worker(*args.worker) if args.worker else main(args)
