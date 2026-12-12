"""Rebuild the frozen nine-crossing holdout from pinned source packages."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "forward" / "data"))
import build_cases as source
from spherogram import Link
from spherogram.links.links_base import lookup_DT_code_by_name

PINS = {"database-knotinfo": "2026.11.2", "spherogram": "2.4.1",
        "snappy-manifolds": "1.4", "sympy": "1.14.0"}


def generate():
    for package, required in PINS.items():
        if version(package) != required:
            raise RuntimeError(f"{package} {required} required")
    protocol = json.loads((HERE / "selection.json").read_text())
    rows = sorted((r for r in source.literature_rows() if
                   int(r["crossing_number"]) == 9 and r["geometric_type"] == "hyperbolic"
                   and r["symmetry_type"] in {"reversible", "fully amphicheiral"}),
                  key=lambda r: int(r["name"].split("_")[1]))[:protocol["take"]]
    if [r["name"] for r in rows] != protocol["selected"]:
        raise ValueError("source selection differs from frozen names")
    positives = []
    for row in rows:
        name = row["name"]
        known_polys = source.polynomials(row)
        atlas = source.knotinfo_braid(row)
        source.check_polys(atlas, known_polys)
        vogel = source.braid(Link(name).braid_word())
        reflected = [vogel[0], [-g for g in vogel[1]]]
        choices = [("as_printed", vogel), ("reflected", reflected)]
        matches = [(flag, b) for flag, b in choices if source.jones_vector(b) == known_polys["jones"]]
        if len(matches) == 1:
            alignment, chosen = matches[0]
        elif matches:
            alignment = "both_match"
            chosen = vogel
        else:
            alignment = "neither_matches"
            chosen = vogel
        confirmed = len(matches) == 1 or (len(matches) == 2 and row["symmetry_type"] == "fully amphicheiral")
        if confirmed:
            source.check_polys(chosen, known_polys)
        positives.append(dict(
            id="hold-positive-" + name, names=[name, name], family="holdout_positive",
            expected="equivalent" if confirmed else "ambiguous",
            pair=[atlas, chosen], vogel_as_printed=vogel,
            dt_source=lookup_DT_code_by_name(name), symmetry_type=row["symmetry_type"],
            polynomials=known_polys, mirror_alignment=alignment,
            sources=[source.KNOTINFO, source.SPHEROGRAM],
        ))
    negatives = []
    for i, p in enumerate(positives):
        q = positives[(i+1) % len(positives)]
        a, b = p["names"][0], q["names"][0]
        negatives.append(dict(
            id=f"hold-shift-{a}-{b}", names=[a, b], family="holdout_shift",
            expected="inequivalent", pair=[p["pair"][0], q["pair"][1]],
        ))
    return positives + negatives


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    cases = generate()
    path = HERE / "cases.json"
    if args.write:
        path.write_text(json.dumps(cases, indent=2) + "\n")
    elif json.loads(path.read_text()) != cases:
        raise ValueError("reconstructed input data differ")


if __name__ == "__main__":
    main()
