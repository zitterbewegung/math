"""Find a distinguishing Fox coloring modulus for supplied one- and two-strand knot braids."""
import argparse
import json
from math import gcd
from pathlib import Path

if __package__:
    from .covers.cover_homology import normalize
else:
    from covers.cover_homology import normalize


def compare(pair):
    endpoints = normalize(pair)
    if any(strands > 2 for strands, _ in endpoints):
        return {"verdict": "unknown", "reason": "requires one- or two-strand presentations"}

    # Represent the one-strand unknot by its positive one-crossing stabilization.
    exponents = [1 if strands == 1 else sum(word) for strands, word in endpoints]
    modulus = max(abs(n) for n in exponents)
    if modulus == 1:
        return {"verdict": "unknown", "reason": "both exponent magnitudes are one"}

    # The difference d of two adjacent colors remains constant under a crossing.
    # A closed braid of exponent n admits exactly gcd(m, n) choices for d.
    counts = [modulus * gcd(modulus, n) for n in exponents]
    return {
        "verdict": "inequivalent" if counts[0] != counts[1] else "unknown",
        "method": "two-strand-fox",
        "meridian_color_modulus": modulus,
        "signed_exponents": exponents,
        "counts": counts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair", type=Path, help="ordered pair of signed braids in JSON")
    args = parser.parse_args()
    print(json.dumps(compare(json.loads(args.pair.read_text()))))
