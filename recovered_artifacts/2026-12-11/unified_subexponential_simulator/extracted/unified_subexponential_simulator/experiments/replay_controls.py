"""Compare both settings with historical probabilities on every frozen v0.2.0 fixture."""
import csv
import json
from math import isclose
from pathlib import Path
from time import perf_counter

from unified_qsim import BudgetExceeded, SimulatorConfig, UnifiedSimulator

ROOT = Path(__file__).resolve().parents[1]


def main():
    cases = json.loads((ROOT/"fixtures/prior_circuits.json").read_text())
    with (ROOT/"fixtures/v020_probabilities.csv").open() as f:
        refs={r["case"]:float(r["core_release_probability"]) for r in csv.DictReader(f)}
    rows=[]
    for case in cases:
        for enabled in (False,True):
            start=perf_counter()
            sim=UnifiedSimulator(case["n"],case["gates"],config=SimulatorConfig(
                enable_width_reduction=enabled,max_seconds=6))
            try:
                p=sim.probability(case["outcome"])
                assert isclose(float(p),refs[case["name"]],rel_tol=1e-12,abs_tol=1e-16)
                status="matched"
            except BudgetExceeded as exc:
                p=None
                status=str(exc)
            stats=sim.stats()["contraction"]
            rows.append(dict(case=case["name"],n=case["n"],enabled=enabled,status=status,
                             probability=str(p),seconds=perf_counter()-start,
                             accepted_width=stats.get("width_max_actual",""),
                             weight_modes=stats.get("weight_modes",0)))
    with (ROOT/"results/historical_controls.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
    print(f"{sum(r['status']=='matched' for r in rows)}/{len(rows)} matched")


if __name__=="__main__":
    main()
