"""Compare independent low-index histograms with a finished or active census checkpoint."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3

HERE=Path(__file__).resolve().parent


def compare(folder,checkpoint,pairs=None,degrees=()):
    con=sqlite3.connect(f"file:{checkpoint}?mode=ro",uri=True)
    matched=Counter()
    absent=[]
    targets=set() if pairs is None else {name for pair in json.loads(pairs.read_text()) for name in pair}
    completed=set()
    for file in sorted(folder.glob("*.json")):
        row=json.loads(file.read_text())
        if pairs is not None and row["name"] not in targets:
            continue
        if degrees and not all(str(d) in row["spectra"] for d in degrees):
            raise ValueError(f"Missing an expected spectrum for {row['name']}")
        completed.add(row["name"])
        for d,observed in row["spectra"].items():
            if degrees and int(d) not in degrees:
                continue
            if int(d) not in range(2,9) or str(int(d))!=d:
                raise ValueError(f"invalid degree {d}")
            result=con.execute(f"select sigs.data from knots left join sigs on knots.d{d}=sigs.id where name=?",
                               (row["name"],)).fetchone()
            if result is None:
                raise ValueError(f"Unexpected name {row['name']}")
            if result[0] is None:
                absent.append([row["name"],int(d)])
            elif json.loads(result[0])!=observed:
                raise ValueError(f"independent homology spectrum disagrees on {row['name']}, degree {d}")
            else:
                matched[d]+=1
    con.close()
    if pairs is not None and completed!=targets:
        raise ValueError(f"Missing independent records for {sorted(targets-completed)}")
    return {"endpoints":len(completed),"matched_by_degree":dict(sorted(matched.items())),"pending_in_census_ledger":absent}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=HERE/"low_index")
    p.add_argument("--checkpoint",type=Path,default=HERE.parent/"census/higher/checkpoint.sqlite")
    p.add_argument("--output",type=Path)
    p.add_argument("--pairs",type=Path)
    p.add_argument("--degrees",type=int,nargs="+")
    args=p.parse_args()
    data=json.dumps(compare(args.folder,args.checkpoint,args.pairs,args.degrees),indent=2)+"\n"
    if args.output:
        args.output.write_text(data)
    print(data)
