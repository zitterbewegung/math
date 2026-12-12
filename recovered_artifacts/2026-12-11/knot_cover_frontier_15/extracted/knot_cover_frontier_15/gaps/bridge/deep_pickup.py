"""Search for positive certificates using two bounded strand-pickup searches."""
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE / "recovery" / "diagram"))

from bridge_check import verify
from bridge_search import search


def narrow(pair):
    """A narrow, deeper beam of crossing-nonincreasing shortest reconnections."""
    return search(pair, layers=12, width=4, slack=0, growth=0)


def measured_discover(pair):
    witness = narrow(pair)
    stage = "narrow"
    if witness is None:
        witness = search(pair, layers=6, width=16, slack=1, growth=1)
        stage = "baseline"
    if witness is None:
        return None, None
    certificate = dict(method="diagram-bridge", verdict="equivalent", pair=pair, witness=witness)
    return certificate, stage


def discover(pair):
    return measured_discover(pair)[0]


def replay(pair, certificate):
    if (certificate.get("method") != "diagram-bridge" or
        certificate.get("verdict") != "equivalent" or certificate.get("pair") != pair):
        raise ValueError("invalid diagram certificate header")
    if verify(pair, certificate["witness"]) is not True:
        raise ValueError("strand pickup verification failed")
    return "equivalent"
