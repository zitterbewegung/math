"""Exact GF(2) algebra and basis-independent cubic gap solver. Standard library only.
ANF polynomials are sets of monomial bitmasks, including 0 for constant 1.
"""
from dataclasses import dataclass
from itertools import combinations

def parity(x): return x.bit_count() & 1

def bits(x):
    while x:
        b = x & -x
        yield b.bit_length()-1
        x ^= b

def xor_items(items):
    out = set()
    for x in items:
        if x in out: out.remove(x)
        else: out.add(x)
    return out

def degree(f): return max((t.bit_count() for t in f), default=0)
def evaluate(f,x): return sum((x&t)==t for t in f)&1

def multiply(f,g): return xor_items(a|b for a in f for b in g)

def combine(columns,x):
    v=0
    for i in bits(x): v ^= columns[i]
    return v

def coordinates(columns, v):
    piv={}
    for i,c in enumerate(columns):
        x,y=c,1<<i
        while x and x.bit_length()-1 in piv:
            a,b=piv[x.bit_length()-1]; x^=a; y^=b
        if not x: raise ValueError('dependent columns')
        piv[x.bit_length()-1]=(x,y)
    y=0
    while v:
        p=v.bit_length()-1
        if p not in piv: raise ValueError('outside column span')
        a,b=piv[p]; v^=a; y^=b
    return y

def restrict(f, n, offset, columns):
    """Return ANF f(offset + columns*y), exactly (Boolean, not formal ring)."""
    forms=[set() for _ in range(n)]
    for i in bits(offset): forms[i].add(0)
    for j,c in enumerate(columns):
        for i in bits(c): forms[i].add(1<<j)
    out=set()
    for t in f:
        p={0}
        for i in bits(t):
            p=multiply(p,forms[i])
            if not p: break
        out.symmetric_difference_update(p)
    return out

def solve(rows, rhs, n):
    """Affine linear solve. Return (offset, nullspace columns) or None."""
    piv={}
    for a,b in zip(rows,rhs):
        while a and a.bit_length()-1 in piv:
            c,d=piv[a.bit_length()-1]; a^=c; b^=d
        if not a:
            if b: return None
        else: piv[a.bit_length()-1]=(a,b)
    def complete(x, homogeneous):
        for i,(a,b) in sorted(piv.items()):
            if parity(a&x) ^ (0 if homogeneous else b): x ^= 1<<i
        return x
    return complete(0,False),[complete(1<<i,True) for i in range(n) if i not in piv]

def complement(U,n):
    piv={}
    def insert(v):
        while v and v.bit_length()-1 in piv: v^=piv[v.bit_length()-1]
        if not v: return False
        piv[v.bit_length()-1]=v
        return True
    for u in U:
        if not insert(u): raise ValueError('dependent subspace')
    return [1<<i for i in range(n) if insert(1<<i)]

def cubic_radical(f,n):
    rows={}
    for t in f:
        if t.bit_count()==3:
            for i,j in combinations(bits(t),2):
                key=(i,j); rows[key]=rows.get(key,0)^(t^(1<<i)^(1<<j))
    return solve(rows.values(),[0]*len(rows),n)[1]

def affine_derivative(f,r):
    """For r in the cubic radical: D_r f(x)=const+linear*x."""
    const=lin=0
    for t in f:
        missing=t&~r
        if t and not missing: const ^= 1
        if t.bit_count()>=2:
            if not missing: lin ^= t
            elif missing.bit_count()==1: lin ^= missing
    return const,lin

def isotropic(f,R):
    """Symplectic Gram-Schmidt on the quadratic form restricted to R."""
    pool=[(r,affine_derivative(f,r)[1]) for r in R]
    out=[]
    while pool:
        a,A=pool.pop(); out.append(a)
        j=next((j for j,(b,B) in enumerate(pool) if parity(A&b)),None)
        if j is None: continue
        b,B=pool.pop(j)
        new=[]
        for w,W in pool:
            if parity(B&w): w^=a; W^=A
            if parity(A&w): w^=b; W^=B
            new.append((w,W))
        pool=new
    return out

