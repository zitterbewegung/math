"""Exact, resumable DT-based cover-homology census and independent braid replay."""
import argparse
import ast
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from importlib.metadata import version
import json
from multiprocessing import Pool
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
from gaps.covers import cover_homology, raw_replay


def write_json(path, obj):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, separators=(",", ":")) + "\n")
    tmp.replace(path)


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def extract(csv_path):
    rows = []
    with csv_path.open(newline="") as f:
        reader = csv.DictReader(f, delimiter="|")
        next(reader)
        for r in reader:
            n = int(r["crossing_number"])
            if not 3 <= n <= 13:
                continue
            dt = ast.literal_eval(r["dt_notation"])
            if len(dt) == 1 and isinstance(dt[0], (list, tuple)):
                dt = dt[0]
            w = json.loads(r["braid_notation"])
            if isinstance(w[0], list):
                w = w[0]
            braid = [max(map(abs, w)) + 1, w]
            cover_homology.normalize([braid, braid])
            if sorted(map(abs, dt)) != list(range(2, 2*n + 1, 2)):
                raise ValueError(r["name"])
            rows.append({"name":r["name"], "crossings":n, "dt":dt, "braid":braid})
    if len(rows) != 12965 or len({r["name"] for r in rows}) != len(rows):
        raise ValueError("incorrect catalog scope")
    write_json(HERE / "manifest.json", {"source_csv_sha256": fingerprint(csv_path),
               "source_columns":["name","crossing_number","dt_notation","braid_notation"],
               "crossing_counts":dict(Counter(r["crossings"] for r in rows)),
               "rows":rows})


def freeze(spec):
    return tuple((tuple(v), n) for v, n in spec)


def read_records(path):
    if not path.exists():
        return {}
    result = {}
    with path.open("rb+") as f:
        while True:
            offset = f.tell()
            line = f.readline()
            if not line:
                break
            if not line.endswith(b"\n"):
                f.truncate(offset)
                break
            r = json.loads(line)
            key = r["name"], r["degree"]
            if key in result and result[key] != r["spectrum"]:
                raise ValueError(f"conflicting duplicate ledger row {key}")
            result[key] = r["spectrum"]
    return result


def dt_spectrum(dt, degree):
    import regina
    link = regina.Link.fromDT(dt)
    if link.size() != len(dt) or link.countComponents() != 1:
        raise ValueError("invalid DT reconstruction")
    group = link.group()
    factors = []
    for sub in group.enumerateCovers(degree):
        h = sub.abelianisation()
        factors.append([int(str(h.invariantFactor(i))) for i in range(h.countInvariantFactors())] + [0]*h.rank())
    return cover_homology.histogram(factors)


def dt_worker(item):
    name, degree, dt = item
    return name, degree, dt_spectrum(dt, degree)


def raw_worker(item):
    name, braid, degrees = item
    group = raw_replay.RawSpectrum(braid)
    return [(name, d, group.spectrum(d, "permutations" if d <= 6 else "regina")) for d in degrees]


def batches(function, jobs, workers, chunksize):
    if workers == 1:
        yield from map(function, jobs)
    else:
        with Pool(workers) as pool:
            yield from pool.imap_unordered(function, jobs, chunksize=chunksize)


def append_rec(stream, name, degree, spectrum):
    stream.write(json.dumps(dict(name=name, degree=degree, spectrum=spectrum), separators=(",", ":"))+"\n")


