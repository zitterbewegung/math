"""Find and replay certificates for two oriented classical knot closures (POSIX fork)."""
import argparse
from collections import deque
from functools import lru_cache
import json
import math
import multiprocessing as mp
from multiprocessing.connection import wait
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent / 'forward' / 'engine'
sys.path[:0] = [str(HERE), str(ENGINE), str(HERE / 'diagram'), str(HERE.parent)]

from lift import validate


@lru_cache(maxsize=2)
def prepare(use_sage=True):
    """Load the shared dependencies before forking. No benchmark pairs are used."""
    import knot_solver
    import bridge_check
    import bridge_search
    from markov import replay_words, word_search
    if not use_sage:
        return False
    try:
        from sage.all import BraidGroup
        # Warm Sage's group and conjugacy bindings using a fixed generator.
        generator = BraidGroup(3).gens()[0]
        generator.conjugating_braid(generator)
    except (ImportError, OSError):
        return False
    return True


def replay(pair, cert):
    """Replay a JSON certificate on this exact pair. Any invalid proof raises."""
    validate(pair)
    if not isinstance(cert, dict):
        raise ValueError('expected a JSON certificate object')
    if json.dumps(cert.get('pair')) != json.dumps(pair):
        raise ValueError('certificate was issued for a different pair')
    method = cert.get('method')
    if method == 'cover-homology':
        from gaps.routing import check_cover as verify_cover
        if verify_cover(pair,cert['witness']) is not True:
            raise ValueError('cover homology certificate failed')
        verdict='inequivalent'
    elif method == 'catalog-quandle':
        from gaps.quandle_stage import replay as check
        verdict=check(pair,cert)
    elif method == 'finite-group-longitude':
        from gaps.groups.solver import verify
        verdict=verify(pair,cert)
    elif method == 'diagram-bridge':
        from bridge_check import verify
        if verify(pair, cert['witness']) is not True:
            raise ValueError('bridge checker rejected certificate')
        verdict = 'equivalent'
    elif method == 'closed-braid-word-paths':
        from markov.replay_words import verify
        verdict = verify(pair, cert)
    elif method == 'four-braid-exchange':
        from exchange.exchange_moves import replay as check
        verdict = check(pair, cert)
    elif method == 'common-stabilization':
        from lift import replay as check
        verdict = check(pair, cert)
    elif method == 'transport-stabilization':
        from transport import replay as check
        verdict = check(pair, cert)
    else:
        import knot_solver
        verdict = knot_solver.replay(pair, cert)
    if verdict not in ('equivalent', 'inequivalent') or verdict != cert.get('verdict'):
        raise ValueError('certificate verdict differs from the replay')
    return verdict


def _candidate(stage, pair, limit, seconds):
    if stage == 'meridian':
        from gaps.groups.solver import discover
        return discover(pair)
    if stage == 'catalog-quandle':
        from gaps.quandle_stage import discover
        return discover(pair)
    if stage == 'covers-six':
        from gaps.routing import cover_proof
        return cover_proof(pair,degrees=(6,))
    if stage == 'covers':
        from gaps.routing import cover_proof
        return cover_proof(pair)
    if stage == 'bridge-shortest':
        from gaps.routing import narrow_bridge
        return narrow_bridge(pair)
    if stage == 'legacy':
        import knot_solver
        return knot_solver.solve(pair, limit)
    if stage == 'lift':
        from lift import discover
        cert, _ = discover(pair, extra=1, cap=600, max_tests=256)
        return cert
    if stage == 'diagram':
        from bridge_search import search
        witness = search(pair)
        if witness is not None:
            return dict(method='diagram-bridge', pair=pair, verdict='equivalent', witness=witness)
        return None
    if stage == 'transport':
        from transport import discover
        return discover(pair)
    if stage == 'exchange':
        from exchange.exchange_moves import discover
        return discover(pair)
    if stage == 'words':
        from markov.word_search import discover
        return discover(pair, seconds=seconds)
    raise ValueError('unrecognized search stage')


def _work(sender, stage, pair, limit, seconds, cert):
    start = perf_counter()
    try:
        if stage == 'replay':
            result = dict(status='verified', verdict=replay(pair, cert))
        else:
            candidate = _candidate(stage, pair, limit, seconds)
            if candidate is None:
                result = dict(status='exhausted')
            else:
                # Test the same public, JSON-serializable proof a recipient will use.
                candidate = json.loads(json.dumps(candidate, allow_nan=False))
                result = dict(status='verified', verdict=replay(pair, candidate), certificate=candidate)
    except Exception as err:
        result = dict(status='error', reason=f'{type(err).__name__}: {err}')
    try:
        sender.send(dict(result, compute_seconds=perf_counter() - start))
    finally:
        sender.close()


class _Job:
    def __init__(self, stage, pair, limit, end, cert=None):
        self.stage = stage
        self.start = perf_counter()
        self.end = end
        ctx = mp.get_context('fork')
        self.receiver, sender = ctx.Pipe(duplex=False)
        self.process = ctx.Process(target=_work, args=(
            sender, stage, pair, limit, max(0, end-self.start), cert))
        self.process.start()
        sender.close()

    def receive(self):
        try:
            data = self.receiver.recv()
        except (EOFError, OSError):
            data = dict(status='error', reason='worker exited without a result')
        if perf_counter() > self.end:
            return dict(status='timeout')
        return data

    def finish(self, result):
        if self.process.is_alive():
            self.process.kill()
        self.process.join()
        self.process.close()
        self.receiver.close()
        return dict(stage=self.stage, budget_seconds=max(0, self.end-self.start),
                    wall_seconds=perf_counter()-self.start, **result)


