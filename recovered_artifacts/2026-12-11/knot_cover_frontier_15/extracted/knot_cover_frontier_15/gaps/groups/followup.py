"""Post-holdout wider search on the unresolved fresh pair only."""
import json
from pathlib import Path
from time import perf_counter

from catalogue import catalogue
from colouring import Target, make_witness, verify

HERE = Path(__file__).resolve().parent
cases = json.loads((HERE.parent/'holdout/cases.json').read_text())
measurements = [json.loads(s) for s in (HERE/'holdout.jsonl').read_text().splitlines()]
ids = {r['id'] for r in measurements if r['family'] == 'fresh_twelve_crossing_tie' and not r['certificate']}
rows = []
for case in cases:
    if case['id'] not in ids:
        continue
    for name, spec in catalogue(['S4', 'S5', 'P7', 'S6', 'P11', 'P13', 'S7'], max_class=360):
        start = perf_counter()
        target = Target(spec)
        cert = make_witness(case['pair'], target)
        search = perf_counter() - start
        row = {'id': case['id'], 'target': name, 'search_s': search, 'certificate': cert}
        if cert:
            start = perf_counter()
            row['replay'] = verify(case['pair'], cert)
            row['replay_s'] = perf_counter() - start
        rows.append(row)
        if cert:
            break
(HERE/'followup.json').write_text(json.dumps(rows, indent=2)+'\n')
