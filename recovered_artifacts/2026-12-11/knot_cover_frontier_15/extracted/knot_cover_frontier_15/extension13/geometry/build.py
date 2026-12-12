"""Extract literal independent Vogel inputs for the three unresolved names."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
source = json.loads((ROOT/'no_poly_table/vogel_results.json').read_text())
refs = {r['name']:r['braid'] for r in json.loads((ROOT/'no_poly_table/index.json').read_text())['rows']}
misses = source['source_crosswalk']['corrected_twelve_names']['names_without_expected_match']
records = []
for row in source['rows']:
    name = row['name']
    if name not in misses:
        continue
    for variant in row['variants']:
        records.append({'id':name+'.'+variant['handedness'], 'name':name,
                        'handedness':variant['handedness'], 'pair':[variant['query'],refs[name]]})
if {r['name'] for r in records} != set(misses) or len(records) != 2*len(misses):
    raise ValueError('missing signed variants')
(HERE/'cases.json').write_text(json.dumps(records,indent=2)+'\n')
