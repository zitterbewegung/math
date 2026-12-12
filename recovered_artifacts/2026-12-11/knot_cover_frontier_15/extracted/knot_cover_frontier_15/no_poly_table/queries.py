"""Generate and independently verify a frozen, strand-oriented knot lookup query panel.

Fresh sample fixed 2026-11-28 04:15 UTC, before testing lookup. For each crossing
number 10, 11, 12 take four alternating and four nonalternating rows without
replacement, in KnotInfo CSV order using Random(202611280415). The row name
supplies the expected scoring label. Generating operations use separate
pseudorandomness independent of names. Old independent diagrams are a
separately flagged panel. Only row['query'] may enter lookup.
"""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "recovery/validation/cases.json"
ARCHIVE = HERE / "queries.json"
SELECTION_SEED = 202611280415
MOVE_SEED = 478203161
PER_STRATUM = 4


def source_rows():
    import database_knotinfo
    if version("database-knotinfo") != "2026.11.2":
        raise RuntimeError("Generation requires database-knotinfo==2026.11.2")
    data = Path(database_knotinfo.__file__).parent / "csv_data/knotinfo_data_complete.csv"
    groups = defaultdict(list)
    with data.open() as stream:
        reader = csv.reader(stream, delimiter="|")
        header = next(reader)
        name_col, crossing_col, alt_col, braid_col = (header.index(k) for k in
            ("name", "crossing_number", "alternating", "braid_notation"))
        next(reader)
        for row in reader:
            if row[crossing_col] in {"10", "11", "12"}:
                groups[int(row[crossing_col]), row[alt_col]].append((row[name_col], row[braid_col]))
    return groups


def transform(source, sign, rng):
    n, word = source
    conjugator = [rng.choice((-1, 1)) * rng.randrange(1, n) for _ in range(3)]
    intermediate = [-letter for letter in reversed(conjugator)] + word + conjugator
    stabilized = intermediate + [sign * n]
    # Reindex the enlarged braid by conjugating with its positive half-twist.
    width = n + 1
    reindexed = [(width - abs(g)) * (1 if g > 0 else -1) for g in stabilized]
    cut = rng.randrange(1, len(reindexed))
    endpoint = [width, reindexed[cut:] + reindexed[:cut]]
    return endpoint, {
        "conjugator": conjugator, "intermediate": intermediate,
        "stabilization_sign": sign, "rotate_prefix": reindexed[:cut],
        "reindex": "positive_half_twist_on_enlarged_braid",
    }


def generate():
    strata = source_rows()
    selection, moves = Random(SELECTION_SEED), Random(MOVE_SEED)
    result = []
    for crossing in (10, 11, 12):
        for alternating in ("Y", "N"):
            picks = selection.sample(strata[crossing, alternating], PER_STRATUM)
            for ordinal, (name, raw) in enumerate(picks):
                word = json.loads(raw)
                if isinstance(word[0], list):
                    word = word[0]
                base = [max(map(abs, word)) + 1, word]
                query, witness = transform(base, 1 if ordinal % 2 == 0 else -1, moves)
                result.append(dict(id=f"fresh-{len(result)+1:02}", group="fresh_markov",
                    query=query, expected_name=name, crossing_number=crossing,
                    alternating=(alternating == "Y"), source_braid=base, evidence=witness,
                    historical_polynomial_alignment=False))
    # Import only the literal diagram words and the record of prior alignment.
    # No polynomial value is accessed. The archived labels relied on full Jones.
    for case in json.loads(OLD.read_text()):
        if case["family"] != "holdout_positive":
            continue
        result.append(dict(id=f"previous-{len(result)-23:02}", group="previous_vogel",
            query=case["pair"][1], expected_name=case["names"][0], crossing_number=9,
            source_braid=case["pair"][0], original_case_id=case["id"],
            historical_polynomial_alignment=True, mirror_alignment=case["mirror_alignment"],
            dt_source=case["dt_source"]))
    return result


