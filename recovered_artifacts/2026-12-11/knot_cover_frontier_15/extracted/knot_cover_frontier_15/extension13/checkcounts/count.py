"""Count degree-seven connected covers from Spherogram PD Wirtinger arcs.

Enumeration uses a fixed first meridian per conjugacy class. A transversal
of the centralizer orbits pins the second meridian with exact weights; all
remaining choices are evaluated in vector batches. This routine computes
cardinalities only and uses neither the high-degree solver nor its tables.
"""
import argparse
from collections import Counter,defaultdict
from itertools import combinations,permutations
from pathlib import Path
import json, sqlite3, time
import numpy as np
from spherogram import Link

HERE=Path(__file__).resolve().parent
DATA=HERE.parent/'census/higher'
N=7


def plan(pd):
    link=Link(pd)
    pieces=link._pieces()
    incoming={p[-1][0]:i for i,p in enumerate(pieces)}
    outgoing={p[0][0]:i for i,p in enumerate(pieces)}
    over={cross:i for i,p in enumerate(pieces) for cross,sl in p[1:-1]}
    eq=[]
    for c in link.crossings:
        i,j=incoming[c],outgoing[c]
        eq.append((over[c],i if c.sign<0 else j,j if c.sign<0 else i))
    n=len(pieces)
    for nr in range(1,5):
        for seeds in combinations(range(n),nr):
            defined=set(seeds); remaining=list(eq); operations=[]
            while True:
                old=len(remaining); again=[]
                for a,b,c in remaining:
                    if a in defined and b in defined and c not in defined:
                        operations.append((0,a,b,c));defined.add(c)
                    elif a in defined and c in defined and b not in defined:
                        operations.append((1,a,c,b));defined.add(b)
                    else:
                        again.append((a,b,c))
                remaining=again
                if old==len(remaining):break
            if len(defined)==n:
                return n,seeds,operations,remaining
    return None


def cycles(p):
    todo=set(range(N)); parts=[]
    while todo:
        i=min(todo);length=0
        while i in todo:
            todo.remove(i);length+=1;i=p[i]
        parts.append(length)
    return tuple(sorted(parts))


def classes():
    P=np.array(list(permutations(range(N))),dtype=np.int32)
    Pinv=P.argsort(axis=1)
    w=np.array([N**i for i in range(N)],dtype=np.int32)
    mapping=np.empty(N**N,dtype=np.int16)
    indices=defaultdict(list)
    for i,p in enumerate(P):
        indices[cycles(p)].append(i)
    for typ,ids in indices.items():
        if len(ids)==1:continue
        Q=P[ids]; qi=Pinv[ids]; k=len(Q)
        mapping[Q@w]=np.arange(k)
        tab=np.empty((k,k),dtype=np.int16)
        inv=np.empty_like(tab)
        for i in range(k):
            tab[i]=mapping[Q[i][Q[:,qi[i]]] @ w]
            inv[i]=mapping[qi[i][Q[:,Q[i]]] @ w]
        central=np.where(np.all(P[:,Q[0]]==Q[0][P],axis=1))[0]
        pending=set(range(k));reps=[];weights=[]
        while pending:
            x=min(pending)
            orbit=mapping[(np.take_along_axis(P,Q[x][Pinv],axis=1)[central])@w]
            orbit=set(map(int,orbit));reps.append(x);weights.append(len(orbit));pending.difference_update(orbit)
        yield Q,tab,inv,np.array(reps,dtype=np.int16),np.array(weights,dtype=np.int64)


def connected(perms):
    seen={0}
    while True:
        more=seen.union(*(set(int(p[s]) for s in seen) for p in perms))
        if more==seen:return len(seen)==N
        seen=more


def count(scheme,catalog,limit):
    n,seeds,steps,checks=scheme
    if len(seeds)<2:return 1
    total=0
    for Q,tab,inv,reps,weights in catalog:
        k=len(Q)
        count=len(reps)*k**(len(seeds)-2)
        if count>limit:return None
        for offset in range(0,count,32768):
            ix=np.arange(offset,min(offset+32768,count),dtype=np.int64)
            digits=ix//len(reps)
            values=[None]*n
            values[seeds[0]]=np.zeros(len(ix),dtype=np.int16)
            values[seeds[1]]=reps[ix%len(reps)]
            for s in seeds[2:]:
                values[s]=(digits%k).astype(np.int16)
                digits//=k
            for sign,o,u,v in steps:
                values[v]=(inv if sign else tab)[values[o],values[u]]
            keep=np.ones(len(ix),dtype=bool)
            for o,u,v in checks:
                keep&=tab[values[o],values[u]]==values[v]
            for z in np.flatnonzero(keep):
                if connected([Q[values[s][z]] for s in seeds]):
                    total+=int(weights[ix[z]%len(reps)])*k
    if (total-720)%5040:raise ValueError(('orbit-size divisibility failed',total))
    return 1+(total-720)//5040


def getPD(name):
    code='K'+name.replace('_','') if ('a_' in name or 'n_' in name) else name
    return [list(v) for v in Link(code).PD_code()]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--limit',type=int,default=500000)
    args=p.parse_args()
    groups=json.loads((DATA/'ties_d6_through15.json').read_text())
    con=sqlite3.connect('file:'+str(DATA/'checkpoint.sqlite')+'?mode=ro',uri=True)
    catalog=list(classes())
    target=HERE/'results.jsonl'
    previous={json.loads(l)['name'] for l in target.read_text().splitlines()} if target.exists() else set()
    for group in groups:
        for name in group:
            if name in previous:continue
            start=time.perf_counter();pd=getPD(name);scheme=plan(pd)
            num=count(scheme,catalog,args.limit) if scheme else None
            expected=sum(w for _,w in json.loads(con.execute('select data from knots join sigs on d7=sigs.id where name=?',(name,)).fetchone()[0]))
            row={'name':name,'seeds':len(scheme[1]) if scheme else None,'pd':pd,'count':num,'checkpoint':expected,
                 'status':'over-budget' if num is None else 'match' if num==expected else 'mismatch','seconds':time.perf_counter()-start}
            with target.open('a') as f:f.write(json.dumps(row,separators=(',',':'))+'\n')
            if num is not None and num!=expected:raise ValueError(row)

if __name__=='__main__':main()
