"""Benchmark fresh certificate discovery and replay; labels are read only for scoring."""
import argparse
from collections import Counter
import csv
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import random
import statistics
import sys
from time import perf_counter

from portfolio import ENGINE, discover, prepare, replay_bounded

FORWARD = ENGINE.parent
DEFAULT_CASES = FORWARD / 'data' / 'combined.json'


def measure(pair, seconds, limit, use_sage, local_only):
    row = discover(pair, seconds, limit=limit, use_sage=use_sage, local_only=local_only,use_extensions=False)
    cert = row['certificate']
    verified = replay_bounded(pair, cert, seconds) if cert else None
    row['fresh_replay'] = verified
    if verified and verified.get('verdict') != row['verdict']:
        raise ValueError(f'fresh replay disagreed or failed: {verified}')
    return row


def counts(rows, arm):
    certified = [r[arm] for r in rows if r[arm]['fresh_replay']]
    groups = Counter(r['verdict'] for r in certified)
    methods = Counter(r['certificate']['method'] for r in certified)
    search = [r[arm]['wall_seconds'] for r in rows]
    checked = [r['fresh_replay']['wall_seconds'] for r in certified]
    found = [r['wall_seconds'] for r in certified]
    return dict(n=len(rows), verified=len(certified), unknown=len(rows)-len(certified),
                verdicts=dict(groups), methods=dict(methods),
                discovery_total_s=sum(search), discovery_median_all_s=statistics.median(search),
                discovery_median_verified_s=statistics.median(found) if found else None,
                replay_total_s=sum(checked), replay_median_verified_s=statistics.median(checked) if checked else None)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cases', type=Path, default=DEFAULT_CASES)
    p.add_argument('--out', type=Path, required=True, help='JSONL measurements including all certificates')
    p.add_argument('--summary', type=Path, help='default: output path with .summary.json suffix')
    p.add_argument('--seconds', type=float, default=1.0)
    p.add_argument('--limit', type=int, default=1000)
    p.add_argument('--compare-local', action='store_true', help='also time the previous local solver alone on each pair')
    p.add_argument('--no-sage', action='store_true')
    p.add_argument('--extra-python-path', type=Path)
    args = p.parse_args()
    summary_path = args.summary or args.out.with_suffix('.summary.json')
    if len({f.resolve() for f in (args.cases, args.out, summary_path)}) != 3:
        p.error('input, measurements and summary must use distinct paths')
    if args.extra_python_path:
        sys.path.append(str(args.extra_python_path))
    start = perf_counter()
    has_sage = prepare(not args.no_sage)
    setup = perf_counter()-start
    cases = json.loads(args.cases.read_bytes())
    if not cases or len({r['id'] for r in cases}) != len(cases):
        p.error('provide a nonempty set of unique case IDs')
    args.out.parent.mkdir(exist_ok=True, parents=True)
    summary_path.parent.mkdir(exist_ok=True, parents=True)
    frozen = {}
    if args.cases.resolve() == DEFAULT_CASES.resolve():
        with (FORWARD / 'results' / 'paired_cases.csv').open() as f:
            frozen = {r['id']: r for r in csv.DictReader(f)}
    random.Random(61583).shuffle(cases)
    arms = ['portfolio', 'legacy'] if args.compare_local else ['portfolio']
    rows = []
    with args.out.open('w') as log:
        for index, case in enumerate(cases):
            # No identifier, reference verdict, or baseline output reaches discovery.
            row = {'id':case['id'], 'family':case.get('family'), 'expected':case['expected']}
            for arm in arms[::1 if index % 2 == 0 else -1]:
                rec = measure(case['pair'], args.seconds, args.limit, not args.no_sage, arm == 'legacy')
                if rec['verdict'] not in ('unknown', case['expected']):
                    raise ValueError(f"incorrect verdict on {case['id']} from {arm}")
                row[arm] = rec
            if frozen:
                old = frozen[case['id']]
                row['frozen_local_verified'] = bool(old['with_normal_form_replay_ms'])
                row['frozen_local_method'] = old['with_normal_form_method']
            rows.append(row)
            print(json.dumps(row, separators=(',',':')), file=log, flush=True)
            print(index+1, row['id'], row['portfolio']['verdict'], row['portfolio']['stage'], flush=True)
    packages = {'numpy':version('numpy'), 'sympy':version('sympy')}
    if has_sage:
        from sage.version import version as sage_version
        packages['sage'] = sage_version
    meta = dict(cases_sha256=hashlib.sha256(args.cases.read_bytes()).hexdigest(), python=sys.version,
                platform=platform.platform(), packages=packages, sage_enabled=has_sage,
                preparation_seconds=setup, seconds=args.seconds, legacy_iterations=args.limit,
                case_order_seed=61583, aggregate={}, families={})
    for arm in arms:
        meta['aggregate'][arm] = counts(rows, arm)
        meta['families'][arm] = {family:counts([r for r in rows if r['family']==family], arm)
                                 for family in sorted({r['family'] for r in rows}, key=str)}
    if frozen:
        meta['frozen_local_verified'] = sum(r['frozen_local_verified'] for r in rows)
        meta['new_vs_frozen_local'] = sorted(r['id'] for r in rows if
            r['portfolio']['fresh_replay'] and not r['frozen_local_verified'])
        meta['lost_vs_frozen_local'] = sorted(r['id'] for r in rows if
            not r['portfolio']['fresh_replay'] and r['frozen_local_verified'])
    meta['unknown'] = sorted(r['id'] for r in rows if not r['portfolio']['fresh_replay'])
    meta['stage_errors'] = [{'id':r['id'], 'arm':arm, **s} for r in rows for arm in arms
                            for s in r[arm]['stages'] if s['status'] == 'error']
    summary_path.write_text(json.dumps(meta, indent=2)+'\n')
    print(json.dumps(meta['aggregate'], indent=2))
    return 1 if meta['stage_errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
