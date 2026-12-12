"""Exploratory escalation on the previously missed pair, separate from holdout scoring."""
import json,sys,time
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'diagram'))
from bridge_search import search,reconnections
from bridge_check import verify
case=next(r for r in json.loads((root/'cases.json').read_text()) if r['id']=='hold-positive-9_5')
with (root/'probe_9_5.jsonl').open('w') as f:
 for width,layers in [(32,10),(64,12),(128,14)]:
    reconnections.cache_clear()
    start=time.perf_counter()
    cert=search(case['pair'],layers=layers,width=width,slack=1,growth=1)
    elapsed=time.perf_counter()-start
    start=time.perf_counter()
    if cert and not verify(case['pair'],cert):raise ValueError('replay failed')
    print(json.dumps(dict(id=case['id'],width=width,layers=layers,seconds=elapsed,cert=cert,
                          replay_s=time.perf_counter()-start if cert else None)),file=f,flush=True)
    print(width,layers,bool(cert),elapsed,flush=True)
    if cert:break
