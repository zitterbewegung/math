"""Run the exact meridional monodromy crosscheck against completed census cells."""
from pathlib import Path
from time import perf_counter
from collections import Counter
import sqlite3,json,sys
from fast import spectrum, plan, equations_from_dt, ROOT
from extension13.census.higher import full

def main():
    name_file=Path(sys.argv[1]); d=int(sys.argv[2]); output=Path(sys.argv[3])
    names=sorted({n for g in json.loads(name_file.read_bytes()) for n in g})
    c=sqlite3.connect(f'file:{full.DB}?mode=ro',uri=True)
    with output.open('w', buffering=1) as f:
        for name in names:
            dt,old=c.execute(f'select dt,data from knots left join sigs on knots.d{d}=sigs.id where name=?',(name,)).fetchone()
            dt=full.decode(dt)
            t=perf_counter();s=spectrum(dt,d);t=perf_counter()-t
            result={'name':name,'degree':d,'seconds':t,'spectrum':s,'known_match':None if old is None else s==json.loads(old)}
            f.write(json.dumps(result,separators=(',',':'))+'\n')
            if result['known_match'] is False:raise RuntimeError(name)

if __name__=='__main__':main()
