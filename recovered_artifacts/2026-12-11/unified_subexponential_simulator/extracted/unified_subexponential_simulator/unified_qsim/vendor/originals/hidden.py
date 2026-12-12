"""Basis-independent recognition of a radical-free cubic Fourier family.
ANFs and vectors are integer bit masks. See RESEARCH.md for proof and scope.
"""
from itertools import combinations
from random import Random
from fractions import Fraction
from algebra import (bits, parity, combine, degree, solve, multiply, gap,
                     cubic_radical, xor_items, evaluate)
from instruments import inv
from iqp import IQPPlan, uniform_solution


def transpose(cols,n):
    return tuple(sum(((v>>i)&1)<<j for j,v in enumerate(cols)) for i in range(n))


def basis(vectors):
    piv={}; out=[]
    for v in vectors:
        x=v
        while x and x.bit_length()-1 in piv: x^=piv[x.bit_length()-1]
        if x: piv[x.bit_length()-1]=x; out.append(v)
    return out


def transform(f,cols):
    """Exact f(P y) via elementary substitutions; P must be square invertible."""
    n=len(cols); rows=list(transpose(cols,n)); ops=[]
    for j in range(n):
        i=next((i for i in range(j,n) if rows[i]>>j&1),None)
        if i is None: raise ValueError('singular basis')
        if i!=j: rows[i],rows[j]=rows[j],rows[i]; ops.append((0,i,j))
        for i in range(n):
            if i!=j and rows[i]>>j&1:
                rows[i]^=rows[j]; ops.append((1,i,j))
    g=set(f)
    for op,i,j in ops:
        a,b=1<<i,1<<j
        if op==0:
            g={t^(a|b) if bool(t&a)!=bool(t&b) else t for t in g}
        else:
            g.symmetric_difference_update(xor_items((t^a)|b for t in g if t&a))
    return g


def center(f,n):
    """Solve centroid equations in n^2 unknowns, columns packed in masks."""
    T=[[0]*n for _ in range(n)]
    for t in f:
        if t.bit_count()==3:
            for i,j in combinations(bits(t),2):
                T[i][j]^=t^(1<<i)^(1<<j); T[j][i]=T[i][j]
    piv={}
    for i,j in combinations(range(n),2):
        for k in range(n):
            x=(T[j][k]<<(i*n))^(T[i][k]<<(j*n))
            while x:
                p=x.bit_length()-1
                if p not in piv: piv[p]=x; break
                x^=piv[p]
    ns=solve(piv.values(),[0]*len(piv),n*n)[1]
    mask=(1<<n)-1
    return [tuple((a>>(i*n))&mask for i in range(n)) for a in ns]


def center_blocks(f,n):
    if cubic_radical(f,n): raise ValueError('nonzero cubic radical: use radical backend')
    C=center(f,n); blocks=[[1<<i for i in range(n)]]
    for A in C:
        if any(combine(A,a)!=a for a in A): raise ValueError('center not split Boolean')
        new=[]
        for B in blocks:
            im=basis(combine(A,b) for b in B)
            ker=basis(b^combine(A,b) for b in B)
            if len(im)+len(ker)!=len(B): raise ValueError('invalid center split')
            new.extend(x for x in (im,ker) if x)
        blocks=new
    if len(blocks)!=len(C) or len(basis(sum(blocks,[])))!=n:
        raise ValueError('center did not yield complete split')
    return blocks


def control_factor(local,d):
    """Kernel of alpha -> alpha wedge T, computed by 4-form coefficients."""
    rows={}
    for t in local:
        if t.bit_count()!=3: continue
        for i in range(d):
            a=1<<i
            if not t&a: rows[t|a]=rows.get(t|a,0)^a
    K=solve(rows.values(),[0]*len(rows),d)[1]
    if len(K)!=1 or d<5 or d%2==0: raise ValueError('not a unique one-control block')
    return K[0]