def pin(f,n,U):
    """Sum the U-coordinates. Return (2^dim U, residual, new_n) or None."""
    W=complement(U,n)
    rows=[]; rhs=[]
    for u in U:
        c,l=affine_derivative(f,u)
        rows.append(sum(parity(l&w)<<j for j,w in enumerate(W)))
        rhs.append(c)
    sol=solve(rows,rhs,len(W))
    if sol is None: return None
    v,K=sol
    return 1<<len(U),restrict(f,n,combine(W,v),[combine(W,k) for k in K]),len(K)

def brute_gap(f,n): return sum(1-2*evaluate(f,x) for x in range(1<<n))

def cubic_components(f,n):
    p=list(range(n))
    def root(i):
        while p[i]!=i: p[i]=p[p[i]]; i=p[i]
        return i
    for t in f:
        if t.bit_count()==3:
            i,j,k=bits(t); p[root(j)]=root(i); p[root(k)]=root(i)
    groups={}
    for i in range(n): groups.setdefault(root(i),[]).append(i)
    return list(groups.values())

@dataclass
class Stats:
    nodes:int=0
    pinned:int=0
    branches:int=0
    sectors:int=0
    max_residual:int=0

def gap(f,n,stats=None,cut_limit=3):
    """Exact gap: radical pinning, low-rank Fourier cuts, then branching.
    Worst case exponential. For instances reduced without branching and with
    polynomially many sector subproblems, this is polynomial.
    """
    if n<0 or any(t<0 or t>>n for t in f) or degree(f)>3: raise ValueError('invalid cubic ANF')
    if stats is None: stats=Stats()
    stats.nodes+=1
    if not f or f=={0}: return (-1 if 0 in f else 1)*(1<<n)
    R=cubic_radical(f,n)
    if R:
        U=isotropic(f,R); stats.pinned+=len(U)
        p=pin(f,n,U)
        if p is None: return 0
        scale,g,k=p
        return scale*gap(g,k,stats,cut_limit)
    stats.max_residual=max(stats.max_residual,n)
    groups=cubic_components(f,n)
    if len(groups)>1:
        # A balanced candidate cut along cubic components. Quadratic terms may cross.
        groups.sort(key=len,reverse=True); left=[]; right=[]
        for g in groups: (left if len(left)<=len(right) else right).extend(g)
        L=sum(1<<i for i in left); Rmask=((1<<n)-1)^L
        fl=set(); fr=set(); rows=[0]*len(right); rindex={v:i for i,v in enumerate(right)}
        lindex={v:i for i,v in enumerate(left)}
        for t in f:
            if t&~L==0: fl.add(sum(1<<lindex[i] for i in bits(t)))
            elif t&~Rmask==0: fr.add(sum(1<<rindex[i] for i in bits(t)))
            else:
                assert t.bit_count()==2
                i=next(bits(t&L)); j=next(bits(t&Rmask))
                rows[rindex[j]]^=1<<lindex[i]
        # basis of row space of cross matrix; labels are evaluations on left.
        base=[]; piv={}
        for v in rows:
            x=v
            while x and x.bit_length()-1 in piv: x^=piv[x.bit_length()-1]
            if x: piv[x.bit_length()-1]=x; base.append(x)
        d=len(base)
        if d<=cut_limit:
            coeff=[coordinates(base,v) for v in rows]
            total=0; stats.sectors+=1<<d
            for label in range(1<<d):
                sol=solve(base,[label>>i&1 for i in range(d)],len(left))
                assert sol is not None
                v,K=sol
                g=restrict(fl,len(left),v,K)
                h=fr.copy()
                for i,row in enumerate(coeff):
                    if parity(row&label): h.symmetric_difference_update({1<<i})
                total+=gap(g,len(K),stats,cut_limit)*gap(h,len(right),stats,cut_limit)
            return total
    # exact fallback; choose high cubic incidence. Never silently approximate.
    score=[0]*n
    for t in f:
        if t.bit_count()==3:
            for i in bits(t): score[i]+=1
    i=max(range(n),key=score.__getitem__); stats.branches+=1
    columns=[1<<j for j in range(n) if j!=i]
    return sum(gap(restrict(f,n,b<<i,columns),n-1,stats,cut_limit) for b in (0,1))
