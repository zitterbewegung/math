"""Independent paired check for a fixed sample of 15-crossing degree-five collisions."""
from collections import defaultdict
import json
from pathlib import Path
from random import Random
import sqlite3
from statistics import median
from time import perf_counter

from fast import spectrum
from extension13.census.higher import full

def run():
    con=sqlite3.connect(f'file:{full.DB}?mode=ro',uri=True)
    groups=defaultdict(list)
    for i,name,cross,code,d2,d3,d4,d5 in con.execute('select id,name,crossings,dt,d2,d3,d4,d5 from knots where d5 is not null order by id'):
        groups[(d2,d3,d4,d5)].append((i,name,cross,code))
    eligible=sorted(row for group in groups.values() if len(group)>1 for row in group if row[2]==15)
    seed=150608
    sample=Random(seed).sample(eligible,50)
    records=[]
    for j,(i,name,cross,code) in enumerate(sample):
        dt=full.decode(code)
        result={}
        times={}
        for method in (('native','meridional') if j%2==0 else ('meridional','native')):
            t=perf_counter()
            if method=='native':
                # Call the rotated-regina implementation regardless of caller env.
                import os
                os.environ.pop('COVER_FAST_SIX',None)
                s=json.loads(full.calculate((i,code,[6]))[1][0][1])
            else:
                s=spectrum(dt,6)
            result[method]=s
            times[method]=perf_counter()-t
        if result['native']!=result['meridional']:raise ValueError(name)
        records.append({'name':name,'spectrum':result['native'],'seconds':times})
    report={'sample_seed':seed,'eligible':len(eligible),'samples':len(records),'all_match':True,
            'median_seconds':{m:median(x['seconds'][m] for x in records) for m in times},
            'total_seconds':{m:sum(x['seconds'][m] for x in records) for m in times},'records':records}
    (Path(__file__).resolve().parent/'degree6_15audit.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    print(report['samples'],report['median_seconds'],report['total_seconds'],flush=True)

if __name__=='__main__':run()
