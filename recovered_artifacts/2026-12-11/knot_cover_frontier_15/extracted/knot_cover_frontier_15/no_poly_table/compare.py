"""Compare two oriented braid knots using moves, integer colour counts and cover homology.

CLI examples from the project root:
  python -m no_poly_table.compare --example --save-certificate /tmp/checked.json
  python -m no_poly_table.compare --example --verify /tmp/checked.json
  python -m no_poly_table.compare pair.json --seconds 1
  python -m no_poly_table.compare --panel forward/data/combined.json --out rerun.json
"""
import argparse
from collections import Counter
from importlib.util import find_spec
import json
import multiprocessing as mp
from multiprocessing.connection import wait
from pathlib import Path
from statistics import median
import sys
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from gaps import quandle_stage
from gaps.covers.cover_homology import normalize
from gaps.groups.solver import target
from gaps.quandles.alternate import scalar_count
from gaps.quandles.colorings import count_colors
from no_poly_table import proof


NAMES = ('S5-(4,1)', 'S5-(3,2)', 'S6-(3,2,1)')
EXAMPLE = [[1, []], [2, [1, 1, 1]]]


def _group_count(pair, index, counter):
    group = target(index)
    table = group.pos.T, group.neg.T
    totals = [counter(braid, table) for braid in pair]
    if totals[0] == totals[1]:
        return None
    return {'method':'group-color-count', 'verdict':'inequivalent', 'pair':pair,
            'target':NAMES[index], 'class_size':len(group.colors), 'values':totals}


def _cover_backend():
    return 'regina' if find_spec('regina') is not None else 'permutations'


def _positive(pair):
    for stage in ('words', 'narrow', 'broad'):
        cert = proof._search(pair, stage)
        if cert is not None:
            return {'stage':stage, 'certificate':cert}
    return None


def _negative(pair):
    for index in range(len(NAMES)):
        cert = _group_count(pair, index, count_colors)
        if cert is not None:
            return {'stage':'group-count', 'certificate':cert}
    cert = quandle_stage.discover(pair)
    if cert is not None:
        return {'stage':'quandle', 'certificate':cert}
    from gaps.covers import raw_replay
    witness = raw_replay.discover(pair, degrees=(2,3,4,5,6), backend=_cover_backend())
    if witness is not None:
        cert = {'method':'cover-homology', 'verdict':'inequivalent', 'pair':pair, 'witness':witness}
        return {'stage':'cover', 'certificate':cert}
    return None


