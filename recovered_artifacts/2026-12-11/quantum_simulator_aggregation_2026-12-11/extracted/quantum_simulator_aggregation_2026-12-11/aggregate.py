"""Build the Dec. 11 benchmark and claim ledgers from the included snapshots.

Run from any directory: python path/to/aggregate.py
Uses only the standard library. No timing reruns are performed by this script.
"""

from collections import Counter
import csv
import json
from pathlib import Path
from decimal import Decimal
import hashlib
import statistics


ROOT = Path(__file__).resolve().parent
SOURCES = json.loads((ROOT / "sources.json").read_text())


def csv_rows(path):
    with (ROOT / path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, keys):
    with (ROOT / path).open("w", newline="", encoding="utf-8") as f:
        dest = csv.DictWriter(f, fieldnames=keys)
        dest.writeheader()
        dest.writerows(rows)


def ms(value):
    return str(Decimal(str(value)) * 1000) if value not in ("", None) else ""


KEYS = (
    "series", "workload", "method", "wires", "gates", "terms", "controls",
    "output_contract", "statistic", "status", "cold_ms", "prepare_ms",
    "query_ms", "warm_batch_ms", "warm_shots", "peak_mib",
    "noncompletion_elapsed_ms", "independent_checks", "timing_boundary",
    "source_key", "source_library_id", "source_version", "source_member",
    "source_row", "raw_json",
)


def record(series, source, member, line, raw, **fields):
    row = dict.fromkeys(KEYS, "")
    row.update(series=series, source_key=source,
               source_library_id=SOURCES[source]["library_file_id"],
               source_version=SOURCES[source]["version"],
               source_member=member, source_row=line,
               raw_json=json.dumps(raw, separators=(",", ":"), ensure_ascii=False))
    row.update(fields)
    return row


def source_rows(key, member):
    return enumerate(csv_rows(f"evidence/{key}/{member}"), 2)


