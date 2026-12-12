"""Measure the previous and updated local solvers under equal wall-clock budgets."""
import argparse
from collections import Counter
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT),str(ROOT/'recovery')]
from portfolio import discover,prepare,replay_bounded
from gaps.routing import prepare_gap_stages,has_regina

FILES={'main':ROOT/'forward/data/combined.json','earlier':ROOT/'recovery/validation/cases.json',
       'fresh':ROOT/'gaps/holdout/cases.json','remaining':ROOT/'gaps/holdout/remaining/cases.json','regression':ROOT/'recovery/original85.json'}


def summarize(rows):
    result={}
    for family in ['all']+sorted({r['family'] for r in rows}):
        data=[r for r in rows if family=='all' or r['family']==family]
        result[family]={}
        for arm in sorted({r['arm'] for r in data}):
            sample=[r for r in data if r['arm']==arm]
            found=[r for r in sample if r['replay'] and r['replay']['status']=='verified']
            errors=[(r['id'],s) for r in sample for s in r['discovery']['stages'] if s['status']=='error']
            result[family][arm]=dict(cases=len(sample),certified=len(found),verdicts=dict(Counter(r['expected'] for r in found)),
                         methods=dict(Counter(r['discovery']['certificate']['method'] for r in found)),
                         seconds=sum(r['discovery']['wall_seconds'] for r in sample),
                         median_s=median(r['discovery']['wall_seconds'] for r in sample),
                         median_verified_replay_s=median(r['replay']['wall_seconds'] for r in found) if found else None,
                         unknown=[r['id'] for r in sample if r not in found],errors=errors)
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument('panel',choices=FILES);p.add_argument('--paired',action='store_true')
    p.add_argument('--extended',action='store_true',help='test the post-screen fallback stages')
    p.add_argument('--seconds',type=float,default=1)
    args=p.parse_args()
    start=perf_counter()
    prepare(False)
    covers=prepare_gap_stages()
    regina_available=has_regina() if args.extended else None
    setup=perf_counter()-start
    cases=json.loads(FILES[args.panel].read_text())
    Random(25433).shuffle(cases)
    rows=[]
    out=ROOT/'gaps/results'
    if args.extended:out=out/'extended'
    out.mkdir(exist_ok=True,parents=True)
    with (out/(args.panel+'.jsonl')).open('w') as f:
        for i,c in enumerate(cases):
            arms=['after','before'] if args.paired else ['after']
            for arm in (arms if i%2==0 else reversed(arms)):
                r=discover(c['pair'],args.seconds,use_sage=False,use_extensions=(arm=='after'),extended=args.extended)
                cert=r['certificate']
                replay=replay_bounded(c['pair'],cert,args.seconds) if cert else None
                if cert and (r['verdict']!=c['expected'] or not replay or replay.get('verdict')!=c['expected']):
                    raise ValueError((c['id'],r,replay))
                row=dict(id=c['id'],arm=arm,family=c['family'],expected=c['expected'],discovery=r,replay=replay)
                rows.append(row)
                f.write(json.dumps(row,separators=(',',':'))+'\n');f.flush()
    summary=dict(panel=args.panel,python=sys.version,platform=platform.platform(),cover_available=covers,regina_available=regina_available,
                 prep_s=setup,seconds=args.seconds,workers=2,extended=args.extended,summary=summarize(rows))
    (out/(args.panel+'.json')).write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary['summary']['all']))


if __name__=='__main__':main()
