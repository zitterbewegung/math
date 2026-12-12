"""Independent exact checks and reproducible controlled benchmarks."""
from geometry import *
from fast_basis import fast_transform, fast_verify_private
from fibre import (random_basis, transform, B0,B1,B2,add_matrix,matrix_vector,
                   evaluate, FullFibrePlan)
from itertools import combinations
from fractions import Fraction
import numpy as np
import csv


def walsh(n,f):
    x=np.arange(1<<n,dtype=np.uint32);b=np.zeros(len(x),dtype=np.bool_)
    for t in f:b^=(x&t)==t
    a=1-2*b.astype(np.int64)
    for j in range(n):
        m=1<<j;v=a.reshape(-1,2*m);l=v[:,:m].copy();rr=v[:,m:].copy();v[:,:m]=l+rr;v[:,m:]=l-rr
    return a


def check_transform():
    rng=Random(17);count=0
    for n in (3,5,8,12,18):
        mons=[sum(1<<i for i in ix) for j in range(4) for ix in combinations(range(n),j)]
        for _ in range(8):
            f={t for t in mons if rng.randrange(2)};P=random_basis(n,rng);g=fast_transform(f,P)
            assert g==transform(f,P)
            for _ in range(32):
                x=rng.getrandbits(n);assert evaluate(g,x)==evaluate(f,combine(P,x));count+=1
    print('40 independent transform comparisons,',count,'direct truth-value checks')


def make_forms(r,forms,seed):
    rng=Random(seed);n=r+8*len(forms);f=set()
    for j,(a,b) in enumerate(forms):
        for k,M in enumerate((B0,B1,B2)):
            for i,l in combinations(range(8),2):
                if M[i]>>l&1:
                    t=(1<<(r+j*8+i))|(1<<(r+j*8+l))
                    for c in ([0] if k==0 else [1<<z for z in bits((a,b)[k-1])]):f.symmetric_difference_update({t|c})
    for i,j in combinations(range(r),2):
        if rng.randrange(2):f.add((1<<i)|(1<<j))
    for i in range(n):
        if rng.randrange(2):f.add(1<<i)
    if rng.randrange(2):f.add(0)
    P=random_basis(n,rng);return n,fast_transform(f,P),r,P,f


def correct_W(p,P,r):
    return p.r==r and all(combine(P,w)&((1<<r)-1)==0 for w in p.cols[r:])


def local_phase(M):return {(1<<i)|(1<<j) for i,j in combinations(range(8),2) if M[i]>>j&1}


def direct_reference(n,r,P,g,forms,ys):
    tables={a:walsh(8,local_phase(add_matrix(add_matrix(B0,B1 if a&1 else (0,)*8),B2 if a&2 else (0,)*8))) for a in range(4)}
    cm=(1<<r)-1;H={t for t in g if not t&~cm};ell=sum(t for t in g if t.bit_count()==1 and t&~cm)
    Pinv=inverse_matrix(tuple(P))
    for y in ys:
        z=matrix_vector(Pinv,y);w=(z^ell)>>r;total=0
        for c in range(1<<r):
            prod=(-1)**(evaluate(H,c)^parity(c&z))
            for j,(a,b) in enumerate(forms):prod*=int(tables[parity(c&a)|(parity(c&b)<<1)][(w>>(8*j))&255])
            total+=prod
        yield total


def adversarial():
    # Even two independent pure-control probes can retain the entire control space.
    n,f,r,P,g=family([(0,1)],seed=1,scramble=False);T=slices(g,n)
    K=common_kernel(T,[1,2]);assert all(Span(K).add(v)==False for v in [1,2])
    try:fast_verify_private(n,g,[1<<i for i in range(2,n-1)]+[1]);raise AssertionError('corrupted candidate accepted')
    except ValueError:pass
    # Dimension four does not give a rank gap: nonzero controls have rank four.
    # Two invertible 2x2 coefficient matrices I,A with I+A invertible.
    I=(1,2);A=(2,3);h=set()
    for j,M in enumerate((I,A)):
        for i in range(2):
            for k in bits(M[i]):h.add((1<<j)|(1<<(2+i))|(1<<(4+k)))
    U=slices(h,6);assert len(Span(contract(U,1)))==4 and len(Span(contract(U,2)))==4
    print('adversarial checks: contaminated common kernel; corrupted W rejected; dimension-four rank-gap counterexample')


