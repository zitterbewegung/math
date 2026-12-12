"""Independently re-enumerate each final through-15 degree-seven spectrum in Regina."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
from itertools import permutations
import sqlite3
import subprocess
import sys
from time import perf_counter

HERE=Path(__file__).resolve().parent
HIGH=HERE.parent/'census'/'higher'
sys.path.insert(0,str(HIGH))
import full


def rotated(dt,k):
    """Rotate the signed DT traversal by k visits, exchanging odd/even sign if k is odd."""
    n=len(dt); result=[0]*n
    for i,x in enumerate(dt):
        a=1+(2*i-k)%(2*n)
        b=1+(abs(x)-1-k)%(2*n)
        sign=1 if x>0 else -1
        if a%2:
            result[(a-1)//2]=sign*b
        else:
            result[(b-1)//2]=-sign*a
    return result


def predicted(group):
    # A relation contained in a partial generator tuple can reject many
    # assignments before later generators are chosen.  Prefer presentations
    # that admit an early sequence of such closed partial relations.
    rank=group.countGenerators()
    supports=[]
    for rel in group.relations():
        indices={term.generator for term in rel.terms()}
        supports.append(sum(1<<i for i in indices))
    best=rank
    for order in permutations(range(rank)):
        mask=0
        peak=0
        for j,x in enumerate(order,1):
            peak=max(peak,j-sum(mask&s==s for s in supports))
            mask|=1<<x
        best=min(best,peak)
    return best,rank,group.relatorLength()


def researcher(code,method):
    import regina
    dt=full.decode(code)
    options=[]
    seen=set()
    def add(group):
        # Different ordering of the same relator strings can change the
        # native enumeration time, so retain presentations in their given order.
        key=(group.countGenerators(),tuple(str(r) for r in group.relations()))
        if key not in seen:
            options.append(group);seen.add(key)
    even_shifts=(0,2,4,8,14)
    if method=='even':
        for k in even_shifts:add(regina.Link.fromDT(rotated(dt,k)).group())
    elif method=='tri':
        for k in range(0,2*len(dt),2):
            add(regina.Link.fromDT(rotated(dt,k)).complement().group())
    elif method=='alternate':
        for sign in (1,-1):
            for k in range(1,2*len(dt),2):
                add(regina.Link.fromDT([sign*x for x in rotated(dt,k)]).group())
    else:raise ValueError(method)
    g=(min(options,key=lambda group:(group.countGenerators(),group.relatorLength()))
       if method=='even' else min(options,key=predicted))
    return {'rank':g.countGenerators(),'relator_length':g.relatorLength(),'presentations':len(options),'spectrum':full.spectrum(g,7)}


def attempt(row,method,limit):
    name,code,reference=row
    t=perf_counter()
    try:
        p=subprocess.run([sys.executable,str(Path(__file__).resolve()),'one',code,method],
                         capture_output=True,text=True,timeout=limit)
    except subprocess.TimeoutExpired:
        return {'name':name,'method':method,'timeout_s':limit,'seconds':perf_counter()-t,'status':'timeout'}
    if p.returncode:
        return {'name':name,'method':method,'seconds':perf_counter()-t,'status':'error','detail':p.stderr[-600:]}
    result=json.loads(p.stdout)
    ok=result['spectrum']==reference
    return {'name':name,'method':method,'seconds':perf_counter()-t,'status':'verified' if ok else 'mismatch',**result}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workers',type=int,default=5)
    p.add_argument('--seconds',type=float,default=15)
    p.add_argument('--output',type=Path,default=HERE/'through15_native_d7.jsonl')
    p.add_argument('--summary',type=Path,default=HERE/'through15_native_d7.json')
    args=p.parse_args()
    cohorts=json.loads((HIGH/'ties_d6_through15.json').read_bytes())
    names=sorted({n for g in cohorts for n in g})
    con=sqlite3.connect(f'file:{full.DB}?mode=ro',uri=True)
    rows={}
    for n in names:
        code,known=con.execute('select dt,data from knots join sigs on d7=sigs.id where name=?',(n,)).fetchone()
        rows[n]=(n,code,json.loads(known))
    con.close()
    answers=[]; seen=set();verified=set()
    if args.output.exists():
        for line in args.output.read_text().splitlines():
            r=json.loads(line);answers.append(r);seen.add((r['name'],r['method']))
            if r['status']=='verified':verified.add(r['name'])
    with args.output.open('a',buffering=1) as out:
        for method,limit in [('even',args.seconds),('alternate',2*args.seconds),('tri',3*args.seconds)]:
            work=[r for n,r in rows.items() if n not in verified and (n,method) not in seen]
            if not work:continue
            print(method,'checking',len(work),'rows',flush=True)
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                jobs=[pool.submit(attempt,r,method,limit) for r in work]
                for job in as_completed(jobs):
                    r=job.result();answers.append(r);out.write(json.dumps(r,separators=(',',':'))+'\n')
                    if r['status']=='verified':verified.add(r['name'])
                    if r['status']=='mismatch':raise RuntimeError(r['name'])
                    if len(answers)%30==0: print('attempts',len(answers),'verified',len(verified),flush=True)
            print(method,'cumulative agreements',len(verified),flush=True)
    report={'degree':7,'cohort_names':len(names),'cohort_groups':len(cohorts),'verified':len(verified),
            'unverified':sorted(set(names)-verified),'statuses':dict(Counter(r['status'] for r in answers)),
            'verified_by_method':dict(Counter(r['method'] for r in answers if r['status']=='verified')),
            'workers':args.workers,'initial_timeout_s':args.seconds}
    args.summary.write_text(json.dumps(report,indent=2)+'\n');print(report,flush=True)

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='one':
        print(json.dumps(researcher(sys.argv[2],sys.argv[3]),separators=(',',':')))
    else:main()