def benchmark_rows():
    legacy = "quantum_simulator_benchmarks_2026-12-10.csv"
    for line, d in source_rows("baseline", legacy):
        yield record("dec10/" + d["series"], "baseline", legacy, line, d,
                     workload=d["workload"], method=d["method"],
                     wires=d["qubits_or_variables"], gates=d["gates"], terms=d["terms"],
                     controls=d["controls"], output_contract=d["output_contract"],
                     statistic=d["statistic"], status=d["status"] or "legacy-unspecified",
                     prepare_ms=d["prepare_ms"], query_ms=d["amplitude_or_evaluation_ms"],
                     timing_boundary=d["setup_boundary"] +
                         " Original total/median and per-draw fields preserved in raw_json.")
    cases = json.loads((ROOT / "case_metadata.json").read_text())
    for key, member, title in (
        ("hidden", "bench/results/comparison.csv", "coupled-gf4-campaign"),
        ("modules", "module/results/comparison.csv", "full-matrix-module-campaign"),
        ("hidden", "bench/results/repeat20_a/summary.jsonl", "coupled-gf4-repeat20-a"),
        ("hidden", "bench/results/repeat20_b/summary.jsonl", "coupled-gf4-repeat20-b"),
    ):
        if member.endswith(".jsonl"):
            entries = enumerate(map(json.loads, (ROOT / "evidence" / key / member).read_text().splitlines()), 1)
        else:
            entries = source_rows(key, member)
        for line, d in entries:
            ok = d["status"] == "ok"
            fixture = cases[key][d["case"]]
            elapsed = d["cold_s"] if d["status"] == "declined" else d["elapsed_supervised_s"]
            yield record(title, key, member, line, d, workload=d["case"],
                         wires=fixture["n"], terms=fixture["terms"], method=d["method"],
                         status=d["status"], statistic="individual run",
                         output_contract="selected probabilities and 1000 full draws",
                         cold_ms=ms(d["cold_s"]) if ok else "",
                         prepare_ms=ms(d["prep_s"]) if ok else "",
                         query_ms=ms(d["query_s"]) if ok else "",
                         warm_batch_ms=ms(d["warm_s"]) if ok else "",
                         warm_shots=d["shots"] if ok else "", peak_mib=d["peak_mib"],
                         noncompletion_elapsed_ms=ms(elapsed) if not ok else "",
                         timing_boundary="cold: preparation plus selected probabilities; warm: actual batch; decline uses own timer, other noncompletion uses observed supervisor time if present")
    member = "iqp_geometry/benchmark.csv"
    for line, d in source_rows("geometry", member):
        yield record("kernel-consensus-preparation", "geometry", member, line, d,
                     workload=f"hidden{d['n']}", method=d["method"], wires=d["n"],
                     terms=d["terms"], controls=d["r"], status="ok",
                     output_contract="selected exact signed amplitude and full draw",
                     statistic="single preparation; means over 100 queries/draws",
                     prepare_ms=ms(d["prep_s"]), query_ms=ms(d["query_s"]),
                     warm_batch_ms=ms(d["sample_s"]), warm_shots=1,
                     independent_checks=d["checks"],
                     timing_boundary="preparation excludes fixture generation; warm is a mean per draw, not a timed 1000-draw batch")
    root = "unified_subexponential_simulator/results/"
    width_files = (
        ("grid_benchmarks.csv", "unified-grid", "selected signed amplitude", "median of fresh runs"),
        ("hidden_colours.csv", "unified-two-class", "selected signed amplitude", "single native run"),
        ("historical_controls.csv", "unified-historical-controls", "selected probability", "one replay per setting"),
        ("supplied_grid_reference.csv", "grid-supplied-reference", "selected signed amplitude", "recorded median"),
    )
    for short, series, contract, stat in width_files:
        member = root + short
        for line, d in source_rows("width", member):
            status = d.get("status", "matched" if d.get("exact", "True") == "True" else "mismatch")
            ok = status in ("matched", "ok")
            total = d.get("median_total_s", d.get("native_total_s", d.get("seconds", d.get("median_seconds", ""))))
            yield record(series, "width", member, line, d,
                         workload=d.get("case", f"{d['rows']}x{d['cols']}" if "rows" in d else "hidden-colours"),
                         wires=d["n"], terms=d.get("terms", ""), gates=d.get("gates", d.get("gate_count", "")),
                         method=d.get("method", "width-enabled=" + d["enabled"] if "enabled" in d else series),
                         status=status, statistic=stat, output_contract=contract,
                         cold_ms=ms(total) if ok else "",
                         prepare_ms=ms(d.get("median_compile_s", d.get("native_compile_s", ""))) if ok else "",
                         query_ms=ms(d.get("median_query_s", d.get("native_query_s", ""))) if ok else "",
                         noncompletion_elapsed_ms=ms(total) if not ok else "",
                         timing_boundary="selected output only; supplied-grid reference receives generator structure, unlike the unified route")
    for key, member, title, contract, boundary in (
        ("unified", "unified_quantum/benchmarks/results/medians.csv", "unified-release", "selected probability", "cold frontend and execution including scalar extraction"),
        ("port", "pennylane_unified_port/port_results/benchmark_summary.csv", "pennylane-port-microbench", "small analytic marginal", "fresh includes setup; reused excludes device/QNode construction, includes execution; no distribution samples"),
        ("port", "pennylane_unified_port/port_results/release_replay.csv", "pennylane-port-replay", "selected probability", "single replay through port"),
        ("practical", "results/summary.csv", "external-mac-practical", "selected probability", "Apple M5 Pro; cold rebuild and extraction"),
        ("practical", "order_check/summary.csv", "external-mac-ordering", "selected probability", "Apple M5 Pro; wire-mask gate order; same circuit unitary"),
        ("practical", "stim_check/summary.csv", "external-mac-stim", "selected probability", "Apple M5 Pro; Clifford GHZ only"),
    ):
        for line, d in source_rows(key, member):
            if "status" in d:
                status = d["status"]
            elif "successes" in d:
                a, b = int(d["successes"]), int(d["trials"])
                status = "ok" if a == b else "partial-success" if a else "no-completed-trial"
            else:
                status = "ok"
            value = d.get("median_ms", ms(d.get("median_seconds", d.get("single_run_seconds", ""))))
            reused = "reused" in d.get("method", "")
            has_elapsed = status in ("ok", "partial-success")
            yield record(title, key, member, line, d, workload=d["case"],
                         wires=d.get("n", d.get("wires", "")), gates=d.get("gates", d.get("gate_count", "")),
                         method=d.get("method", "PennyLane QNode replay"), status=status,
                         output_contract=contract, statistic="single run" if "single_run_seconds" in d else "source median",
                         cold_ms=value if has_elapsed and not reused else "",
                         query_ms=value if has_elapsed and reused else "",
                         peak_mib=d.get("peak_rss_mib", ""), timing_boundary=boundary)
    member = "pennylane_iqp_fibre_integration/verification_results.json"
    d = json.loads((ROOT / "evidence" / "fibre" / member).read_text())["run_28"]
    yield record("signed-fibre-port", "fibre", member, "run_28", d,
                 workload="hidden28 path3", method=d["route"], status="ok",
                 wires=d["original_wires"], terms=d["source_terms"], controls=d["residual_controls"],
                 prepare_ms=ms(d["compilation_seconds"]), warm_batch_ms=ms(d["sampling_seconds"]),
                 warm_shots=d["shots"], output_contract="exact full output draws",
                 statistic="single run", timing_boundary="compilation and batch sampling timed separately; 0 PennyLane shots")


