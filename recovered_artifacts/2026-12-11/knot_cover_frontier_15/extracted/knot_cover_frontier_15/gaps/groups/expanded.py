"""Fixed three-target run and separately reported post-hoc three-target extension."""
import json
from pathlib import Path
from time import perf_counter

from catalogue import perm
from colouring import Target, make_witness, verify
from evaluate import run

HERE = Path(__file__).resolve().parent
cases = json.loads((HERE.parent/'holdout/remaining/cases.json').read_text())
run(cases, HERE/'remaining_fixed.jsonl')
remaining = [json.loads(s) for s in (HERE/'remaining_fixed.jsonl').read_text().splitlines()]
holdout = [json.loads(s) for s in (HERE/'holdout.jsonl').read_text().splitlines()]
earlier_cases = json.loads((HERE.parent/'holdout/cases.json').read_text())
ids = {r['id'] for r in [*remaining,*holdout] if r['family'].endswith('tie') and not r['certificate']}
# Remaining selection may use a different family label. Every entry is a tie.
ids.update(r['id'] for r in remaining if not r['certificate'])
residual = {r['id']:r['pair'] for r in [*earlier_cases,*cases] if r['id'] in ids}
extension = [(7, [[0,1,2], [3,4], [5,6]]), (6, [[0,1,2,3], [4,5]]),
             (7, [[0,1,2], [3,4,5]])]
with (HERE/'remaining_expanded.jsonl').open('w', buffering=1) as stream:
    for n, cycles in extension:
        start = perf_counter()
        spec = {'generators':[list(perm(n, (0,1))), list(perm(n, tuple(range(n))))],
                'meridian':list(perm(n, *cycles))}
        target = Target(spec)
        setup = perf_counter()-start
        for case_id, pair in list(residual.items()):
            start = perf_counter()
            cert = make_witness(pair, target)
            row = {'id':case_id, 'degree':n, 'cycles':cycles, 'class_size':len(target.colors),
                   'shared_target_setup_s':setup, 'search_s':perf_counter()-start, 'certificate':cert}
            if cert:
                start = perf_counter()
                row['replay'] = verify(pair, cert)
                row['replay_s'] = perf_counter()-start
                del residual[case_id]
            stream.write(json.dumps(row)+'\n')
print('Exact ties', len(cases)+20, 'fixed verified', len(cases)+20-len(ids),
      'expanded verified', len(cases)+20-len(residual), 'survivors', sorted(residual))
