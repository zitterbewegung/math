"""Compare exact ordinary HOMFLY-PT polynomials of braid-closure knots in Sage."""
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE / "recovery"))
from lift import validate


def coefficients(braid):
    from sage.all import BraidGroup, Link
    n, word = braid
    if n == 1:
        return [[0, 0, 1]]
    polynomial = Link(BraidGroup(n)(word)).homfly_polynomial(normalization="az")
    return sorted([int(x), int(y), int(c)] for (x, y), c in polynomial.dict().items())


def measure(pair):
    validate(pair)
    return [coefficients(b) for b in pair]


def distinguish(pair, polys):
    if polys[0] == polys[1]:
        return None
    return dict(method="homfly-pt-az", pair=pair, verdict="inequivalent", coefficients=polys)


def discover(pair):
    return distinguish(pair, measure(pair))


def replay(pair, cert):
    if cert.get("method") != "homfly-pt-az" or cert.get("verdict") != "inequivalent" or cert.get("pair") != pair:
        raise ValueError("invalid HOMFLY certificate header")
    polys = measure(pair)
    if polys != cert.get("coefficients") or polys[0] == polys[1]:
        raise ValueError("HOMFLY coefficient comparison failed")
    return "inequivalent"
