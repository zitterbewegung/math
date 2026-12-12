"""Compare arbitrary oriented knot braids with checked algebra, moves and optional geometry."""
import argparse
import json
from pathlib import Path
import sys
from time import monotonic

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from extension13.decoder.handedness import signature
from extension13.moves import extended
from gaps.covers.cover_homology import normalize
from no_poly_table import compare as baseline, proof


def signature_certificate(pair):
    values=[signature(b) for b in pair]
    if values[0] != values[1]:
        return dict(method='ordinary-signature', verdict='inequivalent', pair=pair, values=values)


def cover_certificate(pair, degree):
    from gaps.covers.raw_replay import discover

    witness = discover(pair, degrees=[degree], backend='regina')
    if witness is not None:
        return dict(method='cover-homology', verdict='inequivalent', pair=pair, witness=witness)


def compare_at_degree(pair, degree, seconds):
    """Compare this coordinate on the two actual inputs and replay any difference."""
    pair = normalize(pair)
    started = monotonic()
    deadline = proof._deadline(started, seconds)
    # Both exact enumerations need time: the first discovers, the second verifies.
    found = proof._run(cover_certificate, started + seconds / 2, pair, degree)
    if found['status'] != 'complete' or found.get('result') is None:
        return dict(verdict='unknown', status='equal_at_degree' if found['status']=='complete' else found['status'],
                    degree=degree)
    certificate = found['result']
    checked = baseline._check_before(pair, certificate, deadline)
    if checked['status'] == 'verified':
        return dict(**checked, stage='cover-homology', degree=degree, certificate=certificate)
    return checked


def replay(pair, cert, seconds=3):
    pair=normalize(pair)
    if not isinstance(cert, dict):
        return dict(verdict='unknown',status='invalid')
    if cert.get('method')=='ordinary-signature':
        end=proof._deadline(monotonic(),seconds)
        check=proof._run(signature_certificate,end,pair)
        expected=check.get('result')
        if expected and json.dumps(expected,sort_keys=True)==json.dumps(cert,sort_keys=True):
            return dict(verdict='inequivalent',status='verified')
        return dict(verdict='unknown',status='invalid' if check['status']=='complete' else check['status'])
    if 'algorithm' in cert and 'input_sha256' in cert:
        from extension13.geometry import fallback
        return fallback.replay(pair,cert,seconds)
    return baseline.replay(pair,cert,seconds)


def compare(pair, seconds=3, geometry=False):
    pair=normalize(pair)
    start=monotonic()
    end=proof._deadline(start,seconds)
    first=proof._run(signature_certificate,start+seconds*0.8,pair)
    cert=first.get('result')
    if cert and end>monotonic():
        remaining=end-monotonic()
        checked=replay(pair,cert,remaining)
        if checked['status']=='verified':
            return dict(**checked,stage='ordinary-signature',certificate=cert)
    older=baseline.compare(pair,seconds)
    if older['status']=='verified':
        return older
    moves=extended.confirm(pair,seconds)
    if moves['status']=='verified':
        return moves
    deepest=compare_at_degree(pair,7,seconds)
    if deepest['status']=='verified':
        return deepest
    if geometry:
        from extension13.geometry import fallback
        return fallback.resolve(pair,seconds)
    return dict(verdict='unknown',status='exhausted_or_timed_out')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pair',type=Path);p.add_argument('--seconds',type=float,default=3)
    p.add_argument('--geometry',action='store_true')
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--verify',type=Path)
    mode.add_argument('--save-certificate',type=Path)
    p.add_argument('--cover-degree',type=int,choices=range(2,8),
                   help='run only the named cover degree on both input diagrams')
    args=p.parse_args()
    q=json.loads(args.pair.read_bytes())
    if args.verify:
        result=replay(q,json.loads(args.verify.read_bytes()),args.seconds)
    elif args.cover_degree:
        result=compare_at_degree(q,args.cover_degree,args.seconds)
    else:
        result=compare(q,args.seconds,args.geometry)
    if args.save_certificate and result.get('status')=='verified':
        args.save_certificate.write_text(json.dumps(result['certificate'],indent=2)+'\n')
    print(json.dumps(result))
