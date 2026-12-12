"""Summarize completed attempts in the optional native audit without running any jobs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
def main():
    ledger=HERE/'through15_native_d7.jsonl'
    groups=json.loads((HERE.parent/'census/higher/ties_d6_through15.json').read_bytes())
    names=sorted({name for group in groups for name in group})
    results=[json.loads(line) for line in ledger.read_bytes().splitlines()]
    verified={r['name'] for r in results if r['status']=='verified'}
    attempted={r['name'] for r in results}
    timedout={r['name'] for r in results if r['status']=='timeout'}
    summary={'degree':7,'cohort_names':len(names),'cohort_groups':len(groups),
             'verified':len(verified),'unverified':sorted(set(names)-verified),
             'mismatches':sum(r['status']=='mismatch' for r in results),
             'distinct_names_attempted':len(attempted),
             'never_attempted':sorted(set(names)-attempted),
             'timeouts_without_later_agreement':sorted(timedout-verified),
             'attempts_by_method':{m:dict(Counter(r['status'] for r in results if r['method']==m))
                                   for m in sorted({r['method'] for r in results})},
             'statuses':dict(Counter(r['status'] for r in results)),
             'verified_by_method':dict(Counter(r['method'] for r in results if r['status']=='verified')),
             'stopping_condition':'Optional retries stopped once every terminal pair already had independent distinguishing evidence. Only attempts with a completed ledger record are included.',
             'workers':5,'initial_timeout_s':12,'ledger_sha256':sha256(ledger.read_bytes()).hexdigest()}
    (HERE/'through15_native_d7.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary['verified'],len(summary['unverified']),len(summary['never_attempted']),summary['mismatches'])
if __name__=='__main__':main()
