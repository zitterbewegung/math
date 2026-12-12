"""Fair certificate search for oriented classical knot closures."""
import argparse
import json
from collections import deque
from itertools import permutations, product
from pathlib import Path

from torus import swap_certificate
from certify import evaluate, read, validate
from search import default_tables, inverse_columns


def tagged(braid):
    n,w = braid
    return [n+1,w+[n]*3]


def verify(pair, record):
    if record["method"] == "clifford-torus-swap":
        expected=swap_certificate(pair)
        if expected is None:
            raise ValueError("invalid coordinate swap")
    elif record["method"] == "trefoil-quandle":
        proof = evaluate([tagged(b) for b in pair],"quandle",record["table"])
        expected = dict(proof,pair=pair,method="trefoil-quandle")
    else:
        expected = evaluate(pair,record["method"],record.get("table"),record.get("path"))
    if json.dumps(expected,sort_keys=True) != json.dumps(record,sort_keys=True):
        raise ValueError("certificate mismatch")
    return expected["verdict"]


def neighbors(n,w):
    for s in (n,-n):
        yield n+1,w+(s,)
    if w and abs(w[-1])==n-1 and all(abs(x)<n-1 for x in w[:-1]):
        yield n-1,w[:-1]
    if w:
        yield n,w[1:]+w[:1]
        yield n,w[-1:]+w[:-1]
    for i in range(len(w)+1):
        for j in range(1,n):
            for s in (j,-j):
                yield n,w[:i]+(s,-s)+w[i:]
        if i+1<len(w):
            x,y=w[i:i+2]
            if x==-y:
                yield n,w[:i]+w[i+2:]
            if abs(abs(x)-abs(y))>1:
                yield n,w[:i]+(y,x)+w[i+2:]
            if i+2<len(w) and w[i+2]==x and abs(x-y)==1 and x*y>0:
                yield n,w[:i]+(y,x,y)+w[i+3:]


def move_search(pair):
    start,goal=((n,tuple(w)) for n,w in pair)
    queue=deque([start])
    parents={start:None}
    while queue:
        current=queue.popleft()
        if current==goal:
            path=[]
            while current is not None:
                path.append([current[0],list(current[1])])
                current=parents[current]
            yield evaluate(pair,"moves",path=path[::-1])
            return
        for node in neighbors(*current):
            if node not in parents:
                parents[node]=current
                queue.append(node)
        yield None


def table_search():
    yield from default_tables().values()
    n=1
    while True:
        columns=[[p for p in permutations(range(n)) if p[j]==j] for j in range(n)]
        for choice in product(*columns):
            t=[list(r) for r in zip(*choice)]
            try:
                inverse_columns(t)
            except ValueError:
                yield None
            else:
                yield t
        n+=1


def decide(pair,limit):
    for b in pair:
        validate(b)
    geometric=swap_certificate(pair)
    if geometric and (limit is None or limit>0):
        return geometric
    moves=move_search(pair)
    tables=table_search()
    step=0
    while limit is None or step<limit:
        step+=1
        proof=next(moves)
        if proof:
            return proof
        methods=[]
        if step==1:
            methods.append(("alexander",None))
        table=next(tables)
        if table:
            methods.extend([("quandle",table),("trefoil-quandle",table)])
        for method,t in methods:
            marked=method=="trefoil-quandle"
            try:
                proof=evaluate([tagged(b) for b in pair] if marked else pair,
                               "quandle" if marked else method,t)
            except ValueError as exc:
                if str(exc)!="equal values: inconclusive":
                    raise
            else:
                return dict(proof,pair=pair,method=method)
    return None


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pair")
    p.add_argument("--verify")
    p.add_argument("--limit",type=int,help="search iterations, not seconds")
    args=p.parse_args()
    pair=read(args.pair)
    if args.verify:
        print(verify(pair,read(args.verify)))
    else:
        result=decide(pair,args.limit)
        if result:
            verify(pair,result)
        print(json.dumps(result or {"status":"inconclusive"},indent=2))
