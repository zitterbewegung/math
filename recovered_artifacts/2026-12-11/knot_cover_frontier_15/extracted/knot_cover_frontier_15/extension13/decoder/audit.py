"""Run code-level checks of prime-degree cover orders and the promised torus decoder."""
import json
from math import gcd, prod
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))
from extension13.decoder.torus_decode import cyclic_order, decode, wirtinger
from gaps.covers.raw_replay import abelianization


def full_lift_check(braid, d):
    n, rels = wirtinger(braid)
    inc = tuple((i+1)%d for i in range(d))
    words = [[s*(x+1),y+1,-s*(x+1),-(z+1)] for x,y,z,s in rels]
    factors = abelianization([inc]*n,words,d)
    rank = factors.count(0)
    predicted = prod(x for x in factors if x) if rank==1 else 0
    assert predicted == cyclic_order(n,rels,d)
    return predicted


def main():
    rng=Random(510019)
    checked=[]
    for a in range(2,8):
        for b in range(a+1,14):
            if gcd(a,b)!=1 or (a-1)*b>90:
                continue
            positive=list(range(1,a))*b
            for sign in [-1,1]:
                word=[x*sign for x in positive]
                i=rng.randrange(len(word))
                conjugator=rng.randrange(1,a)
                braid=[a+1,[conjugator]+word[i:]+word[:i]+[-conjugator, (-1 if b%2 else 1)*a]]
                found=decode(braid)
                assert found['parameters']==[a,b] and (found['handedness']=='positive')==(sign==1)
                checked.append(dict(braid=braid, parameters=[a,b], sign=sign, found=found))
    index=json.loads((ROOT/'no_poly_table/index.json').read_text())
    named={row['name']:row['braid'] for row in index['rows']}
    checks=[]
    for name in ['3_1','4_1','5_1','6_2','7_4','8_19','9_1','11n_42','12n_430']:
        braid=named[name]
        for d in (2,3,4,5):
            checks.append([name,d,full_lift_check(braid,d)])
    for b in [[1,[]],[2,[-1]],[3,[1,2]],[3,[-1,2,-2,2]]]:
        assert decode(b)['status']=='unknot_under_promise'
    counterexample=decode(named['11n_42'])
    assert counterexample['status']=='unknot_under_promise'
    doc=dict(signed_torus_tests=len(checked), integer_lift_comparisons=len(checks),
             unknot_tests=4, nonpromised_Kinoshita_Terasaka=counterexample, runs=checked,
             independently_built_smith_comparisons=checks)
    (HERE/'audit.json').write_text(json.dumps(doc,separators=(',',':'))+'\n')
    print({k:v for k,v in doc.items() if k not in ['runs','independently_built_smith_comparisons']})

if __name__=='__main__':
    main()
