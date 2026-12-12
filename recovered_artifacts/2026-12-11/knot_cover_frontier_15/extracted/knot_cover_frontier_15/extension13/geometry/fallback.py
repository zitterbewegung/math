"""Verify oriented hyperbolic knot equivalence from two raw braid closures.

Run in the Sage/SnapPy environment. Warm the verifier with prepare() before
calling resolve or replay to exclude one-time package loading from the budget.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import monotonic

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0,str(ROOT))
from forward.hyper import compare as geometry
from no_poly_table import proof


def prepare():
    import snappy
    from snappy.sage_helper import _within_sage
    if not _within_sage:
        raise ImportError('SnapPy verification requires SageMath arithmetic')


def _run(pair, saved, mode, deadline):
    digest = sha256(geometry.encoded(pair)).hexdigest()
    if saved is not None and (saved.get('input_sha256') != digest or
                              saved.get('algorithm') != geometry.ALGORITHM or
                              type(saved.get('id')) is not str):
        return {'verdict':'unknown','reason':'certificate does not match the algorithm or input'}
    case = {'id':digest if saved is None else saved['id'], 'pair':pair}
    response = proof._run(geometry.solve, deadline, case, saved, mode)
    if response['status'] != 'complete':
        return {'verdict':'unknown','reason':response.get('reason',response['status'])}
    row = response['result']
    if mode == 'replay' and row.get('verified') is not True:
        return {'verdict':'unknown','reason':'signed peripheral verification incomplete'}
    return {'verdict':row['decision'], **row}


def _compare(pair, certificate, seconds):
    start = monotonic()
    end = proof._deadline(start, seconds)
    try:
        prepare()
        if certificate is None:
            found = _run(pair, None, 'discover', end)
            if found['verdict'] == 'unknown':
                return {**found,'wall_seconds':monotonic()-start}
            certificate = found['certificate']
        row = _run(pair, certificate, 'replay', end)
    except (ImportError, OSError) as error:
        row = {'verdict':'unknown','reason':str(error)}
    if row.get('verified') is True and monotonic() < end:
        return {'verdict':row['verdict'], 'status':'verified','certificate':certificate,
                'cusp_matrices':row['cusp_matrices'],'wall_seconds':monotonic()-start}
    return {'verdict':'unknown','status':'unknown','reason':row.get('reason','deadline exceeded'),
            'wall_seconds':monotonic()-start}


def resolve(pair, seconds=5.0):
    """Discover and independently rerun marked canonical verification."""
    return _compare(pair, None, seconds)


def replay(pair, certificate, seconds=5.0):
    if type(certificate) is not dict:
        return {'verdict':'unknown','status':'unknown','reason':'expected a geometry certificate'}
    return _compare(pair, certificate, seconds)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('pair',type=Path)
    p.add_argument('--verify',type=Path)
    p.add_argument('--seconds',type=float,default=5.0)
    args=p.parse_args()
    pair=json.loads(args.pair.read_text())
    saved=json.loads(args.verify.read_text()) if args.verify else None
    print(json.dumps(replay(pair,saved,args.seconds) if args.verify else resolve(pair,args.seconds)))
