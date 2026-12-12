"""Fixed-seed, paired timing of the accelerated algebraic and rotated-Regina routes."""
import json,sqlite3,random,time,sys,statistics
from pathlib import Path
from fast import spectrum
from extension13.census.higher import full
C=sqlite3.connect(f'file:{full.DB}?mode=ro',uri=True)
rows=C.execute('select knots.id,name,dt,data from knots join sigs on d6=sigs.id where crossings=14').fetchall()
rng=random.Random(948281)
sample=rng.sample(rows,30);results=[]
for j,(i,n,code,old) in enumerate(sample):
 d=full.decode(code)
 times={}; data={}
 for mode in (['fast','regina'] if j%2 else ['regina','fast']):
  t=time.perf_counter()
  if mode=='fast': s=spectrum(d,6)
  else:s=json.loads(full.calculate((i,code,[6]))[1][0][1])
  times[mode]=time.perf_counter()-t;data[mode]=s
 if data['regina']!=data['fast'] or data['regina']!=json.loads(old):raise ValueError(n)
 results.append(dict(name=n,**times))
path=Path(__file__).resolve().parent/'d6_benchmark.json'
report={'n':len(results),'seed':948281,'timings':results,'median':{k:statistics.median(r[k] for r in results) for k in ('fast','regina')},'total':{k:sum(r[k] for r in results) for k in ('fast','regina')}}
path.write_text(json.dumps(report,indent=2)+'\n')
print(report['median'],report['total'],flush=True)
