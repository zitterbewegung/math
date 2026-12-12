"""Cross-check classical signatures on mixed-sign Markov presentations."""
import argparse
import csv
import json
from pathlib import Path
from random import Random
from time import monotonic

from handedness import signature, _inertia_signature


def torus_signature(p,q):
    # Classical lattice-point formula for positive T(p,q) at -1.
    return sum(-1 if p*q < 2*(i*q+j*p) < 3*p*q else 1
               for i in range(1,p) for j in range(1,q))


def run(sage=False, catalog=None):
    from math import gcd
    start=monotonic()
    counts = {'signed_braid_presentations':0, 'sage_link_checks':0, 'sage_matrix_checks':0}
    if sage:
        from sage.all import QQ, matrix, QuadraticForm, BraidGroup
        from sage.knots.link import Link as SageLink
    for p,q in [(2,3),(2,5),(2,7),(3,4),(3,5),(4,5),(5,7),(6,7),(5,2),(1,8)]:
        assert gcd(p,q)==1
        for sign in (1,-1):
            w=[sign*i for i in range(1,p)]*q
            expected=sign*torus_signature(p,q)
            variants=[[p,w], [p+1,w+[p]], [p+1,w+[-p]]]
            if p>1:
                u=[1,-(p-1),1]; rotations=w[2:]+w[:2]
                mixed=[-g for g in reversed(u)]+rotations+u+[1,-1]
                variants.extend([[p,mixed],[p+1,mixed+[-p]]])
            for width,word in variants:
                assert signature([width,word])==expected, (width,word,expected)
                counts['signed_braid_presentations']+=1
                if sage and word:
                    seifert=SageLink(BraidGroup(width)(word)).seifert_matrix()
                    independent=int(QuadraticForm(QQ,seifert+seifert.T).signature()) if seifert.nrows() else 0
                    assert independent==expected
                    counts['sage_link_checks']+=1
    assert signature([3,[1,-2,1,-2]])==0
    for bad in [[2,[]],[2,[1,1]],[3,[1]],[2,[True]]]:
        try:
            signature(bad)
        except ValueError:
            continue
        raise AssertionError('invalid braid accepted')
    if sage:
        rng=Random(185)
        for n in range(1,10):
            for t in range(24):
                a=[[0]*n for _ in range(n)]
                for i in range(n):
                    for j in range(i,n):
                        v=rng.randrange(-6,7) if i!=j or t%2 else 0
                        a[i][j]=a[j][i]=v
                if t%3==0 and n>1:
                    for i in range(n):
                        a[i][-1]=a[-1][i]=0
                assert _inertia_signature(a)==int(QuadraticForm(QQ,matrix(QQ,a)).signature()),a
                counts['sage_matrix_checks']+=1
    if catalog:
        mismatches=[]
        all_count=0
        with catalog.open() as f:
            rows=csv.DictReader(f,delimiter='|')
            next(rows)
            for row in rows:
                if not 3<=int(row['crossing_number'])<=12:
                    continue
                w=json.loads(row['braid_notation'])
                if isinstance(w[0],list):
                    w=w[0]
                true=int(row['signature']); observed=signature([1+max(map(abs,w)), w])
                all_count+=1
                if true!=observed:
                    mismatches.append({'name':row['name'],'table':true,'computed':observed})
        counts['knotinfo_rows']=all_count
        counts['catalogue_mismatches']=mismatches
    return {**counts,'elapsed_s':monotonic()-start}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sage',action='store_true')
    p.add_argument('--catalog',type=Path)
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    r=run(args.sage,args.catalog)
    if args.out:
        args.out.write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps(r))
