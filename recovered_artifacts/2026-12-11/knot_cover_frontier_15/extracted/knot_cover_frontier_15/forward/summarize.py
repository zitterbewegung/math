"""Join the frozen 55-pair results and validate the discovery/replay accounting."""
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def pair_key(case):
    return tuple(sorted((n, tuple(w)) for n, w in case["pair"]))


def main():
    cases = json.loads((ROOT / "data/combined.json").read_text())
    previous_cases = json.loads((ROOT / "engine/cases.json").read_text())
    samples = read_rows(OUT / "cases_results.jsonl") + read_rows(OUT / "exchange_benchmark_results.jsonl")
    directory = ROOT / "hyper/one_second"
    geometry = {phase: {r["id"]: r for r in read_rows(directory/(phase+".jsonl"))}
                for phase in ("discovery","replay")}
    certificates = {r["id"]:r for r in read_rows(directory/"certificates.jsonl")}
    table = []
    for case in cases:
        cid = case["id"]
        row = {"id":cid,"family":case["family"],"expected":case["expected"]}
        for arm in ["previous","with_normal_form"]:
            runs = [r for r in samples if r["id"]==cid and r["method"]==arm]
            assert sorted(r["repeat"] for r in runs)==[0,1]
            answered = [r for r in runs if r.get("replay",{}).get("status")=="verified"]
            assert all(r["replay"]["verdict"]==case["expected"] for r in answered)
            if answered:
                assert len(answered)==2
                methods = {r["certificate"]["method"] for r in answered}
                assert len(methods)==1
                row[arm+"_method"] = methods.pop()
                for phase in ("discovery","replay"):
                    row[arm+"_"+phase+"_ms"] = 1000*median(r[phase]["seconds"] for r in answered)
            else:
                row[arm+"_method"] = "/".join(sorted({r["discovery"]["status"] for r in runs}))
        for phase in geometry:
            r = geometry[phase][cid]
            assert r["decision"] == case["expected"] and certificates[cid]["decision"]==case["expected"]
            if phase=="replay":
                assert r["verified"]
            row["geometry_"+phase+"_ms"] = 1000*r["compute_seconds"]
            row["geometry_"+phase+"_wall_ms"] = 1000*r["wall_seconds"]
        table.append(row)
    fields = list(dict.fromkeys(k for r in table for k in r))
    with (OUT/"paired_cases.csv").open("w") as f:
        w = csv.DictWriter(f,fields)
        w.writeheader()
        w.writerows(table)
    report = {"unique_old_pairs": len(set(map(pair_key,previous_cases))),
              "unique_new_pairs": len(set(map(pair_key,cases))),
              "old_new_pair_overlap": len(set(map(pair_key,cases)) & set(map(pair_key,previous_cases))),
              "old_new_literal_braid_overlap": len({b for c in cases for b in pair_key(c)}
                                     & {b for c in previous_cases for b in pair_key(c)}),
              "unique_equivalent_knot_labels":len({c["label"] for c in cases if c["expected"]=="equivalent"}),
              "families":{}, "new_with_braid":[], "new_with_geometry":[]}
    for family in ["all"]+sorted({c["family"] for c in cases}):
        chosen = [r for r in table if family=="all" or r["family"]==family]
        stats = {"n":len(chosen),"geometry_verified":len(chosen)}
        for arm in ["previous","with_normal_form"]:
            stats[arm+"_results"] = dict(Counter(r[arm+"_method"] for r in chosen))
            wins = [r for r in chosen if arm+"_replay_ms" in r]
            stats[arm+"_verified"] = len(wins)
            for phase in ["discovery","replay"]:
                stats[arm+"_"+phase+"_median_ms_on_successes"] = median(r[arm+"_"+phase+"_ms"] for r in wins) if wins else None
        for phase in ["discovery","replay"]:
            stats["geometry_"+phase+"_median_ms"] = median(r["geometry_"+phase+"_ms"] for r in chosen)
            stats["geometry_"+phase+"_median_wall_ms"] = median(r["geometry_"+phase+"_wall_ms"] for r in chosen)
        report["families"][family]=stats
    report["new_with_braid"] = [r["id"] for r in table if "previous_replay_ms" not in r and "with_normal_form_replay_ms" in r]
    report["new_with_geometry"] = [r["id"] for r in table if "with_normal_form_replay_ms" not in r]
    (OUT/"summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report["families"]["all"],indent=2))


if __name__=="__main__":
    main()
