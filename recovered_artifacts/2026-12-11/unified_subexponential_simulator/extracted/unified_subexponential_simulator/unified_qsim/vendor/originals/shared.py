"""Deterministic discovery of hidden shared-control quadratic Fourier pencils.
Verified exact queries, including rejection of arbitrary unsupported inputs.
No dimension or original coordinates supplied. See RESEARCH.md.
"""
from math import ceil,log2,log
from random import Random
from fractions import Fraction
from itertools import combinations
from algebra import bits,parity,solve,combine,complement,multiply,degree,xor_items,gap
from hidden import basis,transform,quadratic_dual
from iqp import IQPPlan,uniform_solution


def slices(f,n):
    T=[[0]*n for _ in range(n)]
    for t in f:
        if t.bit_count()==3:
            for i,j in combinations(bits(t),2):
                T[i][j]^=t^(1<<i)^(1<<j); T[j][i]=T[i][j]
    return T


def contract(T,v):
    out=[0]*len(T)
    for i in bits(v):out=[a^b for a,b in zip(out,T[i])]
    return out


def product_linear(a,b,n):
    """Packed Boolean quadratic product: linear bits 0..n-1,
    quadratic bit n+i*n+j for i<j. All squares are reduced x_i^2=x_i.
    """
    z=a&b
    for i in bits(a|b):
        row=((b if a>>i&1 else 0)^(a if b>>i&1 else 0))&~((1<<(i+1))-1)
        z|=row<<(n+i*n)
    return z


def recover_private(n,f):
    """Deterministic Pfaffian linearization. On the promised family, the
    linear part of the row span is exactly the hidden control covector space.
    Yields candidates after each independent linear equation is discovered.
    """
    T=slices(f,n);piv={};linear=[];tested=0
    for i,j,k,l in combinations(range(n),4):
        tested+=1
        z=product_linear(T[i][j],T[k][l],n)^product_linear(T[i][k],T[j][l],n)^product_linear(T[i][l],T[j][k],n)
        while z and z.bit_length()-1 in piv:z^=piv[z.bit_length()-1]
        if not z:continue
        piv[z.bit_length()-1]=z
        if z.bit_length()<=n:
            linear.append(z)
            _,W=solve(linear,[0]*len(linear),n)
            yield W,tested,len(piv)


