"""Audit panel completeness and recompute the first separating degrees from the spectra."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import argparse

HERE=Path(__file__).resolve().parent


def summarize():
    prefix=json.loads((HERE/"panel.json").read_text())["groups"]
    spread=json.loads((HERE/"spread_panel.json").read_text())
    answer={}
    for cross in (14,15):
        c=str(cross)
        plans=[("screen",[(i,group) for i,group in enumerate(prefix[c],1)]),
               ("spread",[(group["line"],group["knots"]) for group in spread[c]])]
        seen=set()
        counts=Counter()
        hardest=[]
        for file,plan in plans:
            rows=[json.loads(line) for line in (HERE/f"{file}_{cross}.jsonl").read_text().splitlines()]
            if len(rows)!=len(plan):
                raise ValueError(f"{cross}/{file}: incomplete")
            for row,(number,names) in zip(rows,plan):
                if number!=row["group_number"] or number in seen:
                    raise ValueError("Duplicate or misplaced source row")
                seen.add(number)
                remaining=set(combinations(names,2))
                verdicts={}
                for expected_d,step in enumerate(row["rounds"],2):
                    d=step["degree"]
                    values=step["spectra"]
                    if d!=expected_d or {name for pair in remaining for name in pair}!=set(values):
                        raise ValueError("Incomplete degree or endpoint coverage")
                    for key in list(remaining):
                        a,b=key
                        if values[a]!=values[b]:
                            verdicts[key]=d
                            remaining.remove(key)
                            counts[d]+=1
                            if d>=7:
                                hardest.append({"line":number,"names":list(key),"degree":d})
                if remaining or len(verdicts)!=len(row["results"]):
                    raise ValueError("Incomplete pair coverage")
                if any(verdicts[tuple(r["names"])]!=r["first_unequal_degree"] for r in row["results"]):
                    raise ValueError("Recorded depth disagrees with full homology histograms")
        answer[c]={"mutant_groups":len(seen),"pairs":sum(counts.values()),
                   "first_unequal_degree":dict(sorted(counts.items())),"deepest_pairs":hardest}
    return answer


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    args=p.parse_args()
    data=json.dumps(summarize(),indent=2)+"\n"
    path=HERE/"summary.json"
    if args.write:
        path.write_text(data)
    elif path.read_text()!=data:
        raise ValueError("Archived panel summary differs")
    print(data)
