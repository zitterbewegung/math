"""Regina census experiment with exact invariants and replayed perturbations."""
import argparse
import csv
import hashlib
import io
import itertools
import json
import platform
import statistics
import tarfile
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

import regina
import sympy

from coloring import count_from_diagonal, smith_diagonal
from perturb import perturb, replay

URL = "https://www.maths.uq.edu.au/~bab/knots/all_3-12.tar.bz2"
MODULI = (3, 4, 5, 7, 11, 13, 17)
FEATURES = ("alexander", "fox_snf", "jones", "homfly")


def key(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True)


def load_census(path):
    if not path.exists():
        path.write_bytes(urllib.request.urlopen(URL, timeout=90).read())
    rows = []
    with tarfile.open(path) as archive:
        for member in archive.getmembers():
            if member.isfile() and member.name.endswith(".csv"):
                stream = io.TextIOWrapper(archive.extractfile(member))
                rows.extend(csv.DictReader(stream))
    for row in rows:
        row["crossings"] = int(row["name"].split("a")[0].split("n")[0])
    rows.sort(key=lambda row: (row["crossings"], row["name"]))
    if len(rows) != 2977:
        raise ValueError(f"Expected 2977 census entries, received {len(rows)}")
    return rows


def feature(link, name):
    # Always drop cached properties before a timed calculation.
    knot = regina.Link(link, False)
    if name == "alexander":
        polynomial = knot.alexander()
        coefficients = [int(str(polynomial[i])) for i in range(polynomial.degree()+1)]
        while len(coefficients) > 1 and coefficients[0] == 0:
            coefficients.pop(0)
        if sum(coefficients) < 0:
            coefficients = [-c for c in coefficients]
        return coefficients
    if name == "fox_snf":
        return [d for d in smith_diagonal(knot) if d != 1]
    if name in ("jones", "homfly"):
        original = str(getattr(knot, name)())
        mirror = regina.Link(link, False)
        mirror.reflect()
        reflected = str(getattr(mirror, name)())
        # Each feature is invariant under reflection independently.
        # This may retain more collisions than joint mirror normalization.
        return min(original, reflected)
    raise ValueError(name)


def measure(link, features=FEATURES):
    values, timings = {}, {}
    for name in features:
        start = time.perf_counter()
        values[name] = feature(link, name)
        timings[name] = time.perf_counter()-start
    diagonal = values["fox_snf"]
    values["fox7"] = [count_from_diagonal(diagonal, n) for n in MODULI]
    return values, timings


def partition(records, features):
    groups = defaultdict(list)
    for row in records:
        signature = key([row["values"][name] for name in features])
        groups[signature].append(row["name"])
    return list(groups.values())


