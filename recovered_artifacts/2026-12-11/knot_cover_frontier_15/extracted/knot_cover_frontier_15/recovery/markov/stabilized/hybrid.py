"""Search for a common conjugate after bounded width reduction and stabilization.

The standard-library verifier checks local rewrites and terminal equality with
the Artin action on a free group. Sage/libbraiding is used only for discovery.
"""
import argparse
import heapq
import itertools
import json
import sys
from functools import lru_cache
from pathlib import Path
from time import perf_counter

if __package__ and "." in __package__:
    from ..replay_words import artin, check_word, inverse, need, replay_path, rotation
    from ..word_search import choices, pack_step, reflected
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from replay_words import artin, check_word, inverse, need, replay_path, rotation
    from word_search import choices, pack_step, reflected


def lifted(braid, step):
    n, w = braid
    check_word(n, w)
    need(type(step) is dict and set(step) == {"reflect", "cut", "before", "sign"},
         "malformed lift")
    need(type(step["reflect"]) is bool, "invalid half-twist flag")
    if step["reflect"]:
        w = list(reflected(n, w))
    w = rotation(w, step["cut"])
    d = step["before"]
    check_word(n, d)
    sign = step["sign"]
    need(type(sign) is int and sign in (-1, 1), "invalid stabilization sign")
    return [n+1, inverse(d) + w + d + [sign*n]]


def verify(pair, cert):
    """Verify exactly using the supplied input pair and standard Python."""
    need(type(pair) is list and len(pair) == 2, "invalid pair")
    for n, w in pair:
        check_word(n, w)
    need(cert.get("method") == "reduced-stabilized-conjugacy" and
         cert.get("verdict") == "equivalent", "wrong method or verdict")
    need(json.dumps(pair) == json.dumps(cert["pair"]), "different input pair")
    side = cert["reduced_side"]
    need(type(side) is int and side in (0,1), "invalid reduction side")
    endpoints = list(pair)
    endpoints[side] = replay_path(pair[side], cert["reduction"])
    need(len(cert["lifts"]) == 2, "two lifts required")
    ends = [lifted(b,s) for b,s in zip(endpoints, cert["lifts"])]
    (n,u),(m,v) = ends
    need(n==m, "different terminal widths")
    d = cert["conjugator"]
    check_word(n,d)
    need(artin(n,u+d) == artin(n,d+v), "failed conjugator equation")
    return "equivalent"


def fingerprint(n, w):
    """Conjugacy-invariant exponent sum and unreduced Burau trace, t=2 mod 1009."""
    rows = [[int(i==j) for j in range(n)] for i in range(n)]
    exponent = 0
    for g in w:
        i=abs(g)-1
        a,b=rows[i:i+2]
        if g>0:
            rows[i:i+2]=[[(2*y-x)%1009 for x,y in zip(a,b)],a]
            exponent += 1
        else:
            rows[i:i+2]=[b,[((x+y)*505)%1009 for x,y in zip(a,b)]]
            exponent -= 1
    return exponent, sum(rows[i][i] for i in range(n))%1009


def possible_lifts(braid):
    n,w = braid
    seen = set()
    for flip in (False,True):
        for cut in range(max(1,len(w))):
            for d in ([],[n-1],[1-n]) if n>1 else ([],):
                for sign in (1,-1):
                    step = dict(reflect=flip,cut=cut,before=d,sign=sign)
                    m,v = lifted(braid,step)
                    key = tuple(v)
                    if key in seen:
                        continue
                    seen.add(key)
                    yield fingerprint(m,v), v, step


@lru_cache(maxsize=50000)
def canonical(n,w):
    """Lexicographically first cyclic shift of w or its half-twist conjugate."""
    if not w:
        return (n,w),(False,0)
    possibilities=[]
    for flip,v in ((False,w),(True,reflected(n,w))):
        first=min(v)
        possibilities.extend((v[i:]+v[:i],flip,i) for i,g in enumerate(v) if g==first)
    best,flip,cut = min(possibilities)
    return (n,best),(flip,cut)


