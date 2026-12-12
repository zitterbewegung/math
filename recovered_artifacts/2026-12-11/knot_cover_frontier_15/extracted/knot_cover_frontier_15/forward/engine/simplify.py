"""Greedy cyclic reduction and destabilization diagnostic, with replay."""
import json,time
from certify import evaluate
from decide import verify

def normalize(b):
    path=[b]
    n,w=b
    def rotate(k):
        nonlocal w
        for _ in range(k):
            w=w[1:]+w[:1]
            path.append([n,w])
    while w:
        i=next((i for i in range(len(w)-1) if w[i]==-w[i+1]),None)
        if i is not None:
            w=w[:i]+w[i+2:]
        elif len(w)>1 and w[0]==-w[-1]:
            rotate(1)
            continue
        elif sum(abs(x)==n-1 for x in w)==1:
            rotate(next(i+1 for i,x in enumerate(w) if abs(x)==n-1)%len(w))
            n-=1
            w=w[:-1]
        else:
            rotate(min(range(len(w)),key=lambda i:w[i:]+w[:i]))
            break
        path.append([n,w])
    return path

if __name__=='__main__':
    with open('simplified.jsonl','w') as out:
        for line in open('results.jsonl'):
            row=json.loads(line)
            if row['kind']!='rewritten':continue
            pair=row['pair']
            start=time.perf_counter()
            a,b=map(normalize,pair)
            proof=None
            if a[-1]==b[-1]:
                proof=evaluate(pair,'moves',path=a+b[-2::-1] if len(b)>1 else a)
                assert verify(pair,proof)=='equivalent'
            print(json.dumps(dict(label=row['left'],certificate=proof,seconds=time.perf_counter()-start)),file=out)
