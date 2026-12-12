"""Certified hidden overlapping Fourier pencils (standard library).
Run with PYTHONPATH set by run.sh. All masks little-endian.
"""
from fractions import Fraction
from random import Random
from itertools import combinations
from algebra import bits, parity, solve, combine, complement, multiply, degree, xor_items, gap
from hidden import basis, transform
from shared import recover_private
from instruments import inv, mult, discover_inverse
from iqp import IQPPlan, uniform_solution


def mv(A,v):
    return sum(parity(row & v)<<i for i,row in enumerate(A))


def polar_slices(g,r,d):
    cm=(1<<r)-1; mats=[[0]*d for _ in range(r+1)]
    for t in g:
        c=t&cm; w=t>>r
        if w.bit_count()>2: raise ValueError('nonquadratic private restriction')
        if w.bit_count()==2:
            if c.bit_count()>1: raise ValueError('not affine polar')
            i,j=bits(w); A=mats[c.bit_length()]; A[i]^=1<<j; A[j]^=1<<i
    return mats


def common_lagrangian(mats):
    """Cyclic isotropic orbit extension. Complete on commuting semisimple
    relative polar operators; sound on any input on which it succeeds."""
    d=len(mats[0]); A0=mats[0]; Ainv=inv(A0); R=[mult(Ainv,A) for A in mats[1:]]
    if d%2: raise ValueError('odd private dimension')
    if any(mult(A,B)!=mult(B,A) for A,B in combinations(R,2)):
        raise ValueError('noncommuting relative polar operators')
    U=[]
    while len(U)<d//2:
        orth=solve([mv(A0,u) for u in U],[0]*len(U),d)[1]
        ext=basis(U+orth)
        if len(ext)==len(U): raise ValueError('no orbit extension')
        # Maintain independent orbit vectors with packed elimination.
        pool=U.copy(); piv={}
        def add(v):
            x=v
            while x and x.bit_length()-1 in piv: x^=piv[x.bit_length()-1]
            if not x:return
            piv[x.bit_length()-1]=x;pool.append(v)
        pool=[]
        for u in U:add(u)
        add(ext[len(U)]); i=len(U)
        while i<len(pool):
            v=pool[i];i+=1
            for A in R:add(mv(A,v))
        if len(pool)>d//2 or any(parity(mv(A,u)&v) for A in mats for u,v in combinations(pool,2)):
            raise ValueError('cyclic orbit not isotropic')
        U=pool
    return U


def verify_private_general(n,f,W,require_quadratic=True):
    """No block split assumption. Verify all Boolean inverse and dual terms.
    Accept also non-bilinear-in-b private phases if the certificate works."""
    d=len(W);r=n-d;cm=(1<<r)-1
    if d<2 or d%2 or r<1:raise ValueError('invalid private dimension')
    C=complement(W,n);g=transform(f,C+W); A=polar_slices(g,r,d)
    U=common_lagrangian(A); V=complement(U,d); m=d//2
    P=C+[combine(W,v) for v in U+V]; g=transform(f,P)
    am=(1<<m)-1; h=set(); ell=[set() for _ in range(m)];M=[[0]*m for _ in range(r+1)]
    for t in g:
        c=t&cm;a=(t>>r)&am;b=t>>(r+m)
        if not a:h.add(t);continue
        if a.bit_count()!=1:raise ValueError('not affine in Lagrangian')
        i=next(bits(a))
        if not b:ell[i].add(c);continue
        if b.bit_count()!=1 or c.bit_count()>1:raise ValueError('not affine matrix pencil')
        M[c.bit_length()][i]^=b
    B,method=discover_inverse(M)
    # Fourier u,v occupy the old a,b indices. b=B(c)(u+ell(c)).
    rhs=[p|{1<<(r+i)} for i,p in enumerate(ell)]
    subs=[set() for _ in range(m)]
    for t,A in B.items():
        for j,row in enumerate(A):
            p=xor_items(x for i in bits(row) for x in rhs[i])
            subs[j].symmetric_difference_update(multiply({t},p))
    G=set()
    for t in h:
        p={t&cm}
        for j in bits(t>>(r+m)):p=multiply(p,subs[j])
        G.symmetric_difference_update(p)
    for j,p in enumerate(subs):G.symmetric_difference_update(multiply({1<<(r+m+j)},p))
    if require_quadratic and any((t&cm).bit_count()>2 for t in G):raise ValueError('dual phase not quadratic in controls')
    return P,G,r,method


