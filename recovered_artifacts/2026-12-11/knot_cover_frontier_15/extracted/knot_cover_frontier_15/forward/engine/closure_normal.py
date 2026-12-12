"""Positive closure certificates from classical braid equality and checked moves."""
import json

from certify import forward_step, validate
from garside import normal_form


def _rotation(braid, offset):
    n, word = braid
    if type(offset) is not int or not 0 <= offset < max(1, len(word)):
        raise ValueError("invalid cyclic shift")
    return [n, word[offset:] + word[:offset]]


def _permutation(word, n):
    labels = list(range(n))
    for letter in word:
        i = abs(letter) - 1
        labels[i], labels[i + 1] = labels[i + 1], labels[i]
    return tuple(labels)


def _match(paths, cyclic_limit):
    left, right = [path[-1] for path in paths]
    n, u = left
    m, v = right
    if n != m or sum(1 if g > 0 else -1 for g in u) != sum(1 if g > 0 else -1 for g in v):
        return None

    # Screening by permutation can only discard impossible braid equalities.
    # Only cyclic conjugations with (bounded) known cuts are searched here.
    count_u = min(max(1, len(u)), cyclic_limit)
    count_v = min(max(1, len(v)), cyclic_limit)
    candidates = {}
    for i in range(count_u):
        shifted = _rotation(left, i)[1]
        candidates.setdefault(_permutation(shifted, n), []).append((i, shifted))
    left_forms = {}
    for j in range(count_v):
        shifted = _rotation(right, j)[1]
        key = _permutation(shifted, n)
        if key not in candidates:
            continue
        if key not in left_forms:
            forms = {}
            for i, w in candidates[key]:
                forms.setdefault(normal_form(n, w), i)
            left_forms[key] = forms
        form = normal_form(n, shifted)
        if form in left_forms[key]:
            i = left_forms[key][form]
            return dict(method="garside-closure", pair=[p[0] for p in paths],
                        paths=paths, cuts=[i, j], form=[form[0], list(map(list, form[1]))],
                        verdict="equivalent")
    return None


def closure_proof(pair, simplified, cyclic_limit=32):
    initial = [[b] for b in pair]
    result = _match(initial, 1)
    if result:
        return result
    paths = [initial]
    if any(path[-1] != start for path, start in zip(simplified, pair)):
        paths.append(simplified)
    for choice in paths:
        result = _match(choice, cyclic_limit)
        if result:
            return result
    return None


def replay_normal(pair, cert):
    if len(pair) != 2 or cert.get("pair") != pair or cert.get("method") != "garside-closure":
        raise ValueError("wrong input or method")
    for braid in pair:
        validate(braid)
    if json.dumps(pair, separators=(",",":")) != json.dumps(cert["pair"], separators=(",",":")):
        raise ValueError("stored braid pair differs from the input")
    paths = cert["paths"]
    cuts = cert["cuts"]
    if len(paths) != 2 or len(cuts) != 2 or cert.get("verdict") != "equivalent":
        raise ValueError("invalid closure proof")
    ends = []
    for start, path, cut in zip(pair, paths, cuts):
        if not path or path[0] != start:
            raise ValueError("wrong move endpoint")
        for braid in path:
            validate(braid)
        for a, b in zip(path, path[1:]):
            if not (forward_step(a, b) or forward_step(b, a)):
                raise ValueError("invalid closure move")
        ends.append(_rotation(path[-1], cut))
    if ends[0][0] != ends[1][0]:
        raise ValueError("normal forms belong to different braid groups")
    for n, word in ends:
        power, factors = normal_form(n, word)
        if json.dumps([power, factors]) != json.dumps(cert["form"]):
            raise ValueError("normal form mismatch")
    return "equivalent"