def priority(node):
    n,w=node
    edge=min(sum(abs(g)==1 for g in w),sum(abs(g)==n-1 for g in w))
    variation=sum(abs(a-b) for a,b in zip(w,w[1:]))
    return n,len(w),edge,variation


def path_to(parents,node):
    steps=[]
    while parents[node][0] is not None:
        node,step=parents[node]
        steps.append(step)
    return [parents[node][1]]+steps[::-1]


def discover(pair, *, seconds=5.0, max_expansions=20000, max_candidates=64, stats=None):
    """Reduce the wider braid, then try one explicit lift of each equal-width end.

    Each lift admits both signs, every cyclic cut, either half-twist reflection
    and optional conjugation by the last generator or its inverse.
    """
    from sage.groups.braid import BraidGroup
    start = perf_counter()
    if stats is None:
        stats={}
    stats.update(expanded=0,candidates=0,conjugacy_calls=0)
    side=int(pair[1][0]>=pair[0][0])
    smaller=pair[1-side]
    width=smaller[0]
    if width<2 or pair[side][0] <= width:
        return None
    n,word=pair[side]
    root, transformation = canonical(n,tuple(word))
    parents={root:(None,pack_step(("start",), transformation))}
    queue=[(priority(root),0,root)]
    sequence=itertools.count(1)
    lookup={}
    for key,w,step in possible_lifts(smaller):
        lookup.setdefault(key,[]).append((w,step))
    group=BraidGroup(width+1)
    while queue and stats["expanded"] < max_expansions:
        if seconds is not None and perf_counter()-start>=seconds:
            break
        _,_,node=heapq.heappop(queue)
        n,v=node
        if n==width and len(v)<=len(smaller[1]):
            if stats["candidates"]>=max_candidates:
                break
            stats["candidates"]+=1
            for key,other,step in possible_lifts([n,list(v)]):
                if seconds is not None and perf_counter()-start>=seconds:
                    return None
                for fixed,s in lookup.get(key,()):
                    stats["conjugacy_calls"]+=1
                    words=(fixed,other) if side else (other,fixed)
                    d=group(words[0]).conjugating_braid(group(words[1]))
                    if d is None:
                        continue
                    cert=dict(method="reduced-stabilized-conjugacy",verdict="equivalent",
                              pair=pair,reduced_side=side,reduction=path_to(parents,node),
                              lifts=[s,step] if side else [step,s],
                              conjugator=list(map(int,d.Tietze())))
                    cert=json.loads(json.dumps(cert))
                    verify(pair,cert)
                    return cert
        stats["expanded"]+=1
        for (m,vv),move in choices(n,v):
            if m<width:
                continue
            child,transform=canonical(m,vv)
            if child in parents:
                continue
            parents[child]=(node,pack_step(move,transform))
            heapq.heappush(queue,(priority(child),next(sequence),child))
    return None


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=["discover","verify"])
    p.add_argument("cases",type=Path)
    p.add_argument("id")
    p.add_argument("certificate",type=Path)
    p.add_argument("--seconds",type=float,default=5)
    p.add_argument("--max-expansions",type=int,default=20000)
    p.add_argument("--max-candidates",type=int,default=64)
    args=p.parse_args()
    pair=next(c["pair"] for c in json.loads(args.cases.read_text()) if c["id"]==args.id)
    if args.mode=="verify":
        print(verify(pair,json.loads(args.certificate.read_text())))
        return
    import sage.all  # Initialize Sage before the per-pair timed search.
    stats={}
    start=perf_counter()
    cert=discover(pair,seconds=args.seconds,max_expansions=args.max_expansions,
                  max_candidates=args.max_candidates,stats=stats)
    stats["wall_s"]=perf_counter()-start
    stats["found"]=cert is not None
    print(json.dumps(stats))
    if cert is not None:
        args.certificate.write_text(json.dumps(cert,indent=2)+"\n")


if __name__=="__main__":
    main()
