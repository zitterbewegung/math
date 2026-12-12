"""Replay the five archived extended-portfolio panels and the separate torus control."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from recovery.portfolio import replay


# Pin the original input manifests independently of the archived solver output.
# The panel lengths also establish the denominator before checking any results.
MANIFESTS = {
    "main": ("forward/data/combined.json", 55, "d5a14aaab388ed1d816c8808d320818ab25d3612ab8175657f278f8268b446a1"),
    "earlier": ("recovery/validation/cases.json", 20, "a8a81b2979e6a8b1c8232a5b36d03575c0bf715bdbe63e2712db2a69f6e2cee3"),
    "fresh": ("gaps/holdout/cases.json", 30, "e2e396f33f40904dc81d00f79bedb09ce64960caad2e6c72f869b332cf243b58"),
    "remaining": ("gaps/holdout/remaining/cases.json", 162, "cc94a1bc2b1978fb231b1601aab7e6695454a7580dc4c42683058de96fec11ca"),
    "regression": ("recovery/original85.json", 85, "a733289252286ddad1aee098da20e716cd53f285c4d4552ee41666d0493bc8c6"),
}
TORUS_DIGEST = "b2fc41bbca7253d446cbdec1551b655e0a1016dd5cc5841209f97eb2e6d1838e"


def original(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"{path}: original input SHA-256 differs")
    return json.loads(data)


def index_by_id(rows, label):
    indexed = {}
    for row in rows:
        key = row["id"]
        if not isinstance(key, str) or not key or key in indexed:
            raise ValueError(f"{label}: invalid or duplicate ID {key!r}")
        indexed[key] = row
    return indexed


def verify_panel(panel, inputs, results):
    cases = index_by_id(inputs, f"{panel} manifest")
    records = index_by_id(results, f"{panel} results")
    if cases.keys() != records.keys():
        missing = sorted(cases.keys() - records.keys())
        extra = sorted(records.keys() - cases.keys())
        raise ValueError(f"{panel}: missing IDs {missing}, unexpected IDs {extra}")

    verdicts = Counter()
    for key, case in cases.items():
        row = records[key]
        expected = case["expected"]
        discovery = row["discovery"]
        archived_replay = row["replay"]
        if (row["arm"] != "after" or row["family"] != case["family"] or row["expected"] != expected
                or discovery["verdict"] != expected or not isinstance(discovery["certificate"], dict)
                or not isinstance(archived_replay, dict) or archived_replay.get("status") != "verified"
                or archived_replay.get("verdict") != expected):
            raise ValueError(f"{panel}/{key}: inconsistent or absent archived decision")
        try:
            verdict = replay(case["pair"], discovery["certificate"])
        except Exception as exc:
            raise ValueError(f"{panel}/{key}: certificate replay failed") from exc
        if verdict != expected:
            raise ValueError(f"{panel}/{key}: replay returned {verdict!r}, expected {expected!r}")
        verdicts[verdict] += 1
    return set(cases), verdicts


def main():
    results = HERE / "results"
    seen = set()
    totals = Counter()
    for panel, (path, expected_count, digest) in MANIFESTS.items():
        cases = original(ROOT / path, digest)
        if len(cases) != expected_count:
            raise ValueError(f"{panel}: expected {expected_count} manifest entries")
        lines = (results / "extended" / f"{panel}.jsonl").read_text().splitlines()
        ids, verdicts = verify_panel(panel, cases, map(json.loads, lines))
        overlap = ids & seen
        if overlap:
            raise ValueError(f"{panel}: IDs duplicated across panels {sorted(overlap)}")
        seen.update(ids)
        totals.update(verdicts)
        print(f"{panel}: replayed {len(ids)} certificates", flush=True)

    torus = original(results / "torus_control.json", TORUS_DIGEST)
    torus_certificate = json.loads((results / "torus_solver_certificate.json").read_text())
    if replay(torus["pair"], torus_certificate) != "inequivalent":
        raise ValueError("Torus control: expected inequivalent")
    print(f"Validated {len(seen)} archived comparisons "
          f"({totals['equivalent']} equivalent, {totals['inequivalent']} inequivalent) "
          "and the separate torus control.")


if __name__ == "__main__":
    main()
