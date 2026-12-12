"""Complete four-meridian entries by enforcing partial Wirtinger constraints early."""
from itertools import combinations
import json,time,sqlite3
import numpy as np
from spherogram import Link
from count import HERE,DATA,N,classes,connected

def relations(pd):
    link=Link(pd);pieces=link._pieces()
    first={p[0][0]:i for i,p in enumerate(pieces)}
    last={p[-1][0]:i for i,p in enumerate(pieces)}
    over={x:i for i,p in enumerate(pieces) for x,sl in p[1:-1]}
    return [(over[c],last[c],first[c]) if c.sign<0 else (over[c],first[c],last[c]) for c in link.crossings]

def close(known,equations):
    values=set(known);ops=[];checks=[];todo=list(equations)
    while True:
        new=[]
        for a,b,c in todo:
            if {a,b,c}<=values: checks.append((a,b,c))
            elif a in values and b in values:
                ops.append((0,a,b,c));values.add(c)
            elif a in values and c in values:
                ops.append((1,a,c,b));values.add(b)
            else:new.append((a,b,c))
        if len(todo)==len(new):return values,ops,checks,new
        todo=new

def best_plan(pd):
    eq=relations(pd);n=len(eq)
    best=None
    for seeds in combinations(range(n),3):
        known,ops,checks,todo=close(seeds,eq)
        for fourth in set(range(n))-known:
            full,ops2,checks2,unused=close(known|{fourth},todo)
            if unused:continue
            key=len(checks),len(known),len(checks2)
            if best is None or key>best[0]:
                best=key,(n,seeds,fourth,ops,checks,ops2,checks2)
            break
    return best[1]

def surviving(vals,ops,checks,tab,inv,size):
    for sign,o,u,v in ops:
        vals[v]=(inv if sign else tab)[vals[o],vals[u]]
    keep=np.ones(size,dtype=bool)
    for o,u,v in checks:keep&=tab[vals[o],vals[u]]==vals[v]
    return np.flatnonzero(keep)

def count_four(plan,catalog,deadline):
    n,seeds,fourth,ops,checks,ops2,checks2=plan
    total=0
    for Q,tab,inv,reps,weights in catalog:
        k=len(Q)
        # One representative per centralizer orbit for meridian two.
        ix=np.arange(len(reps)*k)
        src=[None]*n
        src[seeds[0]]=np.zeros(len(ix),dtype=np.int16)
        src[seeds[1]]=reps[ix%len(reps)]
        src[seeds[2]]=(ix//len(reps)).astype(np.int16)
        keep=surviving(src,ops,checks,tab,inv,len(ix))
        for base in range(0,len(keep)*k,32768):
            if time.perf_counter()>deadline:return None
            ind=np.arange(base,min(base+32768,len(keep)*k))
            row=keep[ind//k];vals=[None if v is None else v[row] for v in src]
            vals[fourth]=(ind%k).astype(np.int16)
            valid=surviving(vals,ops2,checks2,tab,inv,len(ind))
            for pos in valid:
                if connected([Q[vals[s][pos]] for s in (*seeds,fourth)]):
                    total+=int(weights[row[pos]%len(reps)])*k
    if (total-720)%5040:raise ValueError(('orbit divisibility',total))
    return (total-720)//5040+1

def main():
    subset=[json.loads(l) for l in (HERE/'results.jsonl').read_text().splitlines()]
    output=HERE/'four.jsonl'
    previous=[json.loads(l) for l in output.read_text().splitlines()] if output.exists() else []
    done={r['name'] for r in previous if r['status']=='match'}
    retry={r['name'] for r in previous if r['status']=='timeout'}
    catalog=list(classes())
    for row in subset:
        if row['status']!='over-budget' or row['name'] in done:continue
        t=time.perf_counter();scheme=best_plan(row['pd']);v=count_four(scheme,catalog,t+(120 if row['name'] in retry else 5))
        status='timeout' if v is None else ('match' if v==row['checkpoint'] else 'mismatch')
        rec={'name':row['name'],'count':v,'checkpoint':row['checkpoint'],'partial_constraints':len(scheme[4]),'status':status,'seconds':time.perf_counter()-t}
        with output.open('a') as f:f.write(json.dumps(rec)+'\n')
        if status=='mismatch':raise ValueError(rec)

if __name__=='__main__':main()
