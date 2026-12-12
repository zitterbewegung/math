"""Evaluate a catalog of finite-quandle knot invariants, or fit a small subcatalog on the benchmark."""
import argparse
from itertools import combinations
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from gaps.quandles.colorings import validate,count_colors
from gaps.covers.cover_homology import normalize

Q=ROOT/'gaps/quandles'
def load_tables():
    inputs=[Q/'tables.json',Q/'retrospective/tables.json']
    merged={}
    for path in inputs:
        for name,columns in json.loads(path.read_text()).items():
            if name in merged:raise ValueError('duplicate table name')
            merged[name]=validate(columns)
    return merged


def covering_subcatalog(ids, sets):
    """Lexicographic first among minimum-cardinality subsets of these particular tables."""
    goal=(1<<len(ids))-1
    names=sorted(sets)
    for k in range(1,len(names)+1):
        for group in combinations(names,k):
            covered=0
            for name in group:covered |= sets[name]
            if covered==goal:return list(group)
    return None


def survey(tables,output):
    files=[ROOT/'forward/data/combined.json',ROOT/'gaps/holdout/cases.json',ROOT/'gaps/holdout/remaining/cases.json']
    selected=[r for file in files for r in json.loads(file.read_text()) if r['expected']=='inequivalent']
    keys=sorted({(n,tuple(w)) for r in selected for n,w in r['pair']})
    profiles={}
    for n,w in keys:
        profiles[n,w]={name:count_colors([n,list(w)],t) for name,t in tables.items()}
    sets={name:0 for name in tables}
    pair_results=[]
    for i,r in enumerate(selected):
        a,b=[profiles[n,tuple(w)] for n,w in r['pair']]
        diffs=[name for name in tables if a[name]!=b[name]]
        for name in diffs:sets[name]|=1<<i
        pair_results.append(dict(id=r['id'],different=diffs))
    subset=covering_subcatalog([r['id'] for r in selected], sets)
    document=dict(pairs=len(selected), distinct_braids=len(keys),catalog_size=len(tables),
                  minimum_subcatalog=subset,full_catalog_hits=sum(bool(r['different']) for r in pair_results),
                  endpoints=[dict(braid=[n,list(w)],counts=profiles[n,w]) for n,w in keys],
                  comparisons=pair_results)
    output.write_text(json.dumps(document,separators=(',',':'))+'\n')
    print(json.dumps({k:v for k,v in document.items() if k not in ('endpoints','comparisons')}))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    choice=p.add_mutually_exclusive_group(required=True)
    choice.add_argument('--pair',type=Path)
    choice.add_argument('--braid',type=Path,help='evaluate the vector on one knot closure')
    choice.add_argument('--survey',type=Path,help='write full endpoint counts and panel analysis')
    p.add_argument('--small',action='store_true',help='use the subset stored in results/profile.json')
    args=p.parse_args()
    tables=load_tables()
    if args.survey:
        survey(tables,args.survey)
    else:
        if args.braid:
            braid=json.loads(args.braid.read_text())
            normalize([braid,braid])
        else:
            pair=normalize(json.loads(args.pair.read_text()))
        if args.small:
            keep=json.loads((ROOT/'gaps/results/profile.json').read_text())['minimum_subcatalog']
            tables={name:tables[name] for name in keep}
        if args.braid:
            print(json.dumps({name:count_colors(braid,t) for name,t in tables.items()}))
            return
        values={name:[count_colors(b,t) for b in pair] for name,t in tables.items()}
        print(json.dumps(dict(verdict='inequivalent' if any(a!=b for a,b in values.values()) else 'unknown',
                              counts=values)))


if __name__=='__main__':main()
