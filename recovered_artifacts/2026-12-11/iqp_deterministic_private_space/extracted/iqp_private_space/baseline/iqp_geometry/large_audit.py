"""Independent large-instance reference using original local Walsh tables
and a separately implemented quadratic-pair summation algorithm.
"""
from verify_geometry import *
from geometry import recover_private_space


def pair_gap(q,n):
    q=set(q);live=(1<<n)-1;scale=1
    while True:
        pair=next((t for t in q if t.bit_count()==2),None)
        if pair is None:
            return 0 if any(t for t in q) else scale*(1<<live.bit_count())*(-1 if 0 in q else 1)
        i,j=bits(pair);a,b=1<<i,1<<j
        L={t^a for t in q if t&a and not t&b};M={t^b for t in q if t&b and not t&a}
        q={t for t in q if not t&pair}
        for u in L:
            for v in M:q.symmetric_difference_update({u|v})
        live^=pair;scale*=2


def reference(n,r,P,g,forms,ys):
    tables={a:walsh(8,local_phase(add_matrix(add_matrix(B0,B1 if a&1 else (0,)*8),B2 if a&2 else (0,)*8))) for a in range(4)}
    cm=(1<<r)-1;H={t for t in g if not t&~cm};ell=sum(t for t in g if t.bit_count()==1 and t&~cm);Pinv=inverse_matrix(tuple(P))
    for y in ys:
        z=matrix_vector(Pinv,y);w=(z^ell)>>r
        q=H^{1<<i for i in bits(z&cm)}
        for j,(a,b) in enumerate(forms):
            s=[int(tables[i][(w>>(8*j))&255]<0) for i in range(4)]
            if s[0]:q.symmetric_difference_update({0})
            if s[0]^s[1]:q.symmetric_difference_update({1<<i for i in bits(a)})
            if s[0]^s[2]:q.symmetric_difference_update({1<<i for i in bits(b)})
            if s[0]^s[1]^s[2]^s[3]:
                for i in bits(a):
                    for k in bits(b):q.symmetric_difference_update({(1<<i)|(1<<k)})
        yield pair_gap(q,r),r+(n-r)//2


def main():
    rng=Random(22);checks=0
    for r in (2,5,10,14,20):
        forms=[(1<<i,1<<(i+1)) for i in range(r-1)];n,f,r,P,g=make_forms(r,forms,77)
        p=GeometryPlan(n,f,seed=42);ys=[rng.getrandbits(n) for _ in range(64)]
        for y,(b,h) in zip(ys,reference(n,r,P,g,forms,ys)):
            a,e=p.amplitude(y);assert a*(1<<h)==b*(1<<e);checks+=1
        if r<=5:
            for (b,h),v in zip(reference(n,r,P,g,forms,ys),direct_reference(n,r,P,g,forms,ys)):
                assert b*(1<<n)==v*(1<<h)
        print(n,'64 independent local-Walsh/pair-gap comparisons passed',flush=True)
    n,_,r,_,g=family([(0,1),(1,2)],seed=77,scramble=False);g^={7};P=random_basis(n,Random(77));f=fast_transform(g,P)
    W,meta=recover_private_space(n,f,seed=42);assert len(W)==n-r and all(not(combine(P,w)&7) for w in W)
    try:GeometryPlan(n,f,seed=42,schedules=[(2,96,4)]);raise AssertionError('expected rejection')
    except ValueError as e:assert 'conditional dual exceeds quadratic' in str(e)
    print('Private discovery succeeds even with a cubic residual; simulator correctly rejects it.')
    print(checks,'large-audit comparisons; ALL CHECKS PASSED')

if __name__=='__main__':main()