def stats(groups):
    sizes = Counter(map(len, groups))
    return {"buckets":len(groups), "singletons":sizes[1],
            "ambiguous_names":sum(n*c for n,c in sizes.items() if n>1),
            "collision_pairs":sum(n*(n-1)*c//2 for n,c in sizes.items()),
            "largest":max(sizes, default=0), "bucket_sizes":dict(sorted(sizes.items()))}


def census(max_degree, workers):
    manifest = json.loads((HERE / "manifest.json").read_bytes())
    by_name = {r["name"]:r for r in manifest["rows"]}
    ledger = HERE / "spectra.jsonl"
    completed = read_records(ledger)
    old = json.loads((ROOT / "no_poly_table/cover_only.json").read_bytes())
    groups = [list(by_name)]
    stages = []
    old_checked = 0
    for d in range(2, max_degree+1):
        targets = [name for group in groups if len(group)>1 for name in group]
        if not targets:
            break
        jobs = [(name, d, by_name[name]["dt"]) for name in targets if (name,d) not in completed]
        print(f"start degree {d} on {len(targets)} relevant rows, {len(jobs)} missing", flush=True)
        start = perf_counter()
        with ledger.open("a", buffering=1) as out:
            for name, degree, val in batches(dt_worker, jobs, workers, 32 if d<6 else 1):
                append_rec(out, name, degree, val)
                completed[name,degree] = val
        partition = []
        for group in groups:
            if len(group)==1:
                partition.append(group)
                continue
            split = defaultdict(list)
            for n in group:
                val = completed[n,d]
                old_val = old["spectra"].get(n,{}).get(str(d))
                if old_val is not None:
                    if old_val != val:
                        raise ValueError(("through12 disagrees",n,d,old_val,val))
                    old_checked += 1
                split[freeze(val)].append(n)
            partition.extend(split.values())
        groups = partition
        stage = dict(degree=d, computed=len(targets), newly_computed=len(jobs), session_seconds=perf_counter()-start, **stats(groups))
        stages.append(stage)
        print(stage, flush=True)
        report = {"knots":len(by_name),"manifest_sha256": fingerprint(HERE / "manifest.json"),
                  "degree":d,"stages":stages,"final":stats(groups),
                  "old_spectra_matched":old_checked,"old_spectra_total":sum(map(len,old["spectra"].values())),
                  "ambiguous_groups":[i for i in groups if len(i)>1],
                  "regina":version("regina"),"python":sys.version}
        write_json(HERE / "summary.json",report)


def audit(workers):
    manifest = json.loads((HERE / "manifest.json").read_bytes())["rows"]
    reference = read_records(HERE / "spectra.jsonl")
    if not reference:
        raise ValueError("generate the census first")
    audit_path = HERE / "raw_spectra.jsonl"
    existing = read_records(audit_path)
    for key, value in existing.items():
        if reference.get(key) != value:
            raise ValueError(("archived replay mismatch",key))
    pending = defaultdict(list)
    for (name,d) in reference:
        if (name,d) not in existing:
            pending[name].append(d)
    jobs = [(r["name"],r["braid"],pending[r["name"]]) for r in manifest if r["name"] in pending]
    print(f"raw replay: {len(jobs)} knots, {len(reference)-len(existing)} pending spectra",flush=True)
    t = perf_counter()
    count = len(existing)
    with audit_path.open("a",buffering=1) as out:
        for answers in batches(raw_worker,jobs,workers,8):
            for n,d,s in answers:
                if reference[n,d] != s:
                    raise ValueError(("braid vs DT mismatch",n,d,s,reference[n,d]))
                append_rec(out,n,d,s)
                count += 1
    write_json(HERE / "audit.json",{"verified_spectra":count,"all_match":count==len(reference),
               "per_degree":dict(sorted(Counter(d for n,d in reference).items())),
               "native_ledger_sha256":fingerprint(HERE / "spectra.jsonl"),
               "raw_ledger_sha256":fingerprint(audit_path),"session_seconds":perf_counter()-t,
               "regina":version("regina"),"sympy":version("sympy"),"workers":workers})
    print(f"verified {count} spectra",flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("extract","census","audit"))
    p.add_argument("--csv",type=Path)
    p.add_argument("--workers",type=int,default=3)
    p.add_argument("--max-degree",type=int,choices=range(2,8),default=7)
    a = p.parse_args()
    if a.mode == "extract":
        if a.csv is None:
            p.error("extract requires --csv")
        extract(a.csv)
    elif a.mode == "census":
        census(a.max_degree,a.workers)
    else:
        audit(a.workers)
