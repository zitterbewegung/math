"""Certified Fourier instruments. Exact, deterministic recognition of a degree<=2
matrix inverse; polynomial-time sampling for arbitrarily many interleaved rounds.
No external dependencies. Matrix rows are integers encoding binary rows.
"""
from itertools import combinations
from random import Random
from algebra import parity,bits,combine,solve,degree,evaluate,xor_items,coordinates
from fractions import Fraction
from circuits import Circuit

def ident(n): return tuple(1<<i for i in range(n))
def zero(n): return (0,)*n
def add(A,B): return tuple(a^b for a,b in zip(A,B))
def mult(A,B): return tuple(combine(B,a) for a in A)
def inv(A):
    n=len(A); a=list(A); b=list(ident(n))
    for j in range(n):
        i=next((i for i in range(j,n) if a[i]>>j&1),None)
        if i is None: raise ValueError('singular matrix')
        a[j],a[i]=a[i],a[j]; b[j],b[i]=b[i],b[j]
        for i in range(n):
            if i!=j and a[i]>>j&1: a[i]^=a[j]; b[i]^=b[j]
    return tuple(b)
def bilinear(v,A,u): return sum(parity(A[i]&u) for i in bits(v))&1

def subsets(k,d):
    for j in range(d+1):
        for c in combinations(range(k),j): yield sum(1<<i for i in c)

def pencil(M,c):
    out=M[0]
    for i in bits(c): out=add(out,M[i+1])
    return out

def eval_inverse(B,c,n):
    out=zero(n)
    # Only degree <=2 submasks, rather than enumerating all submasks.
    if 0 in B: out=B[0]
    for i in bits(c):
        if 1<<i in B: out=add(out,B[1<<i])
    for i,j in combinations(bits(c),2):
        t=(1<<i)|(1<<j)
        if t in B: out=add(out,B[t])
    return out

def discover_inverse(M):
    """Return sparse ANF of M(c)^-1, or reject. Fast common-image shortcut;
    otherwise interpolate and verify the degree-two inverse on weight <=3.
    """
    n=len(M[0]); k=len(M)-1; I=ident(n); Z=zero(n)
    if any(len(A)!=n or any(x<0 or x>>n for x in A) for A in M): raise ValueError('invalid matrices')
    B0=inv(M[0]); N=[mult(B0,A) for A in M[1:]]
    # N_i N_j=0 iff the span of all image columns is annihilated by every N_i.
    piv={}
    for A in N:
        for j in range(n):
            v=sum(((row>>j)&1)<<i for i,row in enumerate(A))
            while v and v.bit_length()-1 in piv: v^=piv[v.bit_length()-1]
            if v: piv[v.bit_length()-1]=v
    if all(not parity(row&v) for A in N for row in A for v in piv.values()):
        B={0:B0}
        B.update({1<<i:mult(A,B0) for i,A in enumerate(N) if A!=Z})
        return B,'common-image'
    # Matrix multiplication in the Boolean polynomial ring has degree <=3.
    for d in (1,2):
        B={0:B0}
        for c in subsets(k,d):
            if not c: continue
            value=add(inv(pencil(M,c)),eval_inverse(B,c,n))
            if value!=Z: B[c]=value
        if all(mult(pencil(M,c),eval_inverse(B,c,n))==I for c in subsets(k,d+1)):
            return B,'interpolation-'+str(d)
    raise ValueError('no everywhere-invertible quadratic inverse')

def polynomial_pencil(P,c,n):
    out=zero(n)
    for t,A in P.items():
        if t&c==t: out=add(out,A)
    return out

def discover_polynomial_inverse(P,k,n):
    """Arbitrary-degree explicit sparse ANF matrix; invert on weight<=2, then
    multiply polynomials symbolically. No exponential dependence on degree.
    """
    I=ident(n); Z=zero(n); B={}
    for c in subsets(k,2):
        value=add(inv(polynomial_pencil(P,c,n)),eval_inverse(B,c,n))
        if value!=Z: B[c]=value
    product={}
    for a,A in P.items():
        for b,C in B.items():
            t=a|b; D=add(product.get(t,Z),mult(A,C))
            if D==Z: product.pop(t,None)
            else: product[t]=D
    if product!={0:I}: raise ValueError('no everywhere-invertible quadratic inverse')
    return B,'sparse-polynomial-identity'

