"""Isolate the width planning effect of subtracting the detected symmetric background."""
import csv
from pathlib import Path
from statistics import median
from time import perf_counter

from grid_experiment import grid_gates, reference_gap
from unified_qsim.weight_events import compile_weight_iqp
from unified_qsim.width_elimination import WidthConfig, plan_elimination

ROOT=Path(__file__).resolve().parents[1]


def main():
    rows=[]
    refs=[]
    with (ROOT/"results/grid_benchmarks.csv").open() as f:
        inputs=[r for r in csv.DictReader(f) if r["method"]=="extension"]
    for row in inputs:
        a,b,outcome=(int(row[k]) for k in ("rows","cols","outcome"))
        n=a*b
        cert=compile_weight_iqp(n,grid_gates(a,b),0)
        for mode,phase in (("raw",cert.phase),("after_weight_removal",cert.background.residual)):
            stats={}
            p=plan_elimination(n,phase,WidthConfig(),stats=stats)
            rows.append(dict(n=n,mode=mode,terms=len(phase),plan_found=p is not None,
                             width=p.induced_width if p else "",reason=stats.get("decline_reason"),
                             planning_s=stats["planning_seconds"]))
        times=[]
        for _ in range(3):
            t=perf_counter()
            val=reference_gap(a,b,outcome)
            times.append(perf_counter()-t)
        assert val==int(row["signed_reference_gap"])
        refs.append(dict(rows=a,cols=b,n=n,median_seconds=median(times),signed_gap=val))
    for path,data in [("width_ablation.csv",rows),("supplied_grid_reference.csv",refs)]:
        with (ROOT/"results"/path).open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)


if __name__=="__main__":
    main()
