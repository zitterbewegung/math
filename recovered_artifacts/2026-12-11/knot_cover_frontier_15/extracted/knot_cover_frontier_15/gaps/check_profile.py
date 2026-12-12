"""Recompute the chosen seven-dimensional knot fingerprints with a second counter."""
from itertools import combinations
import json
from pathlib import Path

from quandle_profile import ROOT, load_tables
from gaps.quandles.alternate import scalar_count


def main():
    path=ROOT/'gaps/results/profile.json'
    data=json.loads(path.read_text())
    names=data['minimum_subcatalog']
    tables=load_tables()
    independent={}
    for record in data['endpoints']:
        n,w=record['braid']
        vector=tuple(scalar_count(record['braid'],tables[name]) for name in names)
        if list(vector)!=[record['counts'][name] for name in names]:
            raise ValueError('independent count mismatch')
        independent[(n,tuple(w))]=vector
    files=[ROOT/'forward/data/combined.json',ROOT/'gaps/holdout/cases.json',ROOT/'gaps/holdout/remaining/cases.json']
    inputs=[r for path in files for r in json.loads(path.read_text()) if r['expected']=='inequivalent']
    for r in inputs:
        a,b=(independent[n,tuple(w)] for n,w in r['pair'])
        if a==b:raise ValueError(r['id'])
    differences=[set(r['different']) for r in data['comparisons']]
    shorter=sum(all(not s.isdisjoint(qs) for s in differences) for qs in combinations(tables,len(names)-1))
    if shorter:raise ValueError('smaller portfolio exists')
    result=dict(verified_pairs=len(inputs),endpoints=len(independent),counts=len(names)*len(independent),
                tables=names,smaller_covers=shorter)
    (ROOT/'gaps/results/profile_replay.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':main()
