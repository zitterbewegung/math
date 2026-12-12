"""Generate public matrix-module fixtures with an independent amplitude reference."""
from itertools import combinations
import json
from pathlib import Path
from random import Random
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"vendor"/"iqp_geometry"))
from large_audit import reference
from verify_geometry import family, make_forms, walsh


def fixture(r):
    forms=[(1<<i,1<<(i+1)) for i in range(r-1)]
    n,f,r,P,g=(family([(i,i+1) for i in range(r-1)],seed=77)
               if r<=4 else make_forms(r,forms,77))
    rng=Random(44+n)
    candidates=[0,*(rng.getrandbits(n) for _ in range(18))]
    oracle=[a<<(n-e) for a,e in reference(n,r,P,g,forms,candidates)]
    if n<=19:
        all_gaps=walsh(n,f)
        assert oracle==[int(all_gaps[y]) for y in candidates]
    chosen=list(dict.fromkeys([0,*(i for i,a in enumerate(oracle) if a)][:5]
                               +[i for i,a in enumerate(oracle) if a==0][:1]))
    return dict(n=n,anf=sorted(f),outputs=[candidates[i] for i in chosen],
                signed_gaps=[oracle[i] for i in chosen],check_parity_gaps=[]),(r,P,g,forms)


def negative(fixture):
    n=fixture["n"]
    rng=Random(77103+n)
    anf=set()
    for d in range(4):
        masks=[sum(1<<i for i in t) for t in combinations(range(n),d)]
        anf.update(rng.sample(masks,sum(t.bit_count()==d for t in fixture["anf"])))
    ys=fixture["outputs"]
    outputs=walsh(n,anf) if n<=19 else None
    return fixture | dict(anf=sorted(anf),signed_gaps=[int(outputs[y]) for y in ys] if outputs is not None else None)


if __name__=="__main__":
    (ROOT/"cases").mkdir(exist_ok=True)
    for r in (2,3,4,5,7,10,14,20):
        row,_=fixture(r)
        n=row["n"]
        (ROOT/"cases"/f"hidden{n}.json").write_text(json.dumps(row)+"\n")
        if n in (19,37):
            (ROOT/"cases"/f"random{n}.json").write_text(json.dumps(negative(row))+"\n")
        print(n,len(row["anf"]),flush=True)
