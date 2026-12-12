"""Finite-depth classical Reidemeister search for oriented knot diagrams on S².

Positive path records replay using exact signed rotation data. Practical caps
always give unknown on a miss. The uniform Coward–Lackenby depth is optional.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'recovery/diagram'))
from bridge_check import braid_diagram, canonical, faces


def _boundaries(w):
    boundaries = defaultdict(list)
    for dart, face in enumerate(faces(w,False)):
        boundaries[face].append(dart//2)
    return list(boundaries.values())


def _bigons(w, boundaries):
    for edges in boundaries:
        if len(edges)!=2 or edges[0]==edges[1]:
            continue
        a,b=edges
        a0,a1=w[a],w[(a+1)%len(w)]
        b0,b1=w[b],w[(b+1)%len(w)]
        ids={a0//4,a1//4}
        if (len(ids)==2 and ids=={b0//4,b1//4} and (a0^a1)&1
                and not (a0^a1)&2 and not (b0^b1)&2 and (a0^b0)&2):
            yield ids


def _two_blocks(w, i, j, upper, lower):
    # A Reidemeister-II move can act on disjoint subarcs of the same
    # crossing-to-crossing edge. Keep both possible block orders there.
    if i<j:
        yield w[:i]+upper+w[i:j]+lower+w[j:]
    elif j<i:
        yield w[:j]+lower+w[j:i]+upper+w[i:]
    else:
        yield w[:i]+upper+lower+w[i:]
        yield w[:i]+lower+upper+w[i:]


def neighbors(w, max_crossings=None):
    """All R1-, R1+, R2-, R2+, R3 neighbors up to oriented sphere relabelling."""
    m=len(w)
    n=m//2
    boundaries=_boundaries(w)
    for edges in boundaries:
        if len(edges)==1:
            x=w[edges[0]]//4
            yield 'R1-',canonical(v for v in w if v//4!=x)
        if len(edges)==3 and len(set(edges))==3:
            endpoints=[(e,(e+1)%m) for e in edges]
            visits={i for side in endpoints for i in side}
            if len(visits)!=6 or len({w[i]//4 for i in visits})!=3:
                continue
            # Three strands must be totally ordered in height in the disk.
            # The upper strand has two over visits and the lower two under.
            if sorted(sum(bool(w[i]&2) for i in side) for side in endpoints)!=[0,1,2]:
                continue
            out=list(w)
            for i,j in endpoints:
                out[i],out[j]=w[j],w[i]
            yield 'R3',canonical(out)
    for ids in _bigons(w,boundaries):
        yield 'R2-',canonical(v for v in w if v//4 not in ids)
    if max_crossings is not None and n>=max_crossings:
        return
    for i in range(max(1,m)):
        for sign in (0,1):
            for first in (0,2):
                v=4*n+sign
                yield 'R1+',canonical(w[:i]+(v+first,v+2-first)+w[i:])
    if max_crossings is not None and n+2>max_crossings:
        return
    new={n,n+1}
    for i in range(max(1,m)):
        for j in range(max(1,m)):
            for s in (0,1):
                x,y=4*n+s,4*(n+1)+1-s
                upper=(x+2,y+2)
                for lower in ((x,y),(y,x)):
                    for candidate in _two_blocks(w,i,j,upper,lower):
                        try:
                            boundaries2=_boundaries(candidate)
                        except ValueError:
                            continue  # virtual or otherwise non-spherical code
                        if any(ids==new for ids in _bigons(candidate,boundaries2)):
                            yield 'R2+',canonical(candidate)


def _tower_at_least(depth, top, height_base, height_exponent):
    # For integer t>0 and y>=0, t>=2**y exactly when floor(log2(t))>=y.
    # Count how many inverse-exponential steps keep the proposed depth >=top.
    count=0
    x=depth
    while x>=top and x>0:
        count+=1
        x=x.bit_length()-1
    if top>0:
        count-=1
    # Compare height_base**height_exponent <= count by repeated squaring,
    # saturating at count+1. No power larger than the small comparison
    # operand needs to be represented, even for the published constant.
    if count<1:
        return False
    factor=height_base
    budget=count
    exponent=height_exponent
    while exponent:
        if exponent&1:
            if factor>budget:
                return False
            budget//=factor
        exponent//=2
        if exponent:
            factor=budget+1 if factor>budget//factor else factor*factor
    return True


def at_bound(depth, crossing_sum):
    """Compare depth to exp_2 iterated 10**(1_000_000*n) times on n."""
    if type(depth) is not int or depth<0 or type(crossing_sum) is not int or crossing_sum<0:
        raise ValueError('nonnegative integers required')
    return _tower_at_least(depth,crossing_sum,10,1_000_000*crossing_sum)


def _inputs(pair):
    if (type(pair) is not list or len(pair)!=2 or any(type(b) is not list
            or len(b)!=2 or type(b[1]) is not list for b in pair)):
        raise ValueError('expected a pair of braid knots')
    return tuple(braid_diagram(b) for b in pair)


def replay(pair,cert):
    a,b=_inputs(pair)
    if (type(cert) is not dict or cert.get('method')!='sphere-reidemeister' or
            json.dumps(cert.get('pair'))!=json.dumps(pair) or cert.get('verdict')!='equivalent'):
        raise ValueError('certificate does not match this input')
    current=a
    for step in cert['steps']:
        op=step['move']; nxt=tuple(step['diagram'])
        faces(nxt,False)
        if not any(name==op and w==nxt for name,w in neighbors(current,len(nxt)//2)):
            raise ValueError('invalid signed Reidemeister step')
        current=nxt
    if current!=b:
        raise ValueError('certificate endpoint mismatch')
    return 'equivalent'


def search(pair, max_depth=1, *, theoretical=False):
    if type(max_depth) is not int or max_depth<0:
        raise ValueError('nonnegative depth required')
    a,b=_inputs(pair)
    parents={a:None}
    frontier=[a]
    depth=0
    n=(len(a)+len(b))//2
    try:
        while True:
            if b in parents:
                walk=[]; node=b
                while parents[node] is not None:
                    old,op=parents[node]
                    walk.append({'move':op,'diagram':list(node)})
                    node=old
                cert={'method':'sphere-reidemeister','verdict':'equivalent','pair':pair,'steps':walk[::-1]}
                replay(pair,cert)
                return {'verdict':'equivalent','depth':depth,'visited':len(parents),'certificate':cert}
            if theoretical and at_bound(depth,n):
                return {'verdict':'inequivalent','reason':'Coward–Lackenby bound exhausted',
                        'depth':depth,'visited':len(parents)}
            if not theoretical and depth>=max_depth:
                return {'verdict':'unknown','reason':'requested depth exhausted','depth':depth,'visited':len(parents)}
            next_level=[]
            for w in frontier:
                for op,v in neighbors(w):
                    if v not in parents:
                        parents[v]=(w,op)
                        next_level.append(v)
            frontier=next_level
            depth+=1
    except (MemoryError,OverflowError,RecursionError) as error:
        return {'verdict':'unknown','reason':type(error).__name__,'depth':depth,'visited':len(parents)}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pair',type=Path)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--depth',type=int,default=1)
    group.add_argument('--theoretical-bound',action='store_true',help='explicit opt-in to the uniform tower-depth search')
    p.add_argument('--verify',type=Path)
    args=p.parse_args(); pair=json.loads(args.pair.read_text())
    result=replay(pair,json.loads(args.verify.read_text())) if args.verify else search(pair,args.depth,theoretical=args.theoretical_bound)
    print(json.dumps(result))
