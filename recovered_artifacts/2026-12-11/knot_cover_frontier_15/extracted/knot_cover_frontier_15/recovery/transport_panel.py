import json,time
from pathlib import Path
import sage.all
from transport import discover,replay
root=Path(__file__).resolve().parent
with (root/'transport.jsonl').open('w') as f:
 for c in json.load(open(root.parent/'forward/data/combined.json')):
    t=time.perf_counter()
    cert=discover(c['pair'])
    elapsed=time.perf_counter()-t
    t=time.perf_counter()
    v=replay(c['pair'],cert) if cert else None
    if v and v!=c['expected']:raise ValueError(c['id'])
    print(json.dumps(dict(id=c['id'],cert=cert,search_s=elapsed,replay_s=time.perf_counter()-t if v else None)),file=f,flush=True)
    if c['expected']=='equivalent':print(c['id'],v,round(elapsed,3),flush=True)
