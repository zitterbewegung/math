"""Exact normalized Kauffman bracket at A=2 for an explicit braid."""
from fractions import Fraction

def join_bottom(pairing,i,j):
    a,b=pairing[i],pairing[j]
    if a==j:
        return pairing,True
    changed=list(pairing)
    changed[i],changed[j]=j,i
    changed[a],changed[b]=b,a
    return tuple(changed),False

def closure_loops(pairing,n):
    seen=set()
    loops=0
    for start in range(2*n):
        if start in seen:continue
        loops+=1
        x=start
        while x not in seen:
            seen.add(x)
            x=pairing[x]
            seen.add(x)
            x=(x+n)%(2*n)
    return loops

def bracket(braid):
    n,w=braid
    identity=tuple(range(n,2*n))+tuple(range(n))
    states={identity:1}
    peak=1
    writhe=0
    for g in w:
        writhe+=1 if g>0 else -1
        straight,cup=(16,4) if g>0 else (4,16)
        i=n+abs(g)-1
        new={}
        for state,coeff in states.items():
            new[state]=new.get(state,0)+straight*coeff
            joined,loop=join_bottom(state,i,i+1)
            factor=-17*cup//4 if loop else cup
            new[joined]=new.get(joined,0)+factor*coeff
        states={s:v for s,v in new.items() if v}
        peak=max(peak,len(states))
    total=sum(v*Fraction(-17,4)**(closure_loops(s,n)-1) for s,v in states.items())
    return str(total*Fraction(-8)**(-writhe)/8**len(w)),peak
