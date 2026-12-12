"""Finite conjugacy class exploration and exact orbit-reduced braid counts."""
from itertools import product
import numpy as np

PRIMES=(3,5,7)

class ProjectiveGroup:
    def __init__(self,p):
        if p not in PRIMES: raise ValueError("unsupported field")
        self.p=p
        self.elements=sorted({self.canon(g) for g in product(range(p),repeat=4)
                              if (g[0]*g[3]-g[1]*g[2])%p==1})
    def canon(self,g):
        return min(tuple(x%self.p for x in g),tuple(-x%self.p for x in g))
    def mul(self,g,h):
        a,b,c,d=g
        e,f,i,j=h
        return self.canon((a*e+b*i,a*f+b*j,c*e+d*i,c*f+d*j))
    def inv(self,g):
        a,b,c,d=g
        return self.canon((d,-b,-c,a))
    def conjugate(self,x,y):
        return self.mul(self.mul(self.inv(y),x),y)
    def orbit(self,g):
        return sorted({self.conjugate(g,h) for h in self.elements})
    def classes(self):
        remaining=set(self.elements)
        classes=[]
        while remaining:
            orbit=self.orbit(min(remaining))
            remaining.difference_update(orbit)
            if len(orbit)>1: classes.append(orbit)
        return sorted(classes,key=lambda c:(len(c),c[0]))
    def tables(self,orbit):
        index={g:i for i,g in enumerate(orbit)}
        return tuple(np.array([[index[self.conjugate(x,y)] for y in controllers]
                               for x in orbit],dtype=np.int16)
                     for controllers in (orbit,list(map(self.inv,orbit))))

def pinned_count(braid,tables):
    width,word=braid
    pos,neg=tables
    q=len(pos)
    total=q**(width-1)
    pinned=0
    for start in range(0,total,16384):
        ids=np.arange(start,min(total,start+16384),dtype=np.int64)
        top=[np.zeros_like(ids)]
        for _ in range(width-1):
            top.append(ids%q)
            ids=ids//q
        current=top.copy()
        for g in word:
            i=abs(g)-1
            x,y=current[i:i+2]
            current[i:i+2]=(y,pos[x,y]) if g>0 else (neg[y,x],x)
        closed=current[0]==top[0]
        for i in range(1,width): closed &= current[i]==top[i]
        pinned+=int(np.count_nonzero(closed))
    return pinned

def record(pair,group,orbit):
    tables=group.tables(orbit)
    counts=[pinned_count(b,tables) for b in pair]
    if counts[0]==counts[1]: return None
    return dict(method="projective-class",pair=pair,prime=group.p,
                representative=list(orbit[0]),size=len(orbit),pinned=counts,
                values=[len(orbit)*n for n in counts],verdict="inequivalent")

def explore(pair):
    for prime in PRIMES:
        group=ProjectiveGroup(prime)
        for orbit in group.classes():
            if max(len(orbit)**(b[0]-1) for b in pair)>300000: continue
            cert=record(pair,group,orbit)
            if cert:return cert
