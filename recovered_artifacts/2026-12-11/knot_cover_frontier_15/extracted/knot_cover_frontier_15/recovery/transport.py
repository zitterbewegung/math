"""Bounded conjugation before stabilization to vary the strand used for lifting."""
from itertools import product
from collections import defaultdict
from lift import validate, trace, step, writhe
from garside import normal_form


def inverse(w):
    return [-x for x in reversed(w)]


def reduce_word(w):
    a=[]
    for g in w:
        if a and a[-1]==-g:a.pop()
        else:a.append(g)
    return a


def transports(n,depth):
    yield []
    # Braids on the first n-1 strands commute with the newly added generator.
    # The last letter of the conjugator must interact with the rightmost strand.
    for k in range(1,min(n-1,depth)+1):
        for signs in product((1,-1),repeat=k):
            yield [s*j for s,j in zip(signs,range(n-k,n))]


def variants(braid,height,depth,cap):
    n,w=braid
    states=[(w,[])]
    while n<height:
        nxt={}
        for w,path in states:
            for cut in range(max(1,len(w))):
                rotated=w[cut:]+w[:cut]
                for transporter in transports(n,depth):
                    u=reduce_word(inverse(transporter)+rotated+transporter)
                    for s in (1,-1):
                        v=u+[s*n]
                        if tuple(v) not in nxt:nxt[tuple(v)]=(v,path+[[cut,transporter,s]])
                        if len(nxt)>=cap:break
                    if len(nxt)>=cap:break
                if len(nxt)>=cap:break
            if len(nxt)>=cap:break
        states=list(nxt.values())
        n+=1
    return states


def replay(pair,cert):
    validate(pair)
    if cert['method']!='transport-stabilization' or cert['verdict']!='equivalent' or cert['pair']!=pair or len(cert['lifts'])!=2:
        raise ValueError("invalid header")
    ends=[]
    for (n,w),path in zip(pair,cert['lifts']):
        for cut,c,s in path:
            if any(type(g) is not int or not 0<abs(g)<n for g in c):
                raise ValueError("invalid transporter")
            if type(cut) is not int or not 0<=cut<max(1,len(w)):raise ValueError("invalid cut")
            rotated=w[cut:]+w[:cut]
            n,w=step(n,reduce_word(inverse(c)+rotated+c),0,s)
        ends.append((n,w))
    (n,u),(m,v)=ends
    d=cert['conjugator']
    if n!=m or normal_form(n,u+d)!=normal_form(m,d+v):raise ValueError("invalid conjugation")
    return "equivalent"


def discover(pair,depth=2,cap=500,extra=1):
    validate(pair)
    from sage.groups.braid import BraidGroup
    width=max(b[0] for b in pair)
    for h in range(width,width+extra+1):
        if h==1:
            return dict(method='transport-stabilization',verdict='equivalent',pair=pair,lifts=[[],[]],conjugator=[])
        u,v=[variants(b,h,depth,cap) for b in pair]
        lookup=defaultdict(list)
        def key(w):return writhe(w),trace(h,w,101,2),trace(h,w,103,5)
        for w,p in v:lookup[key(w)].append((w,p))
        group=BraidGroup(h)
        for w,p in u:
            for x,q in lookup.get(key(w),[]):
                d=group(w).conjugating_braid(group(x))
                if d is None:continue
                cert=dict(method='transport-stabilization',verdict='equivalent',pair=pair,lifts=[p,q],
                          conjugator=[int(g) for g in d.Tietze()])
                replay(pair,cert)
                return cert
    return None
