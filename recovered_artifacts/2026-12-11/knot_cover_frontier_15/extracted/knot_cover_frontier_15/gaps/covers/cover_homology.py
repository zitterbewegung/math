"""Exact finite-cover homology witness for non-isotopic classical knots."""

from collections import Counter
from hashlib import sha256
import json

METHOD = "cover-homology"
DEGREES = (2, 3, 4, 5)
SUPPORTED_DEGREES = (2, 3, 4, 5, 6, 7)


def normalize(pair):
    """Check the supplied strand counts and require two one-component closures."""
    if not isinstance(pair, (list, tuple)) or len(pair) != 2:
        raise ValueError("expected two braids")
    result = []
    for endpoint in pair:
        if not isinstance(endpoint, (list, tuple)) or len(endpoint) != 2:
            raise ValueError("expected [strand_count, word]")
        n, word = endpoint
        if type(n) is not int or n < 1 or not isinstance(word, (tuple, list)):
            raise ValueError("invalid strand count or word")
        if any(type(x) is not int or not 0 < abs(x) < n for x in word):
            raise ValueError("invalid braid generator")
        if n > len(word) + 1:
            raise ValueError("closure must have one component")
        perm = list(range(n))
        for letter in word:
            i = abs(letter) - 1
            perm[i], perm[i + 1] = perm[i + 1], perm[i]
        strand, visited = 0, set()
        while strand not in visited:
            visited.add(strand)
            strand = perm[strand]
        if len(visited) != n:
            raise ValueError("closure must have one component")
        result.append([n, list(word)])
    return result


def digest(pair):
    return sha256(json.dumps(pair, separators=(",", ":")).encode("ascii")).hexdigest()


def histogram(divisors):
    counts = Counter(tuple(ds) for ds in divisors)
    return [[list(ds), counts[ds]] for ds in sorted(counts)]


def _exterior(endpoint):
    import snappy

    n, word = endpoint
    if n == 1:
        return None
    return snappy.Link(braid_closure=word).exterior(with_hyperbolic_structure=False)


def _spectrum(exterior, degree, backend):
    if exterior is None:
        return [[[0], 1]]  # Every connected cover of the solid torus is a solid torus.
    covers = exterior.covers(degree, method=backend, cover_type="all")
    return histogram(list(map(int, cover.homology().elementary_divisors())) for cover in covers)


def discover(pair, degrees=DEGREES, *, backend="low_index"):
    """Return the first unequal spectrum certificate, or None on a tie.

    Imports SnapPy lazily. Timeout and optional-dependency policy belong to the
    caller. Degree lists must be strictly increasing subsets of 2 through 7.
    """
    pair = normalize(pair)
    degrees = list(degrees)
    if (not degrees or any(type(d) is not int or d not in SUPPORTED_DEGREES for d in degrees)
            or degrees != sorted(set(degrees))):
        raise ValueError("invalid degrees")
    exteriors = [_exterior(endpoint) for endpoint in pair]
    spectra = []
    for degree in degrees:
        left, right = [_spectrum(ext, degree, backend) for ext in exteriors]
        spectra.append({"degree": degree, "left": left, "right": right})
        if left != right:
            return {"method": METHOD, "version": 1, "pair_sha256": digest(pair),
                    "separating_degree": degree, "spectra": spectra}
    return None


def _same_json(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def replay(pair, cert, *, backend="low_index"):
    """Rebuild the spectra from the raw generators, without using the labels."""
    try:
        if not isinstance(cert, dict) or cert.get("method") != METHOD:
            return False
        records = cert["spectra"]
        if type(records) is not list or not 1 <= len(records) <= len(SUPPORTED_DEGREES):
            return False
        pair = normalize(pair)
        if digest(pair) != cert.get("pair_sha256"):
            return False
        degrees = [record["degree"] for record in records]
        return _same_json(discover(pair, degrees, backend=backend), cert)
    except (KeyError, TypeError, ValueError, ArithmeticError, RuntimeError):
        return False