def run():
    check_transform();adversarial();rng=Random(91);rows=[];checks=0;probchecks=0;oldchecks=0
    # Same exact inputs and timing environment for old/new comparison.
    for r in (2,3,4,5,7,10,14,20):
        forms=[(1<<i,1<<(i+1)) for i in range(r-1)]
        if r<=4:n,f,r,P,g=family([(i,i+1) for i in range(r-1)],seed=77)
        else:n,f,r,P,g=make_forms(r,forms,77)
        t=perf_counter();p=GeometryPlan(n,f,seed=42);prep=perf_counter()-t
        assert correct_W(p,P,r) and p.metadata['canonical_rank_four']
        old_s='';count=0
        if r<=4:
            t=perf_counter();old=FullFibrePlan(n,f,methods=('pfaffian',),pf_random_budget=8000);old_s=perf_counter()-t
            for _ in range(128):
                y=rng.getrandbits(n);a,e=p.amplitude(y);b,h=old.amplitude(y);assert a*(1<<h)==b*(1<<e);oldchecks+=1
        if n<=19:
            ref=walsh(n,f);ys=range(1<<n) if n<=10 else [rng.getrandbits(n) for _ in range(512)]
            for y in ys:
                a,e=p.amplitude(y);assert a*(1<<n)==int(ref[y])*(1<<e);count+=1
            if n==10:
                from fibre import IQPPlan
                for l in range(1<<p.d):
                    qp=IQPPlan(p.r,p.condition(l))
                    for u in range(1<<p.r):
                        y=matrix_vector(p.output_inverse,u|(l<<p.r));good=all(parity(w&u)==b for w,b in zip(qp.rad,qp.rhs))
                        assert Fraction(int(good),1<<(p.d+p.r-len(qp.rad)))==Fraction(int(ref[y])**2,1<<(2*n));probchecks+=1
        elif r<=10:
            ys=[rng.getrandbits(n) for _ in range(64 if r<10 else 16)]
            for y,b in zip(ys,direct_reference(n,r,P,g,forms,ys)):
                a,e=p.amplitude(y);assert a*(1<<n)==b*(1<<e);count+=1
        checks+=count
        t=perf_counter()
        for _ in range(100):p.amplitude(rng.getrandbits(n))
        query=(perf_counter()-t)/100
        t=perf_counter();samples=[p.sample(rng) for _ in range(100)];sample=(perf_counter()-t)/100
        assert all(p.probability(y)>0 for y in samples)
        row=dict(n=n,r=r,terms=len(f),prep_s=prep,discovery_s=p.metadata['discovery_seconds'],verify_s=p.metadata['verification_seconds'],old_pfaffian_prep_s=old_s,query_s=query,sample_s=sample,method=p.metadata['method'],checks=count,failed=len(p.failed),schedule=(p.metadata['k'],p.metadata['L'],p.metadata['B']),batch_dimensions=p.metadata['dimensions'])
        rows.append(row);print(row,flush=True)
    # Non-coordinate control combinations, cycles, and repeated local kernels.
    for r,forms in [(3,[(3,4),(5,2),(1,6)]),(4,[(3,12),(5,10),(1,2),(3,12)]),(5,[(3,12),(5,16),(6,9),(17,10),(7,24)])]:
        for seed in (3,8,19):
            n,f,r,P,g=make_forms(r,forms,seed);p=GeometryPlan(n,f,seed=seed)
            assert correct_W(p,P,r);ys=[rng.getrandbits(n) for _ in range(32)]
            for y,b in zip(ys,direct_reference(n,r,P,g,forms,ys)):
                a,e=p.amplitude(y);assert a*(1<<n)==b*(1<<e);checks+=1
        print('arbitrary shared control maps',r,'passed 3 scrambles',flush=True)
    with open('benchmark.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('independent exact amplitude comparisons',checks,'sampling-probability comparisons',probchecks,'old/new comparisons',oldchecks)
    print('ALL CHECKS PASSED')

if __name__=='__main__':run()
