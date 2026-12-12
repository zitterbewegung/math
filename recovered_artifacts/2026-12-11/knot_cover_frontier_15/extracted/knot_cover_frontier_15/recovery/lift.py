"""Find a common stabilized braid conjugacy class. Replay uses only Python."""
from collections import defaultdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT/'forward'/'engine'))
from garside import normal_form


def validate(pair):
    if not isinstance(pair,list) or len(pair)!=2:
        raise ValueError("expected two braids")
    for braid in pair:
        if not isinstance(braid,list) or len(braid)!=2:
            raise ValueError("invalid braid")
        n,w=braid
        if type(n) is not int or n<1 or not isinstance(w,list) or any(type(g) is not int or not 0<abs(g)<n for g in w):
            raise ValueError("invalid generator or strand count")
        perm=list(range(n))
        for g in w:
            k=abs(g)-1
            perm[k],perm[k+1]=perm[k+1],perm[k]
        seen=set()
        k=0
        while k not in seen:
            seen.add(k)
            k=perm[k]
        if len(seen)!=n:
            raise ValueError("both closures must be knots")


def writhe(w):
    return sum(1 if x>0 else -1 for x in w)


def trace(n,w,mod=101,t=2):
    """Trace of the unreduced Burau representation at t modulo a prime."""
    m=[[int(i==j) for j in range(n)] for i in range(n)]
    inv=pow(t,-1,mod)
    for g in w:
        i=abs(g)-1
        a,b=m[i:i+2]
        if g>0:
            m[i],m[i+1]=[(x*(1-t)+y*t)%mod for x,y in zip(a,b)],a
        else:
            m[i],m[i+1]=b,[(x*inv+y*(1-inv))%mod for x,y in zip(a,b)]
    return sum(r[i] for i,r in enumerate(m))%mod


def step(n,w,cut,sign):
    if type(cut) is not int or not 0<=cut<max(1,len(w)) or type(sign) is not int or sign not in (-1,1):
        raise ValueError("invalid rotation or stabilization")
    return n+1,w[cut:]+w[:cut]+[sign*n]


def lifts(braid,height,cap):
    n,word=braid
    current=[(word,[])]
    while n<height:
        children={}
        for w,path in current:
            for cut in range(max(1,len(w))):
                for s in (1,-1):
                    _,v=step(n,w,cut,s)
                    k=tuple(v)
                    if k not in children:
                        children[k]=(v,path+[[cut,s]])
                    if len(children)>=cap:
                        break
                if len(children)>=cap:
                    break
            if len(children)>=cap:
                break
        current=list(children.values())
        n+=1
    return current


def replay(pair,cert):
    validate(pair)
    if cert.get("method")!="common-stabilization" or cert.get("pair")!=pair or cert.get("verdict")!="equivalent":
        raise ValueError("invalid certificate header")
    paths=cert["lifts"]
    if not isinstance(paths,list) or len(paths)!=2:
        raise ValueError("invalid paths")
    ends=[]
    for (n,w),path in zip(pair,paths):
        for cut,sign in path:
            n,w=step(n,w,cut,sign)
        ends.append((n,w))
    (n,u),(m,v)=ends
    d=cert["conjugator"]
    if not isinstance(d,list) or n!=m or normal_form(n,u+d)!=normal_form(n,d+v):
        raise ValueError("conjugator does not join the stabilized braids")
    return "equivalent"


def discover(pair, extra=1, cap=600, max_tests=256):
    validate(pair)
    from sage.groups.braid import BraidGroup
    stats={"conjugacy_calls":0,"levels":[]}
    if pair[0]==pair[1]:
        cert=dict(method="common-stabilization",pair=pair,lifts=[[],[]],conjugator=[],verdict="equivalent")
        return cert,stats
    for h in range(max(b[0] for b in pair),max(b[0] for b in pair)+extra+1):
        if h<2:continue
        sides=[lifts(b,h,cap) for b in pair]
        lookup=defaultdict(list)
        stats['levels'].append([h,len(sides[0]),len(sides[1])])
        # Both traces and writhe are constant on each conjugacy class.
        def signature(w):return writhe(w),trace(h,w),trace(h,w,103,5)
        for v,path in sides[1]:
            lookup[signature(v)].append((v,path))
        group=BraidGroup(h)
        for u,path in sides[0]:
            for v,other in lookup.get(signature(u),()):
                if stats["conjugacy_calls"]>=max_tests:return None,stats
                stats["conjugacy_calls"]+=1
                d=group(u).conjugating_braid(group(v))
                if d is None:continue
                cert=dict(method="common-stabilization",pair=pair,lifts=[path,other],
                          conjugator=[int(i) for i in d.Tietze()],verdict="equivalent")
                replay(pair,cert)
                return cert,stats
    return None,stats
