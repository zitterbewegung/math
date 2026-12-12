"""Independently aggregate adaptive cover signatures and replay bounded query examples."""
from collections import Counter
import argparse
import json
from pathlib import Path
import sqlite3
import sys
from time import perf_counter

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent))
from extension13.catalog.lookup import DB, Table


def summarize(con, limit):
    group = [tuple((i,) for i, in con.execute("select id from knots where crossings <= ?",(limit,)))]
    stages=[]
    for d in range(2,12):
        if f'd{d}' not in [col[1] for col in con.execute("pragma table_info(knots)")]:
            break
        values=dict(con.execute(f"select id,d{d} from knots where crossings <= ?",(limit,)))
        updated=[]
        missing=0
        for bucket in group:
            if len(bucket)<=1:
                updated.append(bucket)
                continue
            cells={}
            if any(values[row[0]] is None for row in bucket):
                missing += sum(values[row[0]] is None for row in bucket)
                updated.append(bucket)
                continue
            for row in bucket:
                cells.setdefault(values[row[0]],[]).append(row)
            updated.extend(cells.values())
        group=updated
        collisions=sum(len(bucket)*(len(bucket)-1)//2 for bucket in group)
        stages.append(dict(degree=d,unseparated_pairs=collisions,missing=missing,
                           singleton_names=sum(len(bucket)==1 for bucket in group)))
        if not collisions or missing:
            break
    return stages


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--through',type=int,default=15);p.add_argument('--out',type=Path)
    args=p.parse_args()
    table=Table(args.through)
    stages={n:summarize(table.connection,n) for n in range(12,args.through+1)}
    # Compare alternative known braids to the large input roster; labels are used only for scoring.
    rows=json.loads((HERE.parent.parent/'no_poly_table/queries.json').read_bytes())
    tests=[]
    for r in rows:
        start=perf_counter(); record=table.query(r['query'])
        if r['expected_name'] not in record['candidates']:
            raise ValueError(r['id'])
        tests.append(dict(id=r['id'],expected=r['expected_name'],candidates=record['candidates'],
                          seconds=perf_counter()-start,degree=record['trace'][-1]['degree'] if record['trace'] else None))
    result=dict(stages=stages,queries=tests)
    if args.out:
        args.out.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(json.dumps({'stages':{k:v[-1] for k,v in stages.items()},
                      'correct_singletons':sum(len(row['candidates'])==1 for row in tests),'queries':len(tests)}))


if __name__=='__main__':
    main()
