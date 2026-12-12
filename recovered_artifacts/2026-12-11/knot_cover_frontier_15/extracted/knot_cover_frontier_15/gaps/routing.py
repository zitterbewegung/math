"""Races two bounded searches for an oriented knot certificate."""
from collections import deque
from functools import lru_cache
from multiprocessing.connection import wait
from time import perf_counter


@lru_cache(maxsize=1)
def prepare_gap_stages():
    from gaps.groups.solver import discover
    try:
        import snappy
        from gaps.covers import cover_homology
    except (ImportError, OSError):
        return False
    return hasattr(snappy, 'Link') and hasattr(snappy, 'Triangulation')


@lru_cache(maxsize=1)
def has_regina():
    try:
        import regina
        return hasattr(regina,'GroupPresentation')
    except (ImportError,OSError):
        return False


def check_cover(pair,witness):
    if witness.get('separating_degree') == 6 and has_regina():
        from gaps.covers.raw_replay import replay
        return replay(pair,witness,backend='regina')
    from gaps.covers.cover_homology import replay
    return replay(pair,witness)


def cover_proof(pair, degrees=(2,3,4,5)):
    from gaps.covers.cover_homology import discover
    if tuple(degrees)==(6,) and has_regina():
        from gaps.covers.raw_replay import discover as raw
        witness=raw(pair,degrees=degrees,backend='regina')
    else:
        witness=discover(pair,degrees=degrees)
    if witness is not None:
        return dict(method='cover-homology',verdict='inequivalent',pair=pair,witness=witness)
    return None


def narrow_bridge(pair):
    from bridge_search import search
    witness=search(pair,layers=12,width=4,slack=0,growth=0)
    if witness is not None:
        return dict(method='diagram-bridge',verdict='equivalent',pair=pair,witness=witness)
    return None


def race(pair,seconds,limit,has_sage,job_type,extended=True):
    has_covers=prepare_gap_stages()
    algebra=[('meridian',.25)]
    if has_covers:
        algebra.append(('covers',.30))
    if extended:
        algebra.append(('catalog-quandle',.16))
        if has_regina() or has_covers:
            algebra.append(('covers-six',.4))
    algebra.append(('legacy',1.0))
    moves=[('bridge-shortest',.32),('diagram',.50)]
    if has_sage:
        moves += [('lift',.12),('transport',.12)]
    moves.append(('words',1.0))
    lanes=[deque(algebra),deque(moves)]
    start=perf_counter()
    end=start+seconds
    active={}
    attempts=[]
    certificate=None
    winner=None
    try:
        while perf_counter()<end and (active or any(lanes)):
            busy={lane for lane,job in active.values()}
            for lane,stages in enumerate(lanes):
                if lane in busy or not stages:
                    continue
                name,fraction=stages.popleft()
                now=perf_counter()
                if now>=end:break
                job=job_type(name,pair,limit,min(end,now+fraction*seconds))
                active[job.receiver]=(lane,job)
            if not active:break
            earliest=min(job.end for _,job in active.values())
            ready=wait(list(active),max(0,earliest-perf_counter()))
            for fd,(_,job) in list(active.items()):
                if fd not in ready and perf_counter()<job.end:continue
                result=job.receive() if fd in ready else {'status':'timeout'}
                candidate=result.pop('certificate',None)
                attempts.append(job.finish(result))
                del active[fd]
                if candidate is not None:
                    certificate,winner=candidate,job.stage
                    break
            if certificate is not None:break
    finally:
        for _,job in active.values():
            attempts.append(job.finish({'status':'cancelled' if certificate else 'timeout'}))
    return dict(verdict=certificate['verdict'] if certificate else 'unknown',
                certificate=certificate,stage=winner,stages=attempts,
                seconds=seconds,wall_seconds=perf_counter()-start)