class OverlapPlan:
    def __init__(self,n,f):
        if n<1 or any(t<0 or t>>n for t in f) or degree(f)>3:raise ValueError('invalid cubic ANF')
        self.n=n;last=None
        for W,k,rows in recover_private(n,f):
            try:P,G,r,method=verify_private_general(n,f,W)
            except ValueError as ex:last=ex;continue
            self.cols=P;self.G=G;self.r=r;self.d=n-r;self.cm=(1<<r)-1;self.method=method
            self.pfaffians=k;self.equations=rows
            return
        raise ValueError('no verified overlapping pencil: '+str(last))
    def condition(self,l):
        if l<0 or l>>self.d:raise ValueError('invalid label')
        return xor_items(t&self.cm for t in self.G if (t>>self.r)&l==t>>self.r)
    def amplitude(self,y):
        if y<0 or y>>self.n:raise ValueError('invalid output')
        z=sum(parity(y&c)<<i for i,c in enumerate(self.cols))
        q=self.condition(z>>self.r)^{1<<i for i in bits(z&self.cm)}
        return gap(q,self.r),self.r+self.d//2
    def probability(self,y):
        a,e=self.amplitude(y);return Fraction(a*a,1<<(2*e))
    def sample(self,rng=None):
        rng=rng or Random();l=rng.getrandbits(self.d);c=IQPPlan(self.r,self.condition(l)).sample(rng)
        z=c|(l<<self.r)
        return uniform_solution(self.cols,[z>>i&1 for i in range(self.n)],self.n,rng)


def gf8_mul(a,b):
    z=0
    while b:
        if b&1:z^=a
        b>>=1;a<<=1
        if a&8:a^=0b1011
    return z


def trace(a):return a^gf8_mul(a,a)^gf8_mul(gf8_mul(a,a),gf8_mul(a,a))


def gf8_family(blocks, dense=True):
    """Two GF(8) hyperbolic pairs per component; 2 controls per component.
    c -> (a,b) pairs after optional dense invertible binary mixing.
    M_j(c) corresponds to field scalar 4+a+2b, always nonzero.
    Each joint eigenspace over GF(8) has symplectic dimension 4.
    """
    r=2*blocks;n=r+12*blocks;f=set()
    for j in range(blocks):
        start=r+12*j
        for pair in range(2):
            a=start+6*pair;b=a+3
            for i,k in [(i,k) for i in range(3) for k in range(3)]:
                for c,s in [(0,4),(1<<(2*j),1),(1<<(2*j+1),2)]:
                    if trace(gf8_mul(s,gf8_mul(1<<i,1<<k))):f.add(c|(1<<(a+i))|(1<<(b+k)))
    if dense and blocks>1:
        # Full-rank coefficient matrix for every individual control is obtained
        # with an invertible binary map whose every 2x1 component is nonzero.
        # Over GF(4) use J+lambda I, lambda !=0,1; J^2=(b mod 2)J.
        cols=[]
        for j in range(blocks):
            for x in (1,2):
                # lambda = z in GF(4), z^2=z+1.
                diag=x^(2 if x==1 else 3)
                cols.append(sum((diag if k==j else x)<<(2*k) for k in range(blocks)))
        f=transform(f,cols+[1<<i for i in range(r,n)])
    return n,f,r
