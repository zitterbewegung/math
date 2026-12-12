"""Extract exact equal-spectrum tuples from the deposited cumulative SQLite journal."""

import argparse
import json
from pathlib import Path
import sqlite3

HERE=Path(__file__).resolve().parent


def collisions(con, crossing, degree):
    fields=",".join(f"d{i}" for i in range(2,degree+1))
    complete=" and ".join(f"d{i} is not null" for i in range(2,degree+1))
    sql=f"""select group_concat(name,'|') from knots where crossings<=? and {complete}
            group by {fields} having count(*)>1"""
    return sorted(sorted(s.split("|")) for s, in con.execute(sql,(crossing,)))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("crossings",type=int,choices=(13,14,15))
    p.add_argument("degree",type=int,choices=range(2,9))
    p.add_argument("--db",type=Path,default=HERE/"checkpoint.sqlite")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    con=sqlite3.connect(f"file:{a.db}?mode=ro",uri=True)
    groups=collisions(con,a.crossings,a.degree)
    text=json.dumps(groups,separators=(",",":"))+"\n"
    if a.out:
        a.out.write_text(text)
    else:
        print(text,end="")