class FourierBlock:
    """Live controls 0..k-1, fresh private wires k..k+2m-1. Input is ANF.
    Private bipartition is inferred from the phase interaction graph. No supplied M or inverse.
    """
    def __init__(self,k,private,f):
        if k<0 or private<2 or private%2 or any(t<0 or t>>(k+private) for t in f): raise ValueError('invalid block')
        self.k=k; self.private=private; self.f=f.copy(); self.h=set(); adj=[set() for _ in range(private)]
        interactions=[]; cmask=(1<<k)-1
        for t in f:
            controls=t&cmask; p=t>>k
            if not p:
                if degree({controls})>2: raise ValueError('non-Clifford control phase')
                self.h.add(controls); continue
            if p.bit_count()!=2: raise ValueError('unsupported private interaction')
            i,j=bits(p); adj[i].add(j); adj[j].add(i); interactions.append((i,j,controls))
        colors={}
        for i in range(private):
            if i in colors: continue
            colors[i]=0; stack=[i]
            while stack:
                j=stack.pop()
                for l in adj[j]:
                    if l not in colors: colors[l]=1-colors[j]; stack.append(l)
                    elif colors[l]==colors[j]: raise ValueError('private graph not bipartite')
        self.a=[i for i in range(private) if colors[i]==0]; self.b=[i for i in range(private) if colors[i]==1]
        m=private//2
        if len(self.a)!=m or len(self.b)!=m: raise ValueError('unbalanced private bipartition')
        ai={a:i for i,a in enumerate(self.a)}; bi={b:i for i,b in enumerate(self.b)}
        P={}
        for i,j,c in interactions:
            if colors[i]: i,j=j,i
            if c not in P: P[c]=[0]*m
            P[c][ai[i]]^=1<<bi[j]
        P={t:tuple(A) for t,A in P.items()}; self.P=P
        if all(t.bit_count()<=1 for t in P):
            self.M=(P.get(0,zero(m)),)+tuple(P.get(1<<i,zero(m)) for i in range(k))
            self.B,self.method=discover_inverse(self.M)
        else:
            self.M=None; self.B,self.method=discover_polynomial_inverse(P,k,m)
    def condition(self,outcome):
        if outcome<0 or outcome>>self.private: raise ValueError('invalid outcome')
        u=sum((outcome>>j&1)<<i for i,j in enumerate(self.a))
        v=sum((outcome>>j&1)<<i for i,j in enumerate(self.b))
        return self.h.symmetric_difference({t for t,A in self.B.items() if bilinear(v,A,u)})
    def gates(self,outcome):
        return [({1:'Z',2:'CZ'}[t.bit_count()],*bits(t)) for t in self.condition(outcome) if t]

