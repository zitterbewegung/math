import argparse,json
from decide import decide, verify, read
from certify import validate,evaluate
from bracket_certify import evaluate as bracket
from search import default_tables
from simplify import normalize
from torus import swap_certificate
from artin import artin_proof
from explore import ProjectiveGroup,explore,record

def attempt(fn,*args):
    try:return fn(*args)
    except ValueError as e:
        if str(e)!="equal values: inconclusive":raise

def solve(pair,limit,closure_stage=None):
    for b in pair: validate(b)
    a,b=map(normalize,pair)
    if a[-1]==b[-1]:
        return evaluate(pair,"moves",path=a+(b[-2::-1] if len(b)>1 else []))
    cert=swap_certificate(pair)
    if cert:return cert
    if closure_stage is not None:
        cert=closure_stage(pair,[a,b])
        if cert:return cert
    cert=artin_proof(pair)
    if cert:return cert
    for table in default_tables().values():
        if sum(len(table)**n*(n+len(w)) for n,w in pair)<=100000:
            cert=attempt(evaluate,pair,"quandle",table)
            if cert:return cert
    cert=attempt(evaluate,pair,"alexander")
    if cert:return cert
    if max(len(w) for n,w in pair)<=15:
        cert=attempt(bracket,pair,"skein")
        if cert:return cert
    return explore(pair) or decide(pair,limit)

def replay(pair,cert):
    for b in pair:validate(b)
    if cert['method']=='projective-class':
        group=ProjectiveGroup(cert['prime'])
        g=tuple(cert['representative'])
        if g not in group.elements: raise ValueError("invalid representative")
        expected=record(pair,group,group.orbit(g))
    elif cert['method']=='artin-action':
        expected=artin_proof(pair)
    elif cert['method']=='skein':
        expected=bracket(pair,'skein')
    else:return verify(pair,cert)
    if json.dumps(expected,sort_keys=True)!=json.dumps(cert,sort_keys=True):
        raise ValueError("certificate mismatch")
    return cert['verdict']

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('pair')
    p.add_argument('--verify')
    p.add_argument('--limit',type=int,default=1000)
    args=p.parse_args()
    pair=read(args.pair)
    if args.verify:print(replay(pair,read(args.verify)))
    else:
        cert=solve(pair,args.limit)
        if cert:replay(pair,cert)
        print(json.dumps(cert or {'status':'inconclusive'},indent=2))