def verify_private(n,f,W):
    """Deterministic certificate verification of private space and shared linear controls.
    No bipartition needed. Recovers coefficient blocks using kernels of polar slices.
    """
    d=len(W);r=n-d
    if d<2 or d%2 or r<1:raise ValueError('invalid private width')
    C=complement(W,n);g=transform(f,C+W);cm=(1<<r)-1
    mats=[[0]*d for _ in range(r)]; base=[0]*d
    h=set(); ell=[set() for _ in range(d)];terms=[]
    for t in g:
        c=t&cm; w=t>>r
        if not w:
            h.add(c)
        elif w.bit_count()==1:ell[next(bits(w))].add(c)
        elif w.bit_count()==2 and c.bit_count()<=1:
            i,j=bits(w); A=base if not c else mats[next(bits(c))]
            A[i]^=1<<j; A[j]^=1<<i;terms.append((c,w))
        else:raise ValueError('not quadratic on private fibers')
    # R_i = A0^-1 Ai. On the promised direct private blocks it is zero or invertible.
    from instruments import inv,mult
    A0inv=inv(base); relative=[mult(A0inv,A) for A in mats]
    blocks=[([1<<i for i in range(d)],0)]
    for i,R in enumerate(relative):
        nxt=[]
        for B,alpha in blocks:
            images=[sum(parity(row&v)<<j for j,row in enumerate(R)) for v in B]
            im=basis(images)
            _,ker=solve([sum(((v>>j)&1)<<k for k,v in enumerate(images)) for j in range(d)],[0]*d,len(B))
            ker=[combine(B,v) for v in ker]
            if len(basis(im+ker))!=len(B):raise ValueError('not split kernel/image')
            # Images must be inside the current block (check membership).
            if len(basis(B+im))!=len(B):raise ValueError('image not invariant')
            if ker:nxt.append((ker,alpha))
            if im:nxt.append((im,alpha|(1<<i)))
        blocks=nxt
    if len(basis(sum((B for B,a in blocks),[])))!=d:raise ValueError('incomplete split')
    # Transform the full phase into the discovered block basis and verify each
    # local private polar depends on only one (possibly shared) linear control.
    P=C+[combine(W,v) for B,a in blocks for v in B]
    g=transform(f,P);owner={};ranges=[];pos=r
    for j,(B,a) in enumerate(blocks):
        ranges.append((pos,len(B),a));owner.update({i:j for i in range(pos,pos+len(B))});pos+=len(B)
    h=set(); ell=[set() for _ in range(n)]; qs=[[set(),{}] for _ in blocks]
    for t in g:
        c=t&cm;w=t&~cm
        if not w:
            h.add(c);continue
        ix=list(bits(w))
        if len(ix)==1:ell[ix[0]].add(c);continue
        j=owner[ix[0]];p,b,a=ranges[j]
        if len(ix)!=2 or owner[ix[1]]!=j or c.bit_count()>1:raise ValueError('cross-private term')
        mon=w>>p
        if not c:qs[j][0].add(mon)
        else:qs[j][1][mon]=qs[j][1].get(mon,0)^c
    G=h.copy()
    for j,(p,b,a) in enumerate(ranges):
        if b%2 or any(v!=a for v in qs[j][1].values()):raise ValueError('not shared-control pencil')
        q0,delta=qs[j];q1=q0^set(delta)
        def subst(q):
            dual=quadratic_dual(q,b);out=set()
            for t in dual:
                x={0}
                for i in bits(t):x=multiply(x,ell[p+i]|{1<<(p+i)})
                out.symmetric_difference_update(x)
            return out
        D0=subst(q0)
        G.symmetric_difference_update(D0)
        if a:
            D1=subst(q1); G.symmetric_difference_update(multiply({1<<i for i in bits(a)},D0^D1))
        elif delta:raise ValueError('zero alpha with nonzero slice')
    if any((t&cm).bit_count()>2 for t in G):raise ValueError('nonquadratic conditional phase')
    return P,G,r,tuple((len(B),a) for B,a in blocks)


class SharedPlan:
    def __init__(self,n,f):
        if degree(f)>3 or any(t<0 or t>>n for t in f):raise ValueError('invalid cubic ANF')
        self.n=n;last=None
        for W,i,rows in recover_private(n,f):
            try:P,G,r,blocks=verify_private(n,f,W)
            except ValueError as ex:last=ex;continue
            self.cols=P;self.G=G;self.r=r;self.d=n-r;self.cm=(1<<r)-1;self.blocks=blocks
            self.pfaffians=i;self.equations=rows;return
        raise ValueError('no verified shared-control certificate: '+str(last))
    def condition(self,label):
        return xor_items(t&self.cm for t in self.G if ((t>>self.r)&label)==t>>self.r)
    def amplitude(self,y):
        if y<0 or y>>self.n:raise ValueError('bad output')
        z=sum(parity(y&c)<<i for i,c in enumerate(self.cols));q=self.condition(z>>self.r)^{1<<i for i in bits(z&self.cm)}
        return gap(q,self.r),self.r+self.d//2
    def probability(self,y):
        a,e=self.amplitude(y);return Fraction(a*a,1<<(2*e))
    def sample(self,rng=None):
        rng=rng or Random();l=rng.getrandbits(self.d);c=IQPPlan(self.r,self.condition(l)).sample(rng);z=c|(l<<self.r)
        return uniform_solution(self.cols,[z>>i&1 for i in range(self.n)],self.n,rng)


def family(r,alphas=None):
    """Overlapping controls; each private block is four-dimensional.
    I + alpha*A with A=[[0,1],[1,1]]; invertible at both alpha values.
    """
    if alphas is None:alphas=[1<<i for i in range(r)]+[3<<i for i in range(r-1)]
    f=set();p=r
    for alpha in alphas:
        a,b,c,d=[1<<(p+i) for i in range(4)]
        f.symmetric_difference_update({a|c,b|d})
        for x,y in ((a,d),(b,c),(b,d)):
            f.symmetric_difference_update({(1<<i)|x|y for i in bits(alpha)})
        p+=4
    return p,f