def _same(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def _verify(pair, cert):
    if not isinstance(cert, dict) or not _same(pair, cert.get('pair')):
        raise ValueError('certificate belongs to another input pair')
    method = cert.get('method')
    if method in ('diagram-bridge','closed-braid-word-paths'):
        return proof._verify(pair, cert)
    if cert.get('verdict') != 'inequivalent':
        raise ValueError('incorrect negative verdict')
    if method == 'group-color-count' and cert.get('target') in NAMES:
        expected = _group_count(pair, NAMES.index(cert['target']), scalar_count)
        if expected is not None and _same(cert, expected):
            return 'inequivalent'
    if method == 'catalog-quandle':
        return quandle_stage.replay(pair, cert)
    if method == 'cover-homology' and set(cert) == {'method','verdict','pair','witness'}:
        from gaps.covers import raw_replay
        if raw_replay.replay(pair, cert['witness'], backend=_cover_backend()):
            return 'inequivalent'
    raise ValueError('invalid certificate or unsupported method')


def _check_before(pair, cert, end):
    result = proof._run(_verify, end, pair, cert)
    if result.get('result') in ('equivalent','inequivalent') and monotonic() < end:
        return {'verdict':result['result'], 'status':'verified'}
    return {'verdict':'unknown', 'status':'invalid' if result['status']=='error' else 'timeout',
            **({'reason':result['reason']} if 'reason' in result else {})}


def replay(pair, cert, seconds=1.0):
    start = monotonic()
    end = proof._deadline(start, seconds)
    row = _check_before(normalize(pair), cert, end)
    return {**row, 'wall_seconds':monotonic()-start}


def compare(pair, seconds=1.0):
    """Race direct proof searches, accepting only after a fresh bounded replay."""
    start = monotonic()
    end = proof._deadline(start, seconds)
    pair = normalize(pair)
    ctx = mp.get_context('fork')
    jobs = {}
    row = {'verdict':'unknown', 'status':'exhausted', 'certificate':None, 'stage':None,
           'replay_seconds':0.0, 'attempts':[]}
    try:
        for name, work in [('moves',_positive), ('algebra',_negative)]:
            if monotonic() >= end:
                break
            reader, writer = ctx.Pipe(duplex=False)
            process = ctx.Process(target=proof._worker, args=(writer, work, (pair,)))
            process.start()
            writer.close()
            jobs[reader] = name, process
        search_end = start + 0.90*seconds
        pending = set(jobs)
        while pending and monotonic() < search_end:
            ready = wait(sorted(pending, key=lambda chan:chan.fileno()), max(0, search_end-monotonic()))
            for reader in ready:
                pending.remove(reader)
                try:
                    message = json.loads(reader.recv_bytes())
                except EOFError:
                    message = {'status':'error', 'reason':'worker exited before returning a result'}
                answer = message.get('result')
                row['attempts'].append({'lane':jobs[reader][0], 'status':'found' if answer else
                                        ('exhausted' if message['status']=='complete' else message['status']),
                                        **({'reason':message['reason']} if 'reason' in message else {})})
                if answer is None or monotonic() >= search_end:
                    continue
                replay_start = monotonic()
                checked = _check_before(pair, answer['certificate'], end)
                row['replay_seconds'] += monotonic()-replay_start
                if checked['status'] == 'verified':
                    row.update(checked, **answer)
                    break
                row['attempts'].append({'lane':'replay', **checked})
            if row['status'] == 'verified':
                break
        if row['status'] != 'verified' and monotonic() >= search_end:
            row['status'] = 'timeout'
    finally:
        for reader, (_, process) in jobs.items():
            if process.is_alive():
                process.kill()
            process.join()
            process.close()
            reader.close()
    row['wall_seconds'] = monotonic()-start
    return row


def run_panel(path, seconds):
    rows = []
    for case in json.loads(path.read_text()):
        result = compare(case['pair'], seconds)
        if result['verdict'] not in ('unknown',case['expected']):
            raise AssertionError(case['id'])
        rows.append({'id':case['id'], 'expected':case['expected'], **result})
    summary = {'cases':len(rows), 'per_pair_budget_s':seconds,
               'verdicts':dict(Counter(r['verdict'] for r in rows)),
               'stages':dict(Counter(r['stage'] or 'unknown' for r in rows)),
               'wall_total_s':sum(r['wall_seconds'] for r in rows),
               'wall_median_s':median(r['wall_seconds'] for r in rows)}
    return {'summary':summary, 'rows':rows}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    inputs = p.add_mutually_exclusive_group(required=True)
    inputs.add_argument('pair', type=Path, nargs='?')
    inputs.add_argument('--example', action='store_true')
    inputs.add_argument('--panel', type=Path)
    p.add_argument('--verify', type=Path, help='check a saved raw certificate')
    p.add_argument('--save-certificate', type=Path)
    p.add_argument('--seconds', type=float, default=1.0)
    p.add_argument('--out', type=Path, help='write full results as compact JSON')
    args = p.parse_args()
    if args.panel:
        if args.verify or args.save_certificate:
            p.error('certificate arguments require a single input pair')
        result = run_panel(args.panel, args.seconds)
    else:
        pair = EXAMPLE if args.example else json.loads(args.pair.read_text())
        result = replay(pair,json.loads(args.verify.read_text()),args.seconds) if args.verify else compare(pair,args.seconds)
        if args.save_certificate and result.get('certificate') is not None:
            args.save_certificate.write_text(json.dumps(result['certificate'],indent=2)+'\n')
    if args.out:
        args.out.write_text(json.dumps(result,separators=(',',':'))+'\n')
        print(json.dumps(result.get('summary',{'status':result.get('status')})))
    else:
        print(json.dumps(result))
