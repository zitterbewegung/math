"""Post-hoc symmetric-group search on the two remaining census misses."""
import json
from pathlib import Path
from time import perf_counter

from catalogue import catalogue
from colouring import Target, make_witness, verify

HERE = Path(__file__).resolve().parent
rows = json.loads((HERE.parent/'holdout/remaining/cases.json').read_text())
selected = {'fresh-tie-12a_131-12a_133', 'fresh-tie-12a_606-12a_715'}
pairs = {r['id']: r['pair'] for r in rows if r['id'] in selected}
with (HERE/'census_followup.jsonl').open('w', buffering=1) as stream:
    for name, spec in catalogue(['S6', 'S7', 'P11', 'P13', 'S8'], max_class=1000):
        start = perf_counter()
        target = Target(spec)
        setup = perf_counter() - start
        for case_id, pair in list(pairs.items()):
            start = perf_counter()
            cert = make_witness(pair, target)
            row = {'id': case_id, 'target': name, 'class_size': len(target.colors),
                   'setup_s': setup, 'search_s': perf_counter()-start, 'certificate': cert}
            if cert:
                start = perf_counter()
                row['replay'] = verify(pair, cert)
                row['replay_s'] = perf_counter()-start
                del pairs[case_id]
                print(case_id, name, row['replay_s'], flush=True)
            stream.write(json.dumps(row)+'\n')
        if not pairs:
            break
