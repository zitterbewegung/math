"""Build or query the finite-cover-only index of prime knot representatives."""

import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from random import Random
from statistics import median
import sys
from time import perf_counter

if __package__:
    from .refine import build, refine_candidates, raw_replay
else:
    from refine import build, refine_candidates, raw_replay

HERE = Path(__file__).resolve().parent
DEGREES = (2, 3, 4, 5, 6)


def load_reference(path=HERE / "cover_only.json"):
    """Load the stored histograms. Catalog color counts and names of queries are unnecessary."""
    data = json.loads(Path(path).read_bytes())
    if data["tables"] or len(data["spectra"]) != data["knots"]:
        raise ValueError("expected a cover-only index containing every catalog entry")
    return data


def lookup_trace(braid, reference):
    """Return conditional catalog candidates plus the degree-specific filtering trace."""
    names, trace = refine_candidates(braid, reference["spectra"].keys(), reference)
    return {"candidates": names, "trace": trace, "scope": "finite catalog candidates"}


def lookup(braid, reference):
    """Return a list of candidate catalog names for a literal closed braid."""
    return lookup_trace(braid, reference)["candidates"]


def build_reference(index_path, output):
    payload = index_path.read_bytes()
    source = json.loads(payload)
    rows = [{"name": r["name"], "braid": r["braid"], "profile": []} for r in source["rows"]]
    start = perf_counter()
    result = build({"tables": [], "rows": rows}, DEGREES, crosscheck=True)
    result["elapsed_s"] = perf_counter() - start
    result["source_index_sha256"] = sha256(payload).hexdigest()
    result["versions"] = {"python": sys.version, "regina": version("regina"), "sympy": version("sympy")}
    output.write_text(json.dumps(result, separators=(",", ":")) + "\n")


def special_control(index, reference):
    row = next(r for r in index["rows"] if r["name"] == "12n_430")
    endpoints = [[1, []], row["braid"]]
    engines = [raw_replay.RawSpectrum(ep) for ep in endpoints]
    all_degrees = []
    for degree in DEGREES:
        values = [engine.spectrum(degree, "regina") for engine in engines]
        if values != [engine.spectrum(degree, "permutations") for engine in engines]:
            raise ValueError("independent spectra disagree on unknot control")
        all_degrees.append({"degree": degree, "unknot": values[0], "12n_430": values[1]})
    return {"braids": endpoints, "full_spectra": all_degrees, "independently_verified": True,
            "unknot_lookup": lookup_trace(endpoints[0], reference),
            "12n_430_lookup": lookup_trace(endpoints[1], reference)}


def benchmark(index_path, ref_path, panel_path, output, passes):
    if passes < 1:
        raise ValueError("at least one measured pass required")
    index = json.loads(index_path.read_bytes())
    reference = load_reference(ref_path)
    source = json.loads(panel_path.read_bytes())
    timings = [[] for _ in source]
    ids = list(range(len(source)))
    observations = [None] * len(source)
    for k in range(passes + 1):
        Random(2701701 + k).shuffle(ids)
        for i in ids:
            t = perf_counter()
            result = lookup_trace(source[i]["query"], reference)
            ms = 1000 * (perf_counter() - t)
            if k == 0:
                observations[i] = result
            else:
                if result != observations[i]:
                    raise ValueError("nondeterministic query result")
                timings[i].append(ms)
    records = []
    for row, result, durations in zip(source, observations, timings):
        records.append({"id": row["id"], "group": row["group"], "expected": row["expected_name"],
                        "elapsed_ms": durations, **result})
    summaries = {}
    for group in sorted({r["group"] for r in records}):
        subset = [r for r in records if r["group"] == group]
        summaries[group] = {"queries": len(subset),
            "exact_singletons": sum(r["candidates"] == [r["expected"]] for r in subset),
            "median_query_ms": median(median(r["elapsed_ms"]) for r in subset),
            "largest_query_median_ms": max(median(r["elapsed_ms"]) for r in subset),
            "last_degree_histogram": dict(Counter(r["trace"][-1]["degree"] for r in subset))}
    t = perf_counter()
    incorrect = []
    for row in index["rows"]:
        candidates = lookup(row["braid"], reference)
        if candidates != [row["name"]]:
            incorrect.append({"expected": row["name"], "candidates": candidates})
    table_seconds = perf_counter() - t
    result = {"scope": "candidate filtering only, without geometric or isotopy certificates",
              "measured_passes": passes, "warmup_passes": 1,
              "median_convention": "median across queries of their individual timing medians",
              "summary": summaries, "records": records,
              "reference_sha256": sha256(ref_path.read_bytes()).hexdigest(),
              "queries_sha256": sha256(panel_path.read_bytes()).hexdigest(),
              "table_replay": {"rows": len(index["rows"]), "errors": incorrect, "elapsed_s": table_seconds},
              "unknot_control": special_control(index, reference)}
    output.write_text(json.dumps(result, separators=(",", ":")) + "\n")
    print(json.dumps(summaries, indent=2))
    if incorrect or any(s["exact_singletons"] != s["queries"] for s in summaries.values()):
        raise SystemExit("one or more lookup checks failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--query", help="path to JSON [strands, signed_word], or - for stdin")
    mode.add_argument("--benchmark", action="store_true")
    parser.add_argument("--index", type=Path, default=HERE / "index.json")
    parser.add_argument("--reference", type=Path, default=HERE / "cover_only.json")
    parser.add_argument("--queries", type=Path, default=HERE / "queries.json")
    parser.add_argument("--passes", type=int, default=5)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--prove", action="store_true", help="confirm any shortlisted representative by checked moves")
    parser.add_argument("--seconds", type=float, default=1.0, help="time allowed per candidate proof, including replay")
    args = parser.parse_args()
    if args.prove and not args.query:
        parser.error("--prove requires --query")
    if args.query:
        braid = json.load(sys.stdin) if args.query == "-" else json.loads(Path(args.query).read_text())
        reference = load_reference(args.reference)
        result = lookup_trace(braid, reference)
        if args.prove:
            from no_poly_table.proof import confirm
            payload = args.index.read_bytes()
            if sha256(payload).hexdigest() != reference["source_index_sha256"]:
                raise ValueError("reference and braid table differ")
            representatives = {row["name"]: row["braid"] for row in json.loads(payload)["rows"]}
            result.update(match=None, status="unknown", attempts=[])
            for name in result["candidates"]:
                decision = confirm([braid, representatives[name]], seconds=args.seconds)
                result["attempts"].append({"name": name, **decision})
                if decision["verdict"] == "equivalent":
                    result.update(match=name, status="verified")
                    break
        data = json.dumps(result, separators=(",", ":")) + "\n"
        if args.output:
            args.output.write_text(data)
        else:
            print(data, end="")
    elif args.benchmark:
        benchmark(args.index, args.reference, args.queries, args.output or HERE / "cover_lookup.json", args.passes)
    else:
        build_reference(args.index, args.output or args.reference)


if __name__ == "__main__":
    main()
