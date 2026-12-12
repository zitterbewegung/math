import sys,json,time,argparse
from pathlib import Path
import sage.all
from lift import ROOT,discover,replay
p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--all',action='store_true');p.add_argument('--extra',type=int,default=1);p.add_argument('--cap',type=int,default=600)
a=p.parse_args()
with open(a.out,'w') as f:
 for c in json.load(open(ROOT/'forward/data/combined.json')):
    if not a.all and c['expected']!='equivalent': continue
    t=time.perf_counter()
    cert,stats=discover(c['pair'],a.extra,a.cap)
    s=time.perf_counter()-t
    t=time.perf_counter()
    v=replay(c['pair'],cert) if cert else None
    row=dict(id=c['id'],cert=cert,search_s=s,replay_s=time.perf_counter()-t if cert else None,stats=stats)
    if cert and v!=c['expected']:raise ValueError(c['id'])
    print(json.dumps(row),file=f,flush=True)
    print(c['id'],v,round(s,3),flush=True)
