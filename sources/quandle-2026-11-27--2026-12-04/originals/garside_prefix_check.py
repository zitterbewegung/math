from itertools import permutations
from random import Random
import json

class Garside:
    def __init__(self,n):
        self.n=n; self.one=tuple(range(n)); self.delta=self.one[::-1]
        self.simples=list(permutations(range(n)))
        self.invsets={p:self.inversions(p) for p in self.simples}
        self.atoms=[]
        for i in range(n-1):
            a=list(self.one); a[i],a[i+1]=a[i+1],a[i]; self.atoms.append(tuple(a))
        self.moves={}
    def mul(self,p,q): return tuple(p[i] for i in q)
    def inv(self,p): return tuple(p.index(i) for i in self.one)
    def inversions(self,p):
        q=self.inv(p); return frozenset((i,j) for i in self.one for j in range(i+1,self.n) if q[i]>q[j])
    def pair(self,a,b):
        key=(a,b)
        if key not in self.moves:
            c=self.mul(self.inv(a),self.delta)
            common=self.invsets[c]&self.invsets[b]
            d=max((s for s in self.simples if self.invsets[s]<=common),key=lambda s:len(self.invsets[s]))
            self.moves[key]=(self.mul(a,d), self.mul(self.inv(d),b))
        return self.moves[key]
    def nf(self,w):
        w=list(w)
        # Any nontrivial transfer increases the left-weighted length potential.
        while True:
            changed=False
            for i in range(len(w)-1):
                a,b=self.pair(w[i],w[i+1])
                if (a,b)!=(w[i],w[i+1]):
                    w[i:i+2]=[a,b];changed=True
            if not changed:return tuple(a for a in w if a!=self.one)
    def truncate(self,w,r):
        state=()
        for a in reversed(w):state=self.nf((a,)+state)[:r]
        return state
    def signed_positive_part(self,word):
        r=0; out=[]
        # maintain beta=Delta^{-r} P
        for j in word:
            a=self.atoms[abs(j)-1]
            if j>0:out.append(a)
            else:
                out=[self.mul(self.mul(self.delta,x),self.delta) for x in out]
                out.append(self.mul(self.delta,self.inv(a)));r+=1
        return r,out

def run():
    rng=Random(20261202); results=[]
    for n in (3,4,5):
        g=Garside(n); checks=0; positive=0
        for trial in range(300):
            word=[rng.choice((-1,1))*rng.randrange(1,n) for _ in range(rng.randrange(1,41))]
            r,p=g.signed_positive_part(word); full=g.nf(p)
            for k in (0,1,2,3,5,r):
                assert g.truncate(p,k)==full[:k];checks+=1
            pred=g.truncate(p,r)==(g.delta,)*r
            assert pred==(full[:r]==(g.delta,)*r)
            positive+=pred
        results.append(dict(strands=n,words=300,prefix_checks=checks,positive_cases=positive))
    return results
if __name__=='__main__': print(json.dumps(run(),indent=2))
