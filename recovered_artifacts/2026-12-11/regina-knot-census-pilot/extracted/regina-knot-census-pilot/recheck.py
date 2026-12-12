"""Bind stored certificates and benchmark frozen orders against the full census."""
import copy
import json
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path

import regina
from benchmark import feature, key
from perturb import replay


def main():
    output = Path("results")
    roots = [json.loads(line) for line in (output/"knots.jsonl").open()]
    variants = [json.loads(line) for line in (output/"variants.jsonl").open()]
    summary = json.loads((output/"summary.json").read_text())
    by_name = {row["name"]: row for row in roots}
    for row in variants:
        replay(by_name[row["name"]]["diagram"], row["moves"], expected_end=row["diagram"])
    altered = copy.deepcopy(variants[0])
    altered["diagram"] = roots[0]["diagram"]
    try:
        replay(roots[0]["diagram"], altered["moves"], expected_end=altered["diagram"])
    except ValueError:
        pass
    else:
        raise AssertionError("Endpoint tampering escaped detection")
    if any(row["values"]["fox7"][1] != 4 for row in roots):
        raise AssertionError("Unexpected Fox 4-coloring count")
    if any(row["values"]["fox_snf"].count(0) != 1 for row in roots):
        raise AssertionError("Unexpected coloring group rank")
    summary["augmentation"]["endpoint_bound_replays"] = len(variants)
    summary["augmentation"]["tamper_rejection_checks"] = 1

    orders = {
        "fixed": summary["learning"]["baseline_order"],
        "trained_order": summary["learning"]["trained_order"],
    }
    indices = {}
    for name in orders["fixed"]:
        index = defaultdict(set)
        for row in roots:
            index[key(row["values"][name])].add(row["name"])
        indices[name] = index
    all_names = set(by_name)
    queries = [row for row in variants if row["crossings"] == 12 and row["variant"] == 0]
    passes = []
    for repeat in range(3):
        timings = {label: [] for label in orders}
        calls = {label: Counter() for label in orders}
        singletons = Counter()
        for query_index, query in enumerate(queries):
            labels = list(orders)
            if (query_index+repeat) % 2:
                labels.reverse()
            for label in labels:
                knot = regina.Link.fromJenkins(query["diagram"])
                candidates = set(all_names)
                start = time.perf_counter()
                for name in orders[label]:
                    value = feature(knot, name)
                    calls[label][name] += 1
                    candidates.intersection_update(indices[name].get(key(value),set()))
                    if len(candidates) <= 1:
                        break
                timings[label].append(time.perf_counter()-start)
                if query["name"] not in candidates:
                    raise AssertionError("Known parent was removed")
                singletons[label] += len(candidates) == 1
        passes.append({
            label: {
                "queries": len(queries), "seconds": sum(times),
                "median_ms": statistics.median(times)*1000,
                "p95_ms": sorted(times)[int(.95*len(times))]*1000,
                "calls": dict(calls[label]), "singleton_candidates": singletons[label],
            } for label,times in timings.items()
        })
        print(json.dumps({"repeat":repeat,"results":passes[-1]}),flush=True)
    learning = summary["learning"]
    learning["actual_heldout_queries"] = {
        "reference_knots": len(roots), "test_root_knots": len(queries),
        "repeats": 3, "interleaving": "alternate policy order for successive queries and repeats",
        "passes": passes,
        "median_total_seconds": {
            label: statistics.median(run[label]["seconds"] for run in passes) for label in orders
        },
    }
    learning["test_fixed_estimate"]["reference_scope"] = "within-12 only; diagnostic"
    learning["test_selected_estimate"]["reference_scope"] = "within-12 only; diagnostic"
    summary["recheck"] = {
        "all_certificate_endpoints_bound":True, "all_R4_counts_equal_4":True,
        "all_Smith_groups_have_one_free_factor":True,
    }
    (output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")


if __name__ == "__main__":
    main()
