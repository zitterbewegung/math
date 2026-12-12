"""Contraction-kernel consensus for hidden cubic IQP private spaces.
No Pfaffians. The verifier from the immutable prior package is the soundness gate.
"""
from pathlib import Path
from itertools import chain
from math import ceil, log, log2
from random import Random
from time import perf_counter
import sys, zipfile
ROOT=Path(__file__).resolve().parent
OLD=ROOT/'prior'/'iqp_full_fibre'
if not OLD.is_dir():
    with zipfile.ZipFile(ROOT/'prior_iqp_full_fibre_research.zip') as z:
        z.extractall(ROOT/'prior')
sys.path.insert(0,str(OLD))
from fibre import (FullFibrePlan, verify_private, slices, contract, degree,
                   inverse_matrix, family, bits, parity, combine, basis)

class Span:
    """Bit-packed row echelon space; no tracking of redundant coordinates."""
    def __init__(self, rows=()):
        self.piv={}
        self.extend(rows)
    def add(self,v):
        while v:
            i=v.bit_length()-1
            if i not in self.piv:
                self.piv[i]=v
                return True
            v^=self.piv[i]
        return False
    def extend(self,rows):
        for v in rows:self.add(v)
    def __len__(self):return len(self.piv)
    def rows(self):return list(self.piv.values())
    def null(self,n):
        free=[i for i in range(n) if i not in self.piv]
        columns=[0]*n
        for j,i in enumerate(free):columns[i]=1<<j
        for i,row in sorted(self.piv.items()):
            v=0
            for j in bits(row^(1<<i)):v^=columns[j]
            columns[i]=v
        out=[0]*len(free)
        for i,v in enumerate(columns):
            for j in bits(v):out[j]|=1<<i
        return out


def intersection(A,B,n):
    return Span(chain(Span(A).null(n),Span(B).null(n))).null(n)


def common_kernel(T,probes):
    n=len(T);sp=Span()
    for v in probes:
        sp.extend(contract(T,v))
        if len(sp)==n:return []
    return sp.null(n)


def batch(T,k,L,rng):
    n=len(T);sp=Span()
    for _ in range(L):
        sp.extend(common_kernel(T,(rng.getrandbits(n) for _ in range(k))))
        if len(sp)==n:break
    return sp.rows()


def consensus(T,k,L,B,rng):
    n=len(T);W=[1<<i for i in range(n)];dims=[]
    for _ in range(B):
        U=batch(T,k,L,rng)
        W=intersection(W,U,n);dims.append((len(U),len(W)))
        if not W:break
    return W,dims


def theorem_parameters(n,delta=0.1):
    """Worst-case guarantee for rank-4, >=8-dim, two-control modules.
    This conservative schedule is NOT the default practical schedule.
    """
    if n<2 or not 0<delta<0.5:raise ValueError('invalid n/delta')
    B=ceil(log2(2*n/delta)); a=log(2*n*B/delta)
    k=max(2,ceil(log2(1024*(a+1))/4))
    L=ceil(2**(4*k)*a)
    return k,L,B


def dual_completion(T,U,rng,probes=8):
    """Try completing a partial private space using T(U,U,V)^ann.
    Random probing is only a candidate generator, not a correctness proof.
    """
    n=len(T);L=Span()
    for _ in range(probes):
        u=combine(U,rng.getrandbits(len(U)));A=contract(T,u)
        for v in U:
            cov=0
            for i in bits(v):cov^=A[i]
            L.add(cov)
    return L.null(n)


def geometry_candidates(n,f,seed=0,schedules=None,certified=False,delta=.1,complete=True):
    """Practical finite schedule; optional rigorous promised-family schedule.
    Candidate spaces are not assumed correct until verified.
    """
    start=perf_counter();T=slices(f,n);elapsed=perf_counter()-start;rng=Random(seed)
    if schedules is None:
        schedules=[(2,96,4),(2,160,6),(2,256,8),(3,512,4)]
    if certified:schedules=[*schedules,theorem_parameters(n,delta)]
    seen=set()
    for k,L,B in schedules:
        t=perf_counter();W,dims=consensus(T,k,L,B,rng);elapsed+=perf_counter()-t
        meta=dict(method='kernel consensus',k=k,L=L,B=B,dimensions=dims)
        candidates=[]
        if complete and 0<len(W)<n:
            t=perf_counter();U=dual_completion(T,W,rng);elapsed+=perf_counter()-t
            if 0<len(U)<n and len(U)%2==0:
                candidates.append((U,meta|dict(method='kernel consensus + dual completion' if len(U)!=len(W) or len(Span(U+W))!=len(W) else 'kernel consensus')))
        if 0<len(W)<n and len(W)%2==0:candidates.append((W,meta))
        for U,info in candidates:
            key=tuple(Span(U).null(n))
            if key not in seen:
                seen.add(key);yield U,info|dict(discovery_seconds=elapsed)


def recover_private_space(n,f,seed=0,schedules=None,certified=False,delta=.1):
    """Return a canonical rank-four private basis and metadata, even if the
    conditional Fourier phase is not quadratic. Requires an invertible affine
    reference form and the rank-gap certificate implemented in fast_basis.
    """
    from fast_basis import recognize_private
    if n<1 or degree(f)>3 or any(t<0 or t>>n for t in f):raise ValueError('invalid cubic ANF')
    failures=[];start=perf_counter()
    for W,meta in geometry_candidates(n,f,seed,schedules,certified,delta):
        try:P,g,r,blocks,mats,ell,G=recognize_private(n,f,W)
        except ValueError as ex:failures.append(str(ex));continue
        return P[r:],meta|dict(r=r,modules=list(map(len,blocks)),canonical_rank_four=True,total_seconds=perf_counter()-start)
    raise ValueError(f'no certified private space: {failures[-3:]}')


class GeometryPlan(FullFibrePlan):
    def __init__(self,n,f,seed=0,schedules=None,certified=False,delta=.1,max_local_controls=2):
        if n<1 or degree(f)>3 or any(t<0 or t>>n for t in f):raise ValueError('invalid cubic ANF')
        self.n=n;self.failed=[];start=perf_counter();verify_elapsed=0.0
        for W,meta in geometry_candidates(n,f,seed,schedules,certified,delta):
            t=perf_counter()
            try:
                from fast_basis import fast_verify_private
                P,G,r,info=fast_verify_private(n,f,W,max_local_controls)
            except ValueError as ex:
                verify_elapsed+=perf_counter()-t;self.failed.append((meta,str(ex)));continue
            self.cols,self.G,self.r=P,G,r;self.d=n-r;self.cm=(1<<r)-1
            self.output_inverse=inverse_matrix(tuple(P))
            self.metadata=info|meta|dict(preparation_seconds=perf_counter()-start,verification_seconds=verify_elapsed+perf_counter()-t,failed_candidates=self.failed)
            return
        raise ValueError(f'no verified kernel-consensus plan: {self.failed[-3:]}')