def quadratic_dual(q,d):
    """Walsh phase of a homogeneous nonsingular quadratic Boolean polynomial."""
    rows=[0]*d
    for t in q:
        if t.bit_count()!=2: raise ValueError('nonhomogeneous quadratic')
        i,j=bits(t); rows[i]^=1<<j; rows[j]^=1<<i
    inverse=inv(rows)
    g=gap(q,d)
    if d%2 or abs(g)!=1<<(d//2): raise ValueError('not bent')
    dual=transform(q,transpose(inverse,d))
    if g<0: dual.symmetric_difference_update({0})
    return dual


class HiddenPlan:
    """No basis, dimension hint, or control labels supplied. Exact IQP queries.
    Accepts a verifiable subclass with split centroid and local quadratic fibers.
    """
    def __init__(self,n,f):
        if n<1 or degree(f)>3 or any(t<0 or t>>n for t in f): raise ValueError('invalid cubic ANF')
        blocks=center_blocks(f,n); self.r=len(blocks); self.n=n
        flat=sum(blocks,[]); g=transform(f,flat)
        controls=[]; priv=[]; start=0
        for B in blocks:
            d=len(B); mask=(1<<d)-1
            loc={(t>>start)&mask for t in g if t.bit_count()==3 and t&~(mask<<start)==0}
            alpha=control_factor(loc,d)
            pivot=(alpha&-alpha); _,W=solve([alpha],[0],d)
            controls.append(combine(B,pivot)); priv.append([combine(B,w) for w in W]); start+=d
        self.cols=controls+sum(priv,[])
        g=transform(f,self.cols); r=self.r; cm=(1<<r)-1; self.d=n-r
        ranges=[]; pos=r
        for W in priv:
            ranges.append((pos,len(W))); pos+=len(W)
        owner={j:i for i,(p,d) in enumerate(ranges) for j in range(p,p+d)}
        h=set(); qs=[[set(),set()] for _ in priv]; ell=[set() for _ in range(n)]
        for t in g:
            c=t&cm; w=t&~cm
            if not w: h.add(c); continue
            ix=list(bits(w)); j=owner[ix[0]]; p,d=ranges[j]
            if len(ix)==1:
                ell[ix[0]].add(c)
            elif len(ix)==2 and owner[ix[1]]==j and c in (0,1<<j):
                term=w>>p
                if not c:
                    qs[j][0].symmetric_difference_update({term}); qs[j][1].symmetric_difference_update({term})
                else: qs[j][1].symmetric_difference_update({term})
            else: raise ValueError('nonlocal private quadratic or unsupported cubic term')
        G=h.copy()
        for j,(p,d) in enumerate(ranges):
            dual=[]
            for q in qs[j]:
                local=quadratic_dual(q,d)
                out=set()
                for t in local:
                    term={0}
                    for i in bits(t): term=multiply(term,ell[p+i]|{1<<(p+i)})
                    out.symmetric_difference_update(term)
                dual.append(out)
            G.symmetric_difference_update(dual[0]); G.symmetric_difference_update(multiply({1<<j},dual[0]^dual[1]))
        if any((t&cm).bit_count()>2 for t in G): raise ValueError('non-Clifford conditional Fourier phase')
        self.G=G; self.cm=cm; self.block_sizes=tuple(len(B) for B in blocks)
    def condition(self,label):
        if label<0 or label>>self.d: raise ValueError('invalid label')
        return xor_items(t&self.cm for t in self.G if (t>>self.r)&label==t>>self.r)
    def amplitude(self,y):
        """Return exact integer / 2^exponent (not square-root exponent)."""
        if y<0 or y>>self.n: raise ValueError('invalid output')
        z=sum(parity(y&c)<<i for i,c in enumerate(self.cols))
        q=self.condition(z>>self.r)^{1<<i for i in bits(z&self.cm)}
        return gap(q,self.r),self.r+self.d//2
    def probability(self,y):
        a,e=self.amplitude(y); return Fraction(a*a,1<<(2*e))
    def sample(self,rng=None):
        rng=rng or Random(); label=rng.getrandbits(self.d)
        c=IQPPlan(self.r,self.condition(label)).sample(rng)
        z=c|(label<<self.r)
        return uniform_solution(self.cols,[z>>i&1 for i in range(self.n)],self.n,rng)


def example_family(r,rng,block_sizes=None):
    """M=I+cA, where A is block diagonal with irreducible 2x2 matrices."""
    if block_sizes is None: block_sizes=[2]*r
    f=set(); p=r
    for j,m in enumerate(block_sizes):
        if m%2 or m<2: raise ValueError('even m required')
        for i in range(m): f.add((1<<(p+i))|(1<<(p+m+i)))
        for i in range(0,m,2):
            for a,b in ((i,i+1),(i+1,i),(i+1,i+1)):
                f.add((1<<j)|(1<<(p+a))|(1<<(p+m+b)))
        p+=2*m
    for i in range(r):
        if rng.randrange(2): f.add(1<<i)
    for i,j in combinations(range(r),2):
        if rng.randrange(2): f.add((1<<i)|(1<<j))
    return p,f


def random_basis(n,rng):
    cols=[1<<i for i in range(n)]
    for i in range(5*n):
        a,b=rng.sample(range(n),2); cols[a]^=cols[b]
    return cols
