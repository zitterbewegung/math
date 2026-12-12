"""Independent literal-DT-to-triangulation audit on a deterministic stratified sample."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
from time import perf_counter
from full import DB, HERE, pack, decode


def probe(code,degree,alternate=False):
    import snappy
    from spherogram.codecs import DTcodec
    # Decode with the published planar embedding bits, then build the exterior
    # combinatorially and enumerate actual connected covers of the triangulation.
    if list(DTcodec(code).code[0]) != decode(code):
        raise ValueError("HT numerical decoding disagrees")
    knot=DTcodec(code).link()
    pd=knot.PD_code()
    exterior=snappy.Link(pd).exterior(with_hyperbolic_structure=False)
    if alternate:
        def cost(ex):
            group=ex.fundamental_group()
            return group.num_generators(),sum(len(r) for r in group.relators())
        best=exterior
        for _ in range(12):
            candidate=exterior.copy()
            candidate.randomize()
            if cost(candidate)<cost(best):best=candidate
        exterior=best
    covers=exterior.covers(degree,method="low_index",cover_type="all")
    factors=Counter(tuple(int(v) for v in cover.homology().elementary_divisors()) for cover in covers)
    return [[list(v),num] for v,num in sorted(factors.items())]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cross',type=int,choices=(14,15),required=True)
    p.add_argument('--per-stratum',type=int,default=6)
    p.add_argument('--max-degree',type=int,choices=range(3,7),default=6)
    p.add_argument('--timeout',type=int,default=30)
    a=p.parse_args();con=sqlite3.connect(f'file:{DB}?mode=ro',uri=True)
    checks=[]
    for degree in range(3,a.max_degree+1):
        for series in 'an':
            eligible=con.execute(f'select name,dt,data from knots join sigs on knots.d{degree}=sigs.id where name glob ?', (f'{a.cross}{series}_*',)).fetchall()
            if not eligible:raise ValueError('no available records')
            def priority(x):
                return sha256(f"cover-validation-v1|{degree}|{x[0]}".encode()).digest()
            for name,code,data in sorted(eligible,key=priority)[:a.per_stratum]:
                start=perf_counter()
                attempts=[]
                for args in ([],["alternate"]):
                    proc=subprocess.Popen([sys.executable,__file__,'one',code,str(degree),*args],
                        stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True,text=True)
                    try:
                        txt,err=proc.communicate(timeout=a.timeout)
                        if proc.returncode:raise ValueError((name,err))
                        value=json.loads(txt);status='match' if value==json.loads(data) else 'mismatch'
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid,signal.SIGKILL);proc.communicate();value=None;status='timeout'
                    attempts.append(status)
                    if status!='timeout':break
                checks.append({'name':name,'degree':degree,'status':status,'attempts':attempts,
                               'spectrum':value,'seconds':perf_counter()-start})
                if status=='mismatch':raise ValueError(checks[-1])
    report={'selection':'six smallest SHA-256 values for cover-validation-v1|d|name per crossing and alternating/nonalternating stratum at each d, among fully evaluated rows', 'crossing':a.cross,'degrees':list(range(3,a.max_degree+1)),
            'per_stratum':a.per_stratum,'enumerator':'literal DT + embedding bits -> Spherogram PD -> SnapPy triangulation, low_index, integral homology','totals':dict(Counter(r['status'] for r in checks)),'records':checks}
    (HERE/f'sample_replay_{a.cross}.json').write_text(pack(report)+'\n')
    print(report['totals'],flush=True)


if __name__=='__main__':
    if len(sys.argv)>2 and sys.argv[1]=='one':
        print(pack(probe(sys.argv[2],int(sys.argv[3]),len(sys.argv)>4)))
    else: main()
