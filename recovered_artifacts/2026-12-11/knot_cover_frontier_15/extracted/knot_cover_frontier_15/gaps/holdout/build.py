"""Rebuild the frozen literal oriented-braid holdout and audit its selection."""
import argparse
from collections import defaultdict
import csv
from functools import lru_cache
import hashlib
from importlib.metadata import version
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "forward" / "data"))

import build_cases as source
from check_diagrams import from_diagram
from spherogram import Link
from spherogram.links.links_base import lookup_DT_code_by_name


PINS = {
    "database-knotinfo": "2026.11.2", "spherogram": "2.4.1", "snappy-manifolds": "1.4",
    "knot-floer-homology": "1.2.2", "sympy": "1.14.0",
}
DATA = Path(source.database_knotinfo.__file__).parent / "csv_data/knotinfo_data_complete.csv"
PANELS = [
    ROOT / "forward/data/combined.json",
    ROOT / "recovery/validation/cases.json",
]


def read(path):
    return json.loads(path.read_text())


def names(row):
    return row.get("names") or [row["label"]]


def knot_order(name):
    series, number = name.split("_")
    return (series == "12n", int(number))


def census_rows():
    with DATA.open() as file:
        reader = csv.DictReader(file, delimiter="|")
        next(reader)
        return [row for row in reader if row["crossing_number"] in {"9", "12"}]


def selection(rows):
    pools = defaultdict(list)
    for row in rows:
        if row["crossing_number"] == "12":
            p = source.polynomials(row)
            pools[tuple(p["alexander"]), tuple(p["jones"])].append(row["name"])
    all_ties = sorted(
        (pair for group in pools.values() for pair in combinations(sorted(group, key=knot_order), 2)),
        key=lambda pair: tuple(map(knot_order, pair)),
    )
    prior_names = {name for path in PANELS for row in read(path) for name in names(row)}
    eligible = [r for r in rows if r["crossing_number"] == "9" and r["geometric_type"] == "hyperbolic"
                and r["symmetry_type"] in {"reversible", "fully amphicheiral"} and r["name"] not in prior_names]
    positives = sorted((row["name"] for row in eligible), key=knot_order)[:10]
    selected = {name for pair in all_ties[:20] for name in pair} | set(positives)
    if len(positives) != 10 or len(all_ties) < 20 or selected & prior_names:
        raise ValueError("Selection size or disjointness check failed")
    return dict(
        twelve_crossing_count=sum(r["crossing_number"] == "12" for r in rows),
        eligible_negative_pairs=len(all_ties), all_negative_pairs=all_ties,
        negatives=all_ties[:20], positives=positives,
        prior_panels=[str(p.relative_to(ROOT)) for p in PANELS],
        prior_name_overlap=sorted(selected & prior_names),
        knotinfo_csv_sha256=hashlib.sha256(DATA.read_bytes()).hexdigest(),
        protocol_sha256=hashlib.sha256((HERE / "protocol.json").read_bytes()).hexdigest(),
    )


def reflect(jones):
    low, high, *coeffs = jones
    return [-high, -low, *reversed(coeffs)]


@lru_cache(maxsize=None)
def braid_values(strands, word):
    braid = [strands, list(word)]
    return {"alexander": source.alexander_vector(braid), "jones": source.jones_vector(braid)}


def values(braid):
    return braid_values(braid[0], tuple(braid[1]))


def generate(rows, selected):
    by_name = {row["name"]: row for row in rows}
    cases = []
    for left, right in selected["negatives"]:
        first, second = by_name[left], by_name[right]
        p = source.polynomials(first)
        if p != source.polynomials(second):
            raise ValueError((left, right))
        cases.append(dict(
            id=f"fresh-tie-{left}-{right}", family="fresh_twelve_crossing_tie", expected="inequivalent",
            label=f"{left} / {right}", names=[left, right],
            pair=[source.knotinfo_braid(first), source.knotinfo_braid(second)],
            dt_names=[first["dt_name"], second["dt_name"]], polynomials=p, sources=[source.KNOTINFO],
        ))
    for name in selected["positives"]:
        row = by_name[name]
        p = source.polynomials(row)
        reference = source.knotinfo_braid(row)
        raw = source.braid(Link(name).braid_word())
        # Use an exact smoothing sum on the small *source diagram* to choose
        # handedness. Both complete submitted braid words are checked below.
        diagram_a, diagram_j = from_diagram(name)
        if diagram_a != p["alexander"]:
            raise ValueError(name)
        matches = [label for label, poly in (("as_printed", diagram_j), ("reflected", reflect(diagram_j)))
                   if poly == p["jones"]]
        if len(matches) == 1:
            alignment = matches[0]
            confirmed = True
        else:
            alignment = "both_match" if matches else "neither_matches"
            confirmed = bool(matches) and row["symmetry_type"] == "fully amphicheiral"
        chosen = [raw[0], [-x for x in raw[1]]] if alignment == "reflected" else raw
        cases.append(dict(
            id=f"fresh-positive-{name}", family="fresh_independent_positive",
            expected="equivalent" if confirmed else "ambiguous", label=name, names=[name, name],
            pair=[reference, chosen], vogel_as_printed=raw, mirror_alignment=alignment,
            symmetry_type=row["symmetry_type"], dt_source=lookup_DT_code_by_name(name),
            polynomials=p, sources=[source.KNOTINFO, source.SPHEROGRAM],
        ))
    return cases


def verify(cases):
    audit = []
    previous_words = {json.dumps(braid) for path in PANELS for row in read(path) for braid in row["pair"]}
    for row in cases:
        computed = [values(b) for b in row["pair"]]
        if row["expected"] != "ambiguous" and any(v != row["polynomials"] for v in computed):
            raise ValueError(f"literal word or convention mismatch on {row['id']}: {computed}")
        if any(json.dumps(b) in previous_words for b in row["pair"]):
            raise ValueError(f"previously used braid in {row['id']}")
        audit.append({"id": row["id"], "computed_from_literal_braids": computed,
                      "matches_catalogue": [v == row["polynomials"] for v in computed]})
    return audit


def save(name, data, write):
    path = HERE / name
    result = json.dumps(data, indent=2) + "\n"
    if write:
        path.write_text(result)
    elif path.read_text() != result:
        raise ValueError(f"Rebuilt {path.name} differs from frozen file")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--selection-only", action="store_true")
    args = parser.parse_args()
    for dist, required in PINS.items():
        if version(dist) != required:
            raise RuntimeError(f"{dist}=={required} required")
    rows = census_rows()
    selected = selection(rows)
    save("selection.json", selected, args.write)
    print(f"{selected['eligible_negative_pairs']} eligible negative pairs, first 20 {selected['negatives']}", flush=True)
    print(f"10 positive controls {selected['positives']}", flush=True)
    if args.selection_only:
        return
    cases = generate(rows, selected)
    audit = verify(cases)
    save("cases.json", cases, args.write)
    save("polynomial_audit.json", audit, args.write)
    print(f"Verified {len(cases)} pairs and both polynomial vectors for every confirmed endpoint")


if __name__ == "__main__":
    main()
