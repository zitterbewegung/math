from itertools import product

def red(w):
    s=[]
    for x in w:
        if s and s[-1]==-x: s.pop()
        else: s.append(x)
    return tuple(s)
def inv(w): return tuple(-x for x in reversed(w))
def conj(g,w): return red(g+w+inv(g))
def coord(q):
    n=len(q)//2
    return q[:n],q[n]
def syll(w):
    return sum(i==0 or abs(x)!=abs(w[i-1]) for i,x in enumerate(w))
def dist(s,t):
    if s==t:return 0
    u,a=coord(s);v,b=coord(t)
    w=list(red(inv(u)+v))
    while w and abs(w[0])==a:w.pop(0)
    while w and abs(w[-1])==b:w.pop()
    return 1+syll(w)
def tau(w):
    w=list(red(w))
    while len(w)>1 and w[0]==-w[-1]:w=w[1:-1]
    return len(w)
def bridge(s,t):
    u,a=coord(s);v,b=coord(t);w=list(red(inv(u)+v))
    while w and abs(w[0])==a:w.pop(0)
    while w and abs(w[-1])==b:w.pop()
    return len(w)
words={red(w) for n in range(4) for w in product((-3,-2,-1,1,2,3),repeat=n)}
qs=sorted({conj(w,(a,)) for w in words for a in (1,2,3)})
count=0
for s,t in product(qs,repeat=2):
    assert tau(inv(s)+t)==(0 if s==t else 2+2*bridge(s,t))
    for k in (-2,-1,1,2):
        r=conj((inv(t) if k>0 else t)*abs(k),s)
        assert (r==s)==(s==t)
        assert dist(s,r)==2*dist(s,t)
        count+=1
assert dist((1,),(3,))==1
assert dist(conj((-2,),(1,)),(3,))==2
print(f'{len(qs)} elements; {len(qs)**2} translation-length checks; {count} orbit checks; partial conjugation passed')
