"""Post-benchmark finite-cover check on unresolved incoming pairs."""
import argparse
import json
from pathlib import Path
from time import perf_counter
from covers import cover_homology


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cases',type=Path)
    p.add_argument('summary',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    unknown=set(json.loads(args.summary.read_text())['summary']['all']['after']['unknown'])
    with args.output.open('w') as f:
        for case in json.loads(args.cases.read_text()):
            if case['id'] not in unknown:continue
            t=perf_counter()
            cert=cover_homology.discover(case['pair'],degrees=(6,7))
            elapsed=perf_counter()-t
            t=perf_counter()
            ok=cover_homology.replay(case['pair'],cert,backend='snappea') if cert else False
            if cert and not ok:raise ValueError(case['id'])
            row=dict(id=case['id'],cert=cert,verified=ok,search_s=elapsed,
                     replay_s=perf_counter()-t if cert else None)
            print(json.dumps(row),file=f,flush=True)
            print(case['id'],cert and cert['separating_degree'],elapsed,flush=True)


if __name__=='__main__':main()
