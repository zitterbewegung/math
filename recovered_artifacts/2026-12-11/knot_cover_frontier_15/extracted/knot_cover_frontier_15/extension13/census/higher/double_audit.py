"""Independently check all stored double-cover homologies from integer Fox coloring matrices.

The reduced integral Fox coloring presentation presents H1 of the twofold
branched cover. For a knot the connected unbranched double cover adds one
free summand. No polynomial or specialized knot/group software enters this
calculation. DT data signs specify which of the two crossing visits is over.
"""
import argparse
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import sqlite3
from time import perf_counter
from flint import fmpz_mat
from full import decode

HERE=Path(__file__).resolve().parent


def double_spectrum(dt):
    n=len(dt)
    pairs=[(2*i+1,abs(x)) if x>0 else (abs(x),2*i+1) for i,x in enumerate(dt)]
    unders={u for o,u in pairs}
    arc_before=[0]*(2*n+1)
    arc=0
    for visit in range(1,2*n+1):
        arc_before[visit]=arc
        if visit in unders:
            arc=(arc+1)%n
    matrix=[[0]*n for _ in range(n)]
    for k,(over,under) in enumerate(pairs):
        i=arc_before[under];j=(i+1)%n
        matrix[k][arc_before[over]]+=2
        matrix[k][i]-=1
        matrix[k][j]-=1
    smith=fmpz_mat([row[:-1] for row in matrix[:-1]]).snf()
    factors=[abs(int(smith[i,i])) for i in range(n-1)]
    if 0 in factors:
        raise ValueError("singular reduced Fox matrix for a knot")
    return [[[v for v in factors if v>1]+[0],1]]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',type=Path,default=HERE/'checkpoint.sqlite')
    p.add_argument('--crossings',type=int,choices=(13,14,15),default=15)
    p.add_argument('--sample',type=int,default=0,help='first N in DB order, 0 for all')
    args=p.parse_args()
    c=sqlite3.connect(f'file:{args.db}?mode=ro',uri=True)
    expected={i:json.loads(data) for i,data in c.execute('select id,data from sigs where degree=2')}
    rows=c.execute('select name,crossings,dt,d2 from knots where crossings<=? order by id',(args.crossings,))
    times=perf_counter();count=Counter()
    for name,cross,code,ref in rows:
        refval=expected.get(ref)
        if refval is None:
            raise ValueError(('missing native d2 result',name))
        val=double_spectrum(decode(code))
        if val!=refval:
            raise ValueError((name,val,refval))
        count[cross]+=1
        if args.sample and sum(count.values())==args.sample:
            break
    out={'matched':sum(count.values()),'counts':count,'seconds':perf_counter()-times,'python_flint':version('python-flint')}
    print(json.dumps(out),flush=True)
    if not args.sample:
        (HERE/f'double_audit_{args.crossings}.json').write_text(json.dumps(out)+'\n')


if __name__=='__main__':
    main()