def collision_stats(records, features):
    groups = partition(records, features)
    return {
        "features": features,
        "knots": len(records),
        "singleton_knots": sum(len(g) == 1 for g in groups),
        "ambiguous_knots": sum(len(g) for g in groups if len(g) > 1),
        "ambiguous_pairs": sum(len(g)*(len(g)-1)//2 for g in groups),
        "largest_bucket": max(map(len, groups), default=0),
        "collision_groups": [g for g in groups if len(g) > 1],
    }


def cascade_cost(records, order):
    active = records
    total = 0.0
    calls = Counter()
    prefix = []
    for name in order:
        total += sum(row["timings"][name] for row in active)
        calls[name] += len(active)
        prefix.append(name)
        unresolved = {
            entry for group in partition(records, prefix)
            if len(group) > 1 for entry in group
        }
        active = [row for row in active if row["name"] in unresolved]
    return {"feature_seconds": total, "calls": dict(calls), "remaining_knots": len(active)}


def evaluate_cascade(queries, reference, order):
    indices = {}
    for name in order:
        index = defaultdict(set)
        for row in reference:
            index[key(row["values"][name])].add(row["name"])
        indices[name] = index
    all_names = {row["name"] for row in reference}
    times = []
    total_calls = Counter()
    singleton_candidates = 0
    for query in queries:
        knot = regina.Link.fromJenkins(query["diagram"])
        candidates = set(all_names)
        start = time.perf_counter()
        for name in order:
            value = feature(knot, name)
            total_calls[name] += 1
            candidates.intersection_update(indices[name].get(key(value), set()))
            if len(candidates) <= 1:
                break
        times.append(time.perf_counter()-start)
        if query["name"] not in candidates:
            raise AssertionError("Cascade removed the known parent")
        singleton_candidates += len(candidates) == 1
    return {
        "queries": len(queries), "seconds": sum(times),
        "median_ms": statistics.median(times)*1000 if times else 0,
        "p95_ms": sorted(times)[min(len(times)-1, int(.95*len(times)))]*1000 if times else 0,
        "calls": dict(total_calls), "singleton_candidates": singleton_candidates,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results"))
    parser.add_argument("--archive", type=Path, default=Path("all_3-12.tar.bz2"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--variants", type=int, default=2)
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.variants < 1:
        parser.error("--variants must be at least 1")
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output/"summary.json").unlink(missing_ok=True)
    census = load_census(args.archive)
    if args.limit:
        census = census[:args.limit]
    records, queries = [], []
    move_counts = Counter()
    verification_count = 0
    simplification = []
    started = time.perf_counter()
    with (args.output/"knots.jsonl").open("w") as roots_file, (args.output/"variants.jsonl").open("w") as variants_file:
        for index, row in enumerate(census):
            knot = regina.Link.fromSig(row["knot_sig"])
            if knot.size() != row["crossings"] or knot.countComponents() != 1 or not knot.isClassical():
                raise AssertionError("Invalid census import")
            values, timings = measure(knot)
            record = {
                "name": row["name"], "dt_name": row["dt_name"],
                "crossings": row["crossings"], "diagram": knot.jenkins(),
                "values": values, "timings": timings,
            }
            records.append(record)
            roots_file.write(json.dumps(record)+"\n")
            for variant_index in range(args.variants):
                seed = index*1009+variant_index
                changed, moves = perturb(knot, seed, rounds=2)
                if not replay(knot, moves, expected_end=changed):
                    raise AssertionError("Move certificate failed replay")
                variant_values, variant_timings = measure(changed)
                if variant_values != values:
                    raise AssertionError(f"Invariant mismatch: {row['name']}, {seed}")
                verification_count += 1
                move_counts.update(move["kind"] for move in moves)
                variant = {
                    "name": row["name"], "crossings": row["crossings"],
                    "seed": seed, "variant": variant_index,
                    "diagram": changed.jenkins(), "moves": moves,
                    "values": variant_values, "timings": variant_timings,
                }
                variants_file.write(json.dumps(variant)+"\n")
                queries.append(variant)
                simple = regina.Link(changed, False)
                before = simple.size()
                start = time.perf_counter()
                simple.simplify()
                elapsed = time.perf_counter()-start
                simplification.append({
                    "name": row["name"], "seed": seed, "before": before,
                    "after": simple.size(), "seconds": elapsed,
                    "matches_reference_diagram": simple.sig(False, True, True) == knot.sig(False, True, True),
                })
            if (index+1) % 100 == 0:
                print(f"{index+1}/{len(census)} knots, {verification_count} replayed variants",flush=True)
    with (args.output/"simplification.jsonl").open("w") as stream:
        for row in simplification:
            stream.write(json.dumps(row)+"\n")

    train = [row for row in records if row["crossings"] <= 11]
    heldout = [row for row in records if row["crossings"] == 12]
    baseline = ("alexander", "fox_snf", "jones", "homfly")
    orders = list(itertools.permutations(FEATURES))
    order = min(orders, key=lambda trial: cascade_cost(train, trial)["feature_seconds"])
    test_queries = [q for q in queries if q["crossings"] == 12 and q["variant"] == 0]
    # The order is frozen using <=11 crossing parents only. All descendants
    # stay with their parent. Reference features are lookup data, not training labels.
    actual = {}
    for label, trial in [("fixed", baseline), ("trained_order", order)]:
        actual[label] = evaluate_cascade(test_queries, records, trial)
    panels = [
        ["fox7"], ["alexander"], ["alexander", "fox7"],
        ["alexander", "fox_snf"], ["alexander", "fox_snf", "jones"],
        list(FEATURES),
    ]
    summary = {
        "dataset": {"url": URL, "archive_sha256": hashlib.sha256(args.archive.read_bytes()).hexdigest(),
                    "knots": len(records), "train_knots": len(train), "test_knots": len(heldout),
                    "regina_version": regina.versionString(), "sympy_version": sympy.__version__,
                    "platform": platform.platform(), "cpu": platform.processor()},
        "conventions": {
            "equivalence": "unoriented knot types up to reflection, matching census",
            "signature": "classical signature omitted from this pilot; Regina has no native signature method",
            "mirror_normalization": "Jones and HOMFLY normalized independently using minimum of original/reflected strings",
            "scope": "candidate filtering; singleton is conditional on census membership",
            "timing": "single-process local measurements; feature calculations discard Regina property caches",
        },
        "all_census": [collision_stats(records, panel) for panel in panels],
        "heldout": [collision_stats(heldout, panel) for panel in panels],
        "learning": {"objective": "minimum total measured feature cost on <=11 crossing training census",
                     "baseline_order": baseline, "trained_order": order,
                     "train_fixed": cascade_cost(train, baseline), "train_selected": cascade_cost(train, order),
                     "test_fixed_estimate": cascade_cost(heldout, baseline),
                     "test_selected_estimate": cascade_cost(heldout, order),
                     "actual_heldout_queries": actual},
        "augmentation": {
            "variants": verification_count, "certificate_replay_failures": 0, "invariant_failures": 0,
            "move_counts": dict(move_counts),
            "simplifier_back_to_minimal_crossings": sum(r["after"] == next(v["crossings"] for v in records if v["name"] == r["name"]) for r in simplification),
            "simplifier_matches_reference_diagram": sum(r["matches_reference_diagram"] for r in simplification),
            "simplifier_median_ms": statistics.median(r["seconds"] for r in simplification)*1000,
        },
        "total_seconds": time.perf_counter()-started,
    }
    (args.output/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps({"dataset":summary["dataset"],"learning":summary["learning"],"augmentation":summary["augmentation"],"total_seconds":summary["total_seconds"]},indent=2))


if __name__ == "__main__":
    main()
