"""Check all warm draws against the independent support oracle."""
from pathlib import Path
import numpy as np
import json
from make_cases import fixture, reference, walsh

ROOT=Path(__file__).resolve().parent
checks=[]
for file in sorted((ROOT/"results").glob("*/*.jsonl")):
    if file.name=="summary.jsonl":
        continue
    log=[json.loads(line) for line in file.read_text().splitlines()]
    sample=next((r for r in log if r["stage"]=="warm"),None)
    if sample is None:
        continue
    name,method=file.stem.split("_",1)
    case=json.loads((ROOT/"cases"/(name+".json")).read_text())
    n=case["n"]
    ys=sample["samples"]
    if n<=19:
        gaps=walsh(n,case["anf"])[np.array(ys,dtype=np.int64)]
        off=int(np.count_nonzero(gaps==0))
    elif name.startswith("hidden"):
        _,(r,P,g,forms)=fixture((n+8)//9)
        off=sum(a==0 for a,_ in reference(n,r,P,g,forms,ys))
    else:
        continue
    checks.append(dict(case=name,method=method,draws_checked=len(ys),off_support=off))
    assert off==0
(ROOT/"results"/"warm_support.json").write_text(json.dumps(checks,indent=2)+"\n")
print(f"{sum(row['draws_checked'] for row in checks)} draws checked across {len(checks)} runs")
