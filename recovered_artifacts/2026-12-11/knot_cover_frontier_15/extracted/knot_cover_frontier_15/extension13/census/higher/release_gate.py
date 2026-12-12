"""Verify independently that each of the last 94 degree-seven comparisons separates."""
from datetime import datetime, timezone
from itertools import combinations
import json
from pathlib import Path
import sqlite3
from full import BASE, HERE, DB, digest, dump
import deep_audit_status

SOURCES=BASE.parent/"checkcounts"


def main():
    deep_audit_status.main()
    deep=json.loads((HERE/"deep_replay.json").read_bytes())
    routes=deep["endpoint_routes"]
    con=sqlite3.connect(f"file:{DB}?mode=ro",uri=True)
    values={n:json.loads(s) for n,s in con.execute("select name,data from knots join sigs on knots.d7=sigs.id")}
    groups=json.loads((HERE/"ties_d6_through15.json").read_bytes())
    census_names={n for group in groups for n in group}
    counts={}
    for path in [SOURCES/"results.jsonl",SOURCES/"four.jsonl"]:
        for line in path.open():
            r=json.loads(line)
            if r["status"]!="match":continue
            n,k=r["name"],r["count"]
            if type(k)is not int or k!=sum(v for _,v in values[n]):
                raise ValueError(("independent count mismatch",n))
            if n in counts and counts[n]!=k:raise ValueError(("independent replays disagree",n))
            counts[n]=k
    if not set(counts)==set(values)==census_names:raise ValueError("incomplete terminal cover counts")
    comparisons=[]
    for group in groups:
        for a,b in combinations(group,2):
            if counts[a]!=counts[b]:
                comparisons.append({"names":[a,b],"independent_reason":"number of connected covers",
                                    "counts":[counts[a],counts[b]]})
            else:
                if a not in routes or b not in routes:raise ValueError(("missing full spectrum corroboration",a,b))
                left={tuple(x):n for x,n in values[a]};right={tuple(x):n for x,n in values[b]}
                witness=next((k for k in sorted(left.keys()|right.keys()) if left.get(k,0)!=right.get(k,0)),None)
                if witness is None:raise ValueError(("equal spectra",a,b))
                comparisons.append({"names":[a,b],"independent_reason":"integral H1 multiplicity",
                    "equal_cover_count":counts[a],"invariant_factors":witness,
                    "multiplicities":[left.get(witness,0),right.get(witness,0)],
                    "independent_routes":[routes[a],routes[b]]})
    n_count=sum(x["independent_reason"]=="number of connected covers" for x in comparisons)
    if len(comparisons)!=94 or n_count!=89:raise ValueError("unexpected gate counts")
    out={"frozen_utc":datetime.now(timezone.utc).isoformat(),"status":"passed","terminal_endpoints":len(values),
         "independent_counts":len(counts),"terminal_comparisons":len(comparisons),
         "independent_count_distinctions":n_count,"independent_homology_distinctions":len(comparisons)-n_count,
         "independent_complete_h1_endpoints":deep["matched_full_spectra"],
         "independent_complete_h1_pairs":deep["unduplicated_pairs_with_both_endpoints_replayed"],
         "independent_counts_sha256":{p:digest(SOURCES/p) for p in ("results.jsonl","four.jsonl")},
         "comparisons":comparisons}
    dump(HERE/"release_gate.json",out)
    print({k:v for k,v in out.items() if k not in ("comparisons","independent_counts_sha256")},flush=True)


if __name__=="__main__":
    main()