def validate(rows):
    assert len(rows) == 409, len(rows)
    assert len({(r["source_key"], r["source_member"], r["source_row"]) for r in rows}) == len(rows)
    assert all(r["source_library_id"] for r in rows)
    assert not any(r["cold_ms"] for r in rows if r["status"] in
                   ("declined", "timeout", "dense_state_budget", "tensor_size_guard", "budget-exceeded"))
    archived = ROOT / "evidence/modules/module/archived_matrix_timings.csv"
    geometry = ROOT / "evidence/geometry/iqp_geometry/benchmark.csv"
    assert archived.read_bytes() == geometry.read_bytes()
    counts = Counter(r["series"] for r in rows)
    assert counts["full-matrix-module-campaign"] == 28
    assert counts["coupled-gf4-campaign"] == 72
    module = [r for r in rows if r["series"] == "full-matrix-module-campaign"]
    same = [r for r in module if r["workload"] == "hidden19" and r["status"] == "ok"]
    metric = lambda name: min(same, key=lambda x: Decimal(x[name]))["method"]
    assert (metric("cold_ms"), metric("warm_batch_ms"), metric("peak_mib")) == ("walsh", "walsh", "module")
    h = [r for r in rows if r["series"].startswith("coupled-gf4-") and r["workload"] == "hidden20"]
    median_cold = {name: statistics.median(float(r["cold_ms"]) for r in h
                    if r["method"] == name and r["status"] == "ok") for name in ("ours", "walsh")}
    support_path = ROOT / "evidence/modules/module/results/warm_support.json"
    support = json.loads(support_path.read_text())
    assert sum(r["draws_checked"] for r in support) == 16000
    assert sum(r["off_support"] for r in support) == 0
    return {"benchmark_rows": len(rows), "baseline_rows_retained": 127,
            "new_rows": len(rows) - 127, "rows_by_series": dict(sorted(counts.items())),
            "hidden19_fastest_measured_cold_and_warm": "walsh",
            "hidden19_smallest_observed_rss_among_completed_methods": "module",
            "hidden20_median_cold_ms_three_repeats": median_cold,
            "module_campaign_support_checks": sum(r["draws_checked"] for r in support),
            "duplicate_archived_geometry_rows_not_counted": 8}


def main():
    for key, source in SOURCES.items():
        for member, digest in source["included_members"].items():
            data = (ROOT / "evidence" / key / member).read_bytes()
            assert hashlib.sha256(data).hexdigest() == digest, (key, member)
    rows = list(benchmark_rows())
    audit = validate(rows)
    old_claims = csv_rows("evidence/baseline/claims_ledger.csv")
    new_claims = csv_rows("new_claims.csv")
    claims = old_claims + new_claims
    assert len({r["claim_id"] for r in claims}) == len(claims)
    audit["claims"] = len(claims)
    audit["verified_evidence_member_hashes"] = sum(len(s["included_members"]) for s in SOURCES.values())
    write_csv("quantum_simulator_benchmarks_2026-12-11.csv", rows, KEYS)
    write_csv("claims_ledger.csv", claims, tuple(claims[0]))
    (ROOT / "aggregation_validation.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