def _check_seconds(seconds):
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError('seconds must be finite and positive')


def replay_bounded(pair, cert, seconds=1.0):
    """Verify in a fresh worker with its own wall-clock cap."""
    _check_seconds(seconds)
    job = _Job('replay', pair, 0, perf_counter()+seconds, cert)
    result = dict(status='timeout')
    try:
        if job.receiver.poll(max(0, job.end-perf_counter())):
            result = job.receive()
    finally:
        result = job.finish(result)
    return result


def discover(pair, seconds=1.0, *, limit=1000, use_sage=True, local_only=False, use_extensions=True, extended=True):
    """Return a checked certificate or unknown, plus measured worker attempts.

    When use_extensions is false, the previous full local solver starts first and runs until a certificate, iteration
    cap, or total deadline. After a short head start a second worker tries
    bounded positive searches in succession. Import setup precedes the deadline.
    """
    validate(pair)
    _check_seconds(seconds)
    if type(limit) is not int or limit < 0:
        raise ValueError('limit must be a nonnegative integer')
    has_sage = prepare(use_sage)
    if use_extensions and not local_only:
        from gaps.routing import race
        return race(pair,seconds,limit,has_sage,_Job,extended)
    # Fractions are per-stage upper bounds within the one shared deadline.
    stages = []
    if not local_only:
        if has_sage:
            stages.append(('lift', 0.20))
        stages.append(('diagram', 0.50))
        if has_sage:
            if all(b[0] == 4 for b in pair):
                stages.append(('exchange', 0.10))
            stages.append(('transport', 0.20))
        stages.append(('words', 1.0))
    pending = deque(stages)
    start = perf_counter()
    end = start + seconds
    head_start = start + min(0.018, 0.05*seconds)
    jobs = {}
    attempts = []
    certificate = None
    winner = None

    def launch(name, deadline):
        job = _Job(name, pair, limit, deadline)
        jobs[job.receiver] = job

    try:
        launch('legacy', end)
        while perf_counter() < end and (jobs or pending):
            now = perf_counter()
            positive_active = any(j.stage != 'legacy' for j in jobs.values())
            if pending and not positive_active and (now >= head_start or not jobs):
                name, fraction = pending.popleft()
                launch(name, min(end, now+fraction*seconds))
            if not jobs:
                continue
            wake = min(j.end for j in jobs.values())
            if pending and all(j.stage == 'legacy' for j in jobs.values()) and now < head_start:
                wake = min(wake, head_start)
            ready = wait(list(jobs), max(0, wake-perf_counter()))
            for fd, job in list(jobs.items()):
                if fd not in ready and perf_counter() < job.end:
                    continue
                result = job.receive() if fd in ready else dict(status='timeout')
                candidate = result.pop('certificate', None)
                attempts.append(job.finish(result))
                del jobs[fd]
                if candidate is not None:
                    certificate, winner = candidate, job.stage
                    break
            if certificate is not None:
                break
    finally:
        for job in jobs.values():
            status = 'cancelled' if certificate is not None else 'timeout'
            attempts.append(job.finish(dict(status=status)))
    return dict(verdict=certificate['verdict'] if certificate else 'unknown',
                certificate=certificate, stage=winner, stages=attempts,
                seconds=seconds, wall_seconds=perf_counter()-start)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pair', type=Path, help='JSON array of two [strand_count, signed_word] entries')
    files = parser.add_mutually_exclusive_group()
    files.add_argument('--verify', type=Path)
    files.add_argument('--certificate', type=Path)
    parser.add_argument('--seconds', type=float, default=1.0, help='wall budget per operation after imports')
    parser.add_argument('--limit', type=int, default=1000, help='legacy fallback iterations')
    parser.add_argument('--no-sage', action='store_true')
    parser.add_argument('--previous', action='store_true', help='use the previous stage schedule')
    parser.add_argument('--extra-python-path', type=Path, help='append a site-packages directory for missing dependencies')
    args = parser.parse_args()
    try:
        if args.extra_python_path:
            sys.path.append(str(args.extra_python_path))
        pair = json.loads(args.pair.read_text())
        validate(pair)
        _check_seconds(args.seconds)
        if args.verify:
            saved = json.loads(args.verify.read_text())
            # Warm the legacy checker for the same wall-clock convention.
            if saved.get('method') not in ('diagram-bridge', 'closed-braid-word-paths',
                'four-braid-exchange', 'common-stabilization', 'transport-stabilization'):
                import knot_solver
            if saved.get('method') == 'cover-homology':
                from gaps.routing import prepare_gap_stages, has_regina
                prepare_gap_stages()
                has_regina()
            row = replay_bounded(pair, saved, args.seconds)
            print(json.dumps(row))
            return 0 if row['status'] == 'verified' else 1
        if args.certificate and args.certificate.resolve() == args.pair.resolve():
            raise ValueError('certificate path must differ from the input')
        row = discover(pair, args.seconds, limit=args.limit, use_sage=not args.no_sage,use_extensions=not args.previous)
        if args.certificate:
            cert = row.pop('certificate')
            if cert is not None:
                sys.path.insert(0, str(ENGINE.parent))
                from compare_pair import write_certificate
                write_certificate(args.certificate, cert)
                row['certificate_file'] = str(args.certificate)
        print(json.dumps(row))
        return 1 if row['verdict'] == 'unknown' else 0
    except (AttributeError, ImportError, OSError, TypeError, ValueError) as err:
        print(json.dumps(dict(status='error', reason=str(err))))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