def free_action(n, word):
    # Exact Artin action on reduced words in the freely generated meridians.
    def invert(w):
        return [-v for v in reversed(w)]

    def reduce(parts):
        result = []
        for part in parts:
            for v in part:
                if result and result[-1] == -v:
                    result.pop()
                else:
                    result.append(v)
        return result

    basis = [[i] for i in range(1, n + 1)]
    for g in word:
        if type(g) is not int or not 0 < abs(g) < n:
            raise ValueError("Invalid Artin generator")
        i = abs(g) - 1
        a, b = basis[i:i+2]
        basis[i:i+2] = [reduce((a, b, invert(a))), a] if g > 0 else [b, reduce((invert(b), a, b))]
    return basis


def knot_closure(braid):
    n, word = braid
    if type(n) is not int or n < 1 or not isinstance(word, list):
        raise ValueError("Invalid braid")
    positions = list(range(n))
    for g in word:
        if type(g) is not int or not 0 < abs(g) < n:
            raise ValueError("Invalid braid letter")
        i = abs(g) - 1
        positions[i], positions[i+1] = positions[i+1], positions[i]
    seen, i = set(), 0
    while i not in seen:
        seen.add(i)
        i = positions[i]
    return len(seen) == n


def verify_transform(row):
    # Replay without calling the word generator or using its reindex formula.
    n, u = row["source_braid"]
    m, v = row["query"]
    proof = row["evidence"]
    sign = proof["stabilization_sign"]
    if m != n+1 or type(sign) is not int or sign not in (-1, 1):
        raise ValueError("Invalid signed Markov stabilization")
    c, intermediate = proof["conjugator"], proof["intermediate"]
    if free_action(n, u + c) != free_action(n, c + intermediate):
        raise ValueError("First conjugation failed the Artin-action equality")
    # Delta induces generator reindexing. Cyclic rotation by a prefix is an
    # additional conjugation by that prefix. Test the *full* word equality.
    half_twist = [i for end in range(m, 1, -1) for i in range(1, end)]
    conjugator = half_twist + proof["rotate_prefix"]
    left = intermediate + [sign*n] + conjugator
    if free_action(m, left) != free_action(m, conjugator + v):
        raise ValueError("Stabilized words failed the Artin-action equality")


def validate(rows):
    if len(rows) != 34 or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Expected 34 distinct query IDs")
    if len({json.dumps(r["query"]) for r in rows}) != 34:
        raise ValueError("Expected 34 distinct literal query braids")
    fresh = [r for r in rows if r["group"] == "fresh_markov"]
    old = [r for r in rows if r["group"] == "previous_vogel"]
    strata = Counter((r["crossing_number"], r["alternating"]) for r in fresh)
    if strata != Counter({(n, a): 4 for n in (10, 11, 12) for a in (True, False)}) or len(old) != 10:
        raise ValueError("Unexpected fresh or historical sample")
    for r in rows:
        if not knot_closure(r["source_braid"]) or not knot_closure(r["query"]):
            raise ValueError(f"{r['id']} has multiple components")
    for r in fresh:
        if r["historical_polynomial_alignment"]:
            raise ValueError("Unexpected provenance flag")
        verify_transform(r)
    if not all(r["historical_polynomial_alignment"] for r in old):
        raise ValueError("Old queries must retain the Jones-alignment disclosure")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="regenerate and save queries.json")
    mode.add_argument("--rebuild", action="store_true", help="rebuild and compare with the archive")
    args = p.parse_args()
    if args.write or args.rebuild:
        rows = generate()
        validate(rows)
        data = (json.dumps(rows, indent=2) + "\n").encode()
        if args.write:
            ARCHIVE.write_bytes(data)
        elif ARCHIVE.read_bytes() != data:
            raise ValueError("Archive does not match regenerated inputs")
    else:
        data = ARCHIVE.read_bytes()
        validate(json.loads(data))
    print(f"24 fresh transforms verified across six strata; 10 historical query inputs included. "
          f"SHA256 {sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
