"""Compare degree-eight meridional spectra against independent native Regina subgroup enumeration."""
import json,sqlite3,sys,time
import regina
from pathlib import Path
from fast import spectrum
from extension13.census.higher import full
c=sqlite3.connect(f'file:{full.DB}?mode=ro',uri=True)
rows=[]
for name in ['3_1', '14a_10704', '13a_1461']:
 i,code=c.execute('select id,dt from knots where name=?',(name,)).fetchone()
 dt=full.decode(code);start=time.perf_counter()
 s=spectrum(dt,8); t=time.perf_counter()
 native=full.spectrum(regina.Link.fromDT(dt).group(),8); e=time.perf_counter()
 if s!=native:raise ValueError(name)
 rows.append({'name':name,'degree':8,'spectrum':s,'meridional_s':t-start,'regina_s':e-t})
 p=Path(__file__).resolve().parent/'degree8_smoke.json'
 p.write_text(json.dumps(rows,separators=(',',':'))+'\n')
 print(name,len(s),t-start,e-t,flush=True)
