"""Discover and verify four-braid exchange equivalences.

The oriented exchange theorem (Shinjo–Stoimenow, Nagoya Math. J. 240,
section 2.2, Figure 3) takes alpha beta to alpha T beta T^-1, up to
conjugacy. Here alpha uses strands 1,2,3, beta uses 2,3,4, and T is
an integer power of the full twist of middle strands 2,3.

Each nonempty side of the certificate first conjugates the literal input
to alpha beta, then performs the exchange. A final signed Artin word
conjugates the resulting left braid to the resulting right braid.
"""
from collections import defaultdict
from pathlib import Path
import sys

RECOVERY = Path(__file__).resolve().parents[1]
if str(RECOVERY) not in sys.path:
    sys.path.insert(0, str(RECOVERY))

from conjugacy import conjugator
from lift import trace, validate, writhe
from garside import equivalent

METHOD = "four-braid-exchange"


def _word(word):
    return isinstance(word, list) and all(type(x) is int and 1 <= abs(x) <= 3 for x in word)


def _exchanged(alpha, beta, turns):
    twist = [2 if turns > 0 else -2] * (2 * abs(turns))
    return alpha + twist + beta + [-g for g in twist]


def _end(word, move):
    if move is None:
        return word
    if not isinstance(move, dict):
        raise ValueError("invalid exchange record")
    alpha = move.get("alpha")
    beta = move.get("beta")
    d = move.get("conjugator")
    turns = move.get("turns")
    if not _word(alpha) or any(abs(x) > 2 for x in alpha):
        raise ValueError("alpha must use strands 1 through 3")
    if not _word(beta) or any(abs(x) < 2 for x in beta):
        raise ValueError("beta must use strands 2 through 4")
    if not _word(d) or type(turns) is not int or not 1 <= abs(turns) <= 2:
        raise ValueError("invalid conjugator or full-twist power")
    if not equivalent(4, word + d, d + alpha + beta):
        raise ValueError("conjugator fails to expose the exchange factors")
    return _exchanged(alpha, beta, turns)


def replay(pair, cert):
    """Return 'equivalent' only after checking all algebraic equalities."""
    validate(pair)
    if not isinstance(cert, dict) or cert.get("method") != METHOD or cert.get("verdict") != "equivalent":
        raise ValueError("invalid exchange certificate header")
    stored = cert.get("pair")
    validate(stored)
    if stored != pair or any(n != 4 for n, _ in pair):
        raise ValueError("wrong four-braid pair")
    moves = cert.get("moves")
    if not isinstance(moves, list) or len(moves) != 2 or moves == [None, None]:
        raise ValueError("missing exchange moves")
    left, right = [_end(w, move) for (_, w), move in zip(pair, moves)]
    d = cert.get("conjugator")
    if not _word(d) or not equivalent(4, left + d, d + right):
        raise ValueError("final conjugator does not join the two ends")
    return "equivalent"


def _candidates(word):
    """Enumerate raw cyclic cuts exposing an exchange; retain up to 64 ends."""
    seen = {tuple(word)}
    yield word, None
    for cut in range(len(word)):
        rotated = word[cut:] + word[:cut]
        for split in range(1, len(word)):
            alpha = rotated[:split]
            beta = rotated[split:]
            if any(abs(g) > 2 for g in alpha) or any(abs(g) < 2 for g in beta):
                continue
            for turns in (-1, 1):
                end = _exchanged(alpha, beta, turns)
                key = tuple(end)
                if key in seen:
                    continue
                seen.add(key)
                yield end, {"alpha": alpha, "beta": beta, "turns": turns,
                            "conjugator": word[:cut]}
                if len(seen) >= 64:
                    return


def _fingerprint(word):
    return trace(4, word), trace(4, word, t=17)


def discover(pair):
    """Try one raw exchange per side and a joining conjugacy, or return None.

    Candidate words are capped at length 24 on input and 64 ends per side.
    The parent command can impose an outer wall-clock budget on Sage calls.
    """
    validate(pair)
    if any(n != 4 or len(w) > 24 for n, w in pair):
        return None
    left, right = [w for n, w in pair]
    if writhe(left) != writhe(right):
        return None
    right_by_trace = defaultdict(list)
    for target, move in _candidates(right):
        right_by_trace[_fingerprint(target)].append((target, move))
    for source, left_move in _candidates(left):
        for target, right_move in right_by_trace.get(_fingerprint(source), ()):
            if left_move is None and right_move is None:
                continue
            d = conjugator([4, source], [4, target])
            if d is None:
                continue
            cert = {"method": METHOD, "pair": pair, "moves": [left_move, right_move],
                    "conjugator": d, "verdict": "equivalent"}
            replay(pair, cert)
            return cert
    return None
