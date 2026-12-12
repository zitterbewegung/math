"""Combine the independent two/three/four-meridian cardinality replays."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
GROUPS=HERE.parent/'census/higher/ties_d6_through15.json'


def main():
    first=[json.loads(l) for l in (HERE/'results.jsonl').read_text().splitlines()]
    fourth=[json.loads(l) for l in (HERE/'four.jsonl').read_text().splitlines()]
    accounts={r['name']:r for r in first}
    for r in fourth:
        if accounts[r['name']]['status'] not in ('over-budget','timeout'):
            raise ValueError('unexpected repeated endpoint')
        accounts[r['name']]=r
    groups=json.loads(GROUPS.read_text())
    requested={n for group in groups for n in group}
    if set(accounts)!=requested or any(r['status']!='match' or r['count']!=r['checkpoint'] for r in accounts.values()):
        raise ValueError('incomplete independent count audit')
    pairs=[]
    for group in groups:
        for a,b in combinations(group,2):
            left=accounts[a]['count'];right=accounts[b]['count']
            pairs.append({'names':[a,b],'counts':[left,right],'different':left!=right})
    result={'knots':len(accounts),'pairs':len(pairs),'verified_count_differences':sum(p['different'] for p in pairs),
            'equal_count_pairs':[p for p in pairs if not p['different']],
            'meridian_seed_counts':dict(Counter(r['seeds'] for r in first)),
            'sum_endpoint_enumeration_seconds':sum(r['seconds'] for r in first+fourth),
            'records':pairs}
    (HERE/'summary.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(result['knots'],result['pairs'],result['verified_count_differences'])


if __name__=='__main__':
    main()
