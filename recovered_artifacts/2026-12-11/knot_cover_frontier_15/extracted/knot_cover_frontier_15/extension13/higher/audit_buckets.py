"""Verify all lower-degree ties and seventh-degree splits in specified PD replays."""
import argparse
from itertools import combinations
import json
from pathlib import Path
from compare_low_index import compare, HERE


def audit(path):
    groups=json.loads(path.read_text())
    result=compare(HERE/"low_index",HERE.parent/"census/higher/checkpoint.sqlite",path,range(2,8))
    if result["pending_in_census_ledger"]:
        raise ValueError("A reference spectrum is missing")
    rows=[]
    for group in groups:
        hist=[json.loads((HERE/"low_index"/(n+".json")).read_text())["spectra"] for n in group]
        for a,b in combinations(hist,2):
            if any(a[str(d)]!=b[str(d)] for d in range(2,7)) or a["7"]==b["7"]:
                raise ValueError(f"Wrong seventh-degree boundary for {group}")
        rows.append({"names":group,"d7_cover_counts":[sum(v[1] for v in rec["7"]) for rec in hist]})
    result["buckets"]=rows
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bucket_file",type=Path)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    result=audit(args.bucket_file)
    data=json.dumps(result,indent=2)+"\n"
    if args.output:
        args.output.write_text(data)
    print(f"{len(result['buckets'])} full buckets audited, {result['endpoints']} endpoints")
