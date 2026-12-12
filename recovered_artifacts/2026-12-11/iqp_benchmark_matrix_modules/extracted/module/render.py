"""Summarize the new runs from raw machine output."""
import csv
import json
from pathlib import Path

root=Path(__file__).resolve().parent
runs={}
for group in ("module_runs","external","exact_walsh"):
    for line in (root/"results"/group/"summary.jsonl").read_text().splitlines():
        row=json.loads(line)
        runs[row["case"],row["method"]]=row
assert len(runs)==28
assert all(r["status"] in {"ok","declined","timeout","tensor_size_guard","dense_state_budget","memory_limit"} for r in runs.values())
rows=list(runs.values())
with (root/"results"/"comparison.csv").open("w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
    w.writeheader()
    w.writerows(rows)

def cell(case,method):
    if (case,method) not in runs:
        return "Not run"
    r=runs[case,method]
    if r["status"]=="ok":
        return f'{r["cold_s"]:.5g} / {r["warm_s"]:.5g} / {r["peak_mib"]:.1f}'
    if r["status"]=="declined":
        return f'Declined in {r["cold_s"]:.3g} s'
    return r["status"].replace("_"," ")

lines=["# Matrix-module timing results","","Cells give cold seconds, warm seconds for 1,000 draws, and peak MiB.",
       "The main report describes budgets and verification.","",
       "| Circuit | Module plan | qsim | Aer MPS | Cotengra | MQT DDSIM | Integer Walsh |",
       "|---|---|---|---|---|---|---|"]
for name in [*(f"hidden{n}" for n in (10,19,28,37,55,82,118,172)), "random19","random37"]:
    lines.append("| "+" | ".join([name,*(cell(name,m) for m in ("module","qsim","aer_mps","tensor","dd","walsh"))])+" |")
checks=json.loads((root/"results"/"warm_support.json").read_text())
assert all(r["off_support"]==0 for r in checks)
lines.extend(["",f"Independent support check passed for {sum(r['draws_checked'] for r in checks):,} observed samples.",
              "See the per-backend JSONL records for scalar accuracy and intermediate timings."])
(root/"RESULTS.md").write_text("\n".join(lines)+"\n")
