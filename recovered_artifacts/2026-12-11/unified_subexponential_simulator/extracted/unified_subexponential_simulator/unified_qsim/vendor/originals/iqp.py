"""Exact basis-independent IQP Fourier sampling via radical fiber pinning.
No rejection or approximate probabilities. Unstructured fallback can be exponential.
"""
from random import Random
from algebra import *
from circuits import iqp

def uniform_solution(rows,rhs,n,rng):
    sol=solve(rows,rhs,n)
    if sol is None: raise ValueError('inconsistent affine support')
    v,K=sol
    return v^combine(K,rng.getrandbits(len(K)))

class IQPPlan:
    def __init__(self,n,f):
        if n<0 or any(t<0 or t>>n for t in f) or degree(f)>3: raise ValueError('invalid cubic ANF')
        self.n=n; self.f=f.copy(); self.quadratic=degree(f)<=2
        self.R=cubic_radical(f,n)
        if self.quadratic:
            rows=[affine_derivative(f,1<<i)[1] for i in range(n)]
            self.rad=solve(rows,[0]*n,n)[1]
            self.rhs=[affine_derivative(f,r)[0] for r in self.rad]
        elif self.R:
            self.U=isotropic(f,self.R); self.W=complement(self.U,n)
            self.rows=[]; self.const=[]
            for u in self.U:
                c,l=affine_derivative(f,u)
                self.const.append(c); self.rows.append(sum(parity(l&w)<<j for j,w in enumerate(self.W)))
        else:
            self.fallback=iqp(n,f)
    def sample(self,rng=None,stats=None):
        rng=rng or Random(); n=self.n
        if stats is None: stats={"pin_steps":0,"fallbacks":0,"max_residual":0}
        if self.quadratic: return uniform_solution(self.rad,self.rhs,n,rng)
        if not self.R:
            stats['fallbacks']+=1; stats['max_residual']=max(stats['max_residual'],n)
            return self.fallback.sample(rng)
        U,W=self.U,self.W; d=len(W); stats['pin_steps']+=1
        # Partial Fourier measurement is the image of a uniform W-coordinate.
        witness=rng.getrandbits(d)
        rhs=[parity(row&witness) for row in self.rows]
        label=sum((b^c)<<i for i,(b,c) in enumerate(zip(rhs,self.const)))
        v,K=solve(self.rows,rhs,d)
        g=restrict(self.f,n,combine(W,v),[combine(W,k) for k in K])
        beta=IQPPlan(len(K),g).sample(rng,stats)
        eta=uniform_solution(K,[beta>>i&1 for i in range(len(K))],d,rng)
        transformed=eta|(label<<d)
        return uniform_solution(W+U,[transformed>>i&1 for i in range(n)],n,rng)