class Tableau:
    """Pure stabilizer state, generators i^p X^x Z^z. Clifford sampling.
    Supports real gates plus S and Sdg. Only Z measurements are needed.
    """
    def __init__(self,n): self.n=n; self.rows=[(0,1<<i,0) for i in range(n)]
    @staticmethod
    def product(a,b):
        x,z,p=a; X,Z,P=b
        return x^X,z^Z,(p+P+2*parity(z&X))%4
    def gate(self,g):
        name,*q=g; a=1<<q[0]
        if name=='CZ':
            self.gate(('H',q[1])); self.gate(('CNOT',*q)); self.gate(('H',q[1])); return
        out=[]
        for x,z,p in self.rows:
            if name=='H':
                if bool(x&a)!=bool(z&a): x^=a; z^=a
                elif x&a: p+=2
            elif name in ('S','Sdg'):
                if x&a: z^=a; p+=(1 if name=='S' else -1)
            elif name=='Z': p+=2*bool(x&a)
            elif name=='X': p+=2*bool(z&a)
            elif name=='CNOT':
                b=1<<q[1]
                if x&a: x^=b
                if z&b: z^=a
            else: raise ValueError('not Clifford: '+name)
            out.append((x,z,p%4))
        self.rows=out
    def measure(self,i,rng):
        bit=1<<i
        j=next((j for j,r in enumerate(self.rows) if r[0]&bit),None)
        if j is not None:
            p=self.rows[j]; v=rng.getrandbits(1)
            self.rows=[self.product(r,p) if j!=l and r[0]&bit else r for l,r in enumerate(self.rows)]
            self.rows[j]=(0,bit,2*v); return v
        # Z_i commutes with all n generators, hence it is in the stabilizer group up to sign.
        piv={}
        for r in self.rows:
            w=r[0]|(r[1]<<self.n); p=r
            while w and w.bit_length()-1 in piv:
                a,b=piv[w.bit_length()-1]; w^=a; p=self.product(p,b)
            if w: piv[w.bit_length()-1]=(w,p)
        w=bit<<self.n; p=(0,0,0)
        while w:
            a,b=piv[w.bit_length()-1]; w^=a; p=self.product(p,b)
        assert p[:2]==(0,bit) and p[2]%2==0
        return p[2]//2

    def support(self):
        """Computational-basis distribution: uniform on an affine subspace."""
        piv={}; zrows=[]; rhs=[]
        for r in self.rows:
            while r[0] and r[0].bit_length()-1 in piv:
                r=self.product(r,piv[r[0].bit_length()-1])
            if r[0]: piv[r[0].bit_length()-1]=r
            else:
                assert r[2]%2==0
                zrows.append(r[1]); rhs.append(r[2]//2)
        offset,basis=solve(zrows,rhs,self.n)
        return offset,basis

class PauliFramePlan:
    """Cache the complete fixed Clifford backbone for affine inverse blocks.
    Conditional Z corrections are propagated to output bit flips. The final
    support is a cached affine coset, so no tableau gates run per shot.
    """
    def __init__(self,k,ops):
        tab=Tableau(k); flat=[]; blocks=[]
        for op in ops:
            if isinstance(op,FourierBlock):
                if degree(op.B)>1: raise ValueError('not an affine inverse')
                for t in op.h:
                    if t:
                        g=({1:'Z',2:'CZ'}[t.bit_count()],*bits(t)); tab.gate(g); flat.append(g)
                blocks.append(op); flat.append(('BLOCK',len(blocks)-1))
            else: tab.gate(op); flat.append(op)
        self.offset,self.basis=tab.support(); self.blocks=blocks; self.shifts=[None]*len(blocks)
        # Only X components of suffix images are needed for computational readout.
        X=[1<<i for i in range(k)]; Z=[0]*k
        for name,*q in reversed(flat):
            a=q[0]
            if name=='BLOCK': self.shifts[a]=tuple(Z)
            elif name=='H': X[a],Z[a]=Z[a],X[a]
            elif name in ('S','Sdg'): X[a]^=Z[a]
            elif name=='CNOT':
                b=q[1]; X[a]^=X[b]; Z[b]^=Z[a]
            elif name=='CZ':
                b=q[1]; X[a]^=Z[b]; X[b]^=Z[a]
            elif name not in ('X','Z'): raise ValueError('unsupported Clifford')
    def shift(self,labels):
        shift=0
        for block,label,images in zip(self.blocks,labels,self.shifts):
            u=sum((label>>j&1)<<i for i,j in enumerate(block.a))
            v=sum((label>>j&1)<<i for i,j in enumerate(block.b))
            for t,A in block.B.items():
                if t and bilinear(v,A,u): shift ^= images[t.bit_length()-1]
        return shift
    def sample(self,rng):
        labels=tuple(rng.getrandbits(b.private) for b in self.blocks)
        y=self.offset^combine(self.basis,rng.getrandbits(len(self.basis)))^self.shift(labels)
        return y,labels

class InstrumentCircuit:
    def __init__(self,k,operations):
        self.k=k; self.operations=tuple(operations)
        if any(isinstance(op,FourierBlock) and op.k!=k for op in self.operations): raise ValueError('control count mismatch')
        self.frame=PauliFramePlan(k,self.operations) if all(not isinstance(op,FourierBlock) or degree(op.B)<=1 for op in self.operations) else None
    def sample(self,rng=None):
        rng=rng or Random()
        if self.frame is not None: return self.frame.sample(rng)
        tab=Tableau(self.k); labels=[]
        for op in self.operations:
            if isinstance(op,FourierBlock):
                w=rng.getrandbits(op.private); labels.append(w)
                for g in op.gates(w): tab.gate(g)
            else: tab.gate(op)
        y=sum(tab.measure(i,rng)<<i for i in range(self.k))
        return y,tuple(labels)
    def probability(self,y,labels):
        blocks=[b for b in self.operations if isinstance(b,FourierBlock)]
        if y<0 or y>>self.k or len(labels)!=len(blocks) or any(w<0 or w>>b.private for w,b in zip(labels,blocks)):
            raise ValueError('invalid output or private labels')
        if self.frame is not None:
            offset=self.frame.offset^self.frame.shift(labels); basis=self.frame.basis
        else:
            tab=Tableau(self.k); j=0
            for op in self.operations:
                if isinstance(op,FourierBlock):
                    for g in op.gates(labels[j]): tab.gate(g)
                    j+=1
                else: tab.gate(op)
            offset,basis=tab.support()
        try: coordinates(basis,y^offset)
        except ValueError: return Fraction(0)
        return Fraction(1,1<<(sum(b.private for b in blocks)+len(basis)))
    def amplitude(self,y,labels):
        """Exact amplitude as (integer, exponent h) meaning integer/sqrt(2**h).
        Real Clifford gates only. Includes global sign and all private outputs.
        """
        gates=[]; offset=0; j=0; sign=0
        for op in self.operations:
            if isinstance(op,FourierBlock):
                if j>=len(labels): raise ValueError('missing labels')
                w=labels[j]; j+=1; offset+=op.private
                sign^=int(0 in op.condition(w)); gates.extend(op.gates(w))
            else: gates.append(op)
        if j!=len(labels): raise ValueError('extra labels')
        a,h=Circuit(self.k,gates).amplitude(y)
        return (-a if sign else a),h+offset
    def expanded(self):
        """Independent full circuit (fresh private ancillas retained untouched after final H)."""
        gates=[]; n=self.k
        for op in self.operations:
            if not isinstance(op,FourierBlock): gates.append(op); continue
            gates.extend(('H',n+j) for j in range(op.private))
            for t in op.f:
                if t==0: continue # global phase; probability unaffected
                q=[i if i<self.k else n+i-self.k for i in bits(t)]
                gates.append(({1:'Z',2:'CZ',3:'CCZ'}.get(len(q),'MCZ'),*q))
            gates.extend(('H',n+j) for j in range(op.private)); n+=op.private
        return n,gates
