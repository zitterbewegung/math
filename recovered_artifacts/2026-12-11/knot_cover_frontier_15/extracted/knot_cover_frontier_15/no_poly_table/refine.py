"""Refine collisions among the seven quandle counts using integral cover homology."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from gaps.covers import cover_homology, raw_replay

DEGREES = (2, 3, 4, 5, 6)


def group_by_profile(rows):
    result = defaultdict(list)
    for row in rows:
        result[tuple(row["profile"])].append(row["name"])
    return list(result.values())


def stats(groups):
    sizes = Counter(map(len, groups))
    return {"buckets": len(groups), "singleton_names": sizes[1],
            "ambiguous_names": sum(n * count for n, count in sizes.items() if n > 1),
            "collision_pairs": sum(count * n * (n - 1) // 2 for n, count in sizes.items()),
            "largest_bucket": max(sizes, default=0),
            "bucket_size_counts": dict(sorted(sizes.items()))}


def refine_candidates(endpoint, names, refinement, *, backend="regina"):
    """Filter names from ONE first-level count bucket; return names and computed spectra.

    A singleton identifies a row relative to the declared finite table.
    A positive isotopy proof is an independent subsequent operation.
    """
    names = list(names)
    trace = []
    if len(names) < 2:
        return names, trace
    endpoint = cover_homology.normalize([endpoint, endpoint])[0]
    calc = raw_replay.RawSpectrum(endpoint)
    for degree in refinement["degrees"]:
        if len(names) < 2:
            break
        key = str(degree)
        sigma = calc.spectrum(degree, backend=backend)
        names = [name for name in names if refinement["spectra"][name][key] == sigma]
        trace.append({"degree": degree, "spectrum": sigma, "remaining": len(names)})
    return names, trace


def narrow(braid, candidates, refinement):
    """Use the stored adaptive cutoffs to return candidate names in their input order."""
    names, _ = refine_candidates(braid, candidates, refinement)
    return names


def build(index, degrees, crosscheck=True):
    rows = index["rows"]
    braids = {row["name"]: row["braid"] for row in rows}
    if len(braids) != len(rows):
        raise ValueError("duplicate names in the source index")
    groups = group_by_profile(rows)
    initial = stats(groups)
    spectra = {}
    engines = {}
    stages = []
    for degree in degrees:
        still_tied = [group for group in groups if len(group) > 1]
        if not still_tied:
            break
        resolved = [group for group in groups if len(group) == 1]
        computed = []
        compute_s = 0.0
        audit_s = 0.0
        for group in still_tied:
            split = defaultdict(list)
            for name in group:
                if name not in engines:
                    ep = cover_homology.normalize([braids[name], braids[name]])[0]
                    engines[name] = raw_replay.RawSpectrum(ep)
                start = perf_counter()
                sigma = engines[name].spectrum(degree, backend="regina")
                compute_s += perf_counter() - start
                if crosscheck:
                    start = perf_counter()
                    second = engines[name].spectrum(degree, backend="permutations")
                    audit_s += perf_counter() - start
                    if second != sigma:
                        raise ValueError(f"independent cover calculation disagrees for {name}, degree {degree}")
                spectra.setdefault(name, {})[str(degree)] = sigma
                split[tuple((tuple(factors), n) for factors, n in sigma)].append(name)
                computed.append(name)
            resolved.extend(split.values())
        groups = resolved
        stage = {"degree": degree, "computed_knots": len(computed),
                 "regina_seconds": compute_s, "permutation_check_seconds": audit_s, **stats(groups)}
        stages.append(stage)
        print(f"d={degree} computed={len(computed)} singleton={stage['singleton_names']} "
              f"buckets={stage['buckets']} pairs={stage['collision_pairs']} "
              f"times={compute_s:.3f}+{audit_s:.3f}s", flush=True)
    return {"version": 1, "degrees": list(degrees), "tables": index["tables"],
            "knots": len(rows), "initial": initial, "stages": stages, "final": stats(groups),
            "independent_permutation_check": crosscheck,
            "ambiguous_groups": [sorted(names) for names in groups if len(names) > 1],
            "spectra": spectra}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, default=HERE / "index.json")
    parser.add_argument("--output", type=Path, default=HERE / "refine.json")
    parser.add_argument("--max-degree", type=int, choices=DEGREES, default=6)
    parser.add_argument("--skip-crosscheck", action="store_true")
    args = parser.parse_args()
    source = args.index.read_bytes()
    start = perf_counter()
    result = build(json.loads(source), tuple(d for d in DEGREES if d <= args.max_degree),
                   crosscheck=not args.skip_crosscheck)
    result["elapsed_s"] = perf_counter() - start
    result["source_index_sha256"] = sha256(source).hexdigest()
    from importlib.metadata import version
    result["versions"] = {"python": sys.version, "regina": version("regina"), "sympy": version("sympy")}
    args.output.write_text(json.dumps(result, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
