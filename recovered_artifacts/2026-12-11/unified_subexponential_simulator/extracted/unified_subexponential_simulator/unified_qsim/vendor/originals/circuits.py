"""Global exact path-sum lowering for real H/X/Z/CNOT/CZ/CCZ circuits.
Amplitude is returned as (integer numerator, Hadamard count), meaning
numerator / sqrt(2**count). Probabilities are exact Fractions.
"""
from fractions import Fraction
from random import Random
from algebra import *

class Circuit:
    def __init__(self,n,gates,global_sign=0):
        self.n=n; self.gates=tuple(gates)
        if n<0: raise ValueError('negative wire count')
        arity={'H':1,'X':1,'Z':1,'CNOT':2,'CZ':2,'CCZ':3}
        for name,*q in self.gates:
            if name not in arity or len(q)!=arity[name] or len(set(q))!=len(q) or any(i<0 or i>=n for i in q): raise ValueError('invalid or unsupported gate '+name)
        self.h,self.f,self.wires=self.lower()
        if global_sign: self.f.symmetric_difference_update({0})
    def lower(self):
        h=0; f=set(); w=[set() for _ in range(self.n)]
        for gate,*q in self.gates:
            if gate=='H':
                i,=q; new={1<<h}; h+=1
                f.symmetric_difference_update(multiply(w[i],new)); w[i]=new
            elif gate=='X': w[q[0]].symmetric_difference_update({0})
            elif gate=='CNOT': w[q[1]].symmetric_difference_update(w[q[0]])
            elif gate in ('Z','CZ','CCZ'):
                p={0}
                for i in q: p=multiply(p,w[i])
                f.symmetric_difference_update(p)
            else: raise ValueError('unsupported gate '+gate)
        return h,f,w
    @staticmethod
    def wire_equation(w):
        return sum(t for t in w if t),int(0 in w)
    def amplitude(self,y,stats=None):
        if y<0 or y>>self.n: raise ValueError("invalid output")
        rows=[]; rhs=[]
        for i,w in enumerate(self.wires):
            a,b=self.wire_equation(w); rows.append(a); rhs.append(b^(y>>i&1))
        sol=solve(rows,rhs,self.h)
        if sol is None: return 0,self.h
        v,K=sol
        return gap(restrict(self.f,self.h,v,K),len(K),stats),self.h
    def probability(self,prefix=(),stats=None):
        """Probability of prefix in wire order, summing all other outcomes."""
        if len(prefix)>self.n or any(b not in (0,1) for b in prefix): raise ValueError('bad prefix')
        h=self.h; f=xor_items(list(self.f)+[t<<h for t in self.f]); rows=[]; rhs=[]
        for i,w in enumerate(self.wires):
            a,b=self.wire_equation(w)
            if i<len(prefix):
                rows.extend([a,a<<h]); rhs.extend([prefix[i]^b,prefix[i]^b])
            else:
                rows.append(a|(a<<h)); rhs.append(0)
        sol=solve(rows,rhs,2*h)
        if sol is None: return Fraction(0)
        v,K=sol
        return Fraction(gap(restrict(f,2*h,v,K),len(K),stats),1<<h)
    def sample(self,rng=None):
        rng=rng or Random(); p=Fraction(1); prefix=[]
        for _ in range(self.n):
            z=self.probability(prefix+[0]); ratio=z/p
            if not 0<=ratio<=1: raise ArithmeticError('bad conditional probability')
            bit=int(rng.randrange(ratio.denominator)>=ratio.numerator)
            prefix.append(bit); p=(p-z if bit else z)
        return sum(b<<i for i,b in enumerate(prefix))

def iqp(n,f):
    g=[('H',i) for i in range(n)]
    for t in f:
        if not t: continue # global sign ignored by circuit factory
        g.append(({1:'Z',2:'CZ',3:'CCZ'}[t.bit_count()],*bits(t)))
    g.extend(('H',i) for i in range(n))
    return Circuit(n,g,global_sign=int(0 in f))
