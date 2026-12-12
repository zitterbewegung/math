"""Positive-only oriented knot comparison by signed diagram moves (POSIX fork).

confirm(pair, seconds) searches and verifies within one shared wall budget.
replay(pair, certificate, seconds) checks an existing proof in a fresh worker.
This module has no imports from the general knot solver or invariant engines.
"""
import json
import math
import multiprocessing as mp
from pathlib import Path
import sys
from time import monotonic

# When used from the packaged project, both diagram modules live together.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DIAGRAM = ROOT / 'recovery' / 'diagram'
if str(DIAGRAM) not in sys.path:
    sys.path.insert(0, str(DIAGRAM))
from bridge_check import braid_diagram, verify as verify_bridge
from bridge_search import search as search_bridge
from recovery.markov.replay_words import verify as verify_words
from recovery.markov.word_search import discover as search_words


def _validate(pair):
    if type(pair) is not list or len(pair) != 2:
        raise ValueError('expected a pair of braids')
    for braid in pair:
        if type(braid) is not list or len(braid) != 2 or type(braid[1]) is not list:
            raise ValueError('expected [strand count, list of signed generators]')
    # The diagram constructor checks generator type/range and knot components.


def _search(pair, stage):
    _validate(pair)
    if stage == 'words':
        for braid in pair:
            braid_diagram(braid)
        return search_words(pair, max_expansions=32, seconds=1.0)
    if stage == 'narrow':
        witness = search_bridge(pair, layers=12, width=4, slack=0, growth=0)
    elif stage == 'broad':
        witness = search_bridge(pair, layers=6, width=16, slack=1, growth=1)
    else:
        raise ValueError('unknown diagram search')
    if witness is None:
        return None
    return {'pair':pair, 'method':'diagram-bridge', 'verdict':'equivalent', 'witness':witness}


def _verify(pair, certificate):
    _validate(pair)
    if type(certificate) is not dict or certificate.get('verdict') != 'equivalent':
        raise ValueError('expected a positive certificate')
    if json.dumps(certificate['pair'], allow_nan=False) != json.dumps(pair, allow_nan=False):
        raise ValueError('certificate belongs to another input pair')
    if certificate.get('method') == 'closed-braid-word-paths':
        if set(certificate) != {'method','verdict','pair','paths','meeting_point'}:
            raise ValueError('malformed braid-word certificate')
        meeting = certificate['meeting_point']
        _validate([meeting, meeting])
        if type(meeting[0]) is not int or any(type(g) is not int for g in meeting[1]):
            raise ValueError('malformed meeting braid')
        for braid in pair:
            braid_diagram(braid)
        return verify_words(pair, certificate)
    if certificate.get('method') != 'diagram-bridge' or set(certificate) != {'method','verdict','pair','witness'}:
        raise ValueError('unrecognized positive certificate')
    witness = certificate['witness']
    if type(witness) is not dict or set(witness) != {'cuts','intermediate'}:
        raise ValueError('malformed bridge witness')
    if verify_bridge(pair, witness) is not True:
        raise ValueError('bridge checker rejected certificate')
    return 'equivalent'


def _worker(sender, action, args):
    try:
        result = action(*args)
        response = {'status': 'complete', 'result': result}
    except Exception as err:
        response = {'status': 'error', 'reason': f'{type(err).__name__}: {err}'}
    try:
        # Cross the process boundary using the same JSON representation as a saved proof.
        sender.send_bytes(json.dumps(response, allow_nan=False).encode())
    finally:
        sender.close()


def _run(action, deadline, *args):
    if monotonic() >= deadline:
        return {'status':'timeout'}
    ctx = mp.get_context('fork')
    receiver, sender = ctx.Pipe(duplex=False)
    worker = ctx.Process(target=_worker, args=(sender, action, args))
    try:
        worker.start()
        sender.close()
        if not receiver.poll(max(0, deadline-monotonic())):
            return {'status':'timeout'}
        response = json.loads(receiver.recv_bytes())
        if monotonic() >= deadline:
            return {'status':'timeout'}
        return response
    except EOFError:
        return {'status':'error', 'reason':'worker exited without a result'}
    finally:
        sender.close()
        receiver.close()
        if worker.pid is not None:
            if worker.is_alive():
                worker.kill()
            worker.join()
            worker.close()


def _deadline(start, seconds):
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds <= 0:
        raise ValueError('seconds must be positive and finite')
    return start + seconds


def _checked(pair, certificate, deadline):
    res = _run(_verify, deadline, pair, certificate)
    if res.get('result') == 'equivalent' and res['status'] == 'complete' and monotonic() < deadline:
        return {'status':'verified', 'verdict':'equivalent'}
    if res['status'] == 'complete':
        res = {'status':'timeout' if monotonic() >= deadline else 'invalid'}
    elif res['status'] == 'error':
        res['status'] = 'invalid'
    return {'verdict':'unknown', **res}


def replay(pair, certificate, seconds=1.0):
    start = monotonic()
    row = _checked(pair, certificate, _deadline(start, seconds))
    return {**row, 'wall_seconds':monotonic()-start}


def confirm(pair, seconds=1.0):
    """Return equivalent only upon exact fresh replay of a discovered certificate."""
    start = monotonic()
    deadline = _deadline(start, seconds)
    row = {'verdict':'unknown', 'certificate':None, 'stage':None, 'status':'exhausted',
           'search_seconds':0.0, 'replay_seconds':0.0, 'attempts':[]}
    # Bound each search independently. Preserve time for a fresh replay.
    timed_out = False
    for stage, fraction in [('words',0.10), ('narrow',0.40), ('broad',0.90)]:
        stage_start = monotonic()
        result = _run(_search, min(deadline, start + seconds*fraction), pair, stage)
        row['search_seconds'] += monotonic()-stage_start
        status = result['status']
        candidate = result.get('result')
        row['attempts'].append({'stage':stage, 'status':('found' if candidate else 'exhausted')
                                if status == 'complete' else status})
        if status == 'error':
            row.update(status='error', reason=result['reason'])
            break
        timed_out |= status == 'timeout'
        if candidate is None:
            continue
        replay_start = monotonic()
        checked = _checked(pair, candidate, deadline)
        row.update(checked, stage=stage, replay_seconds=monotonic()-replay_start)
        if checked['status'] == 'verified':
            row['certificate'] = candidate
        break
    else:
        if timed_out:
            row['status'] = 'timeout'
    row['wall_seconds'] = monotonic()-start
    return row
