"""Reproduce the signed four-braid pairs and combined external benchmark."""
import argparse
import json
from pathlib import Path

from alternate.verify_published import aligned_rows

ROOT = Path(__file__).resolve().parent


def make_cases():
    pairs = []
    for row in aligned_rows():
        pairs.append({"id":"exchange-"+row["knot"], "family":"published_exchange",
                      "label":row["knot"], "expected":"equivalent", "pair":row["pair"]})
    a = json.loads((ROOT / "data/cases.json").read_text())
    combined = a + pairs
    if len(set(row["id"] for row in combined)) != len(combined):
        raise ValueError("duplicate case IDs")
    return [(ROOT / "alternate/exchange_benchmark.json", pairs), (ROOT / "data/combined.json", combined)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    for path, rows in make_cases():
        if args.write:
            path.write_text(json.dumps(rows,indent=1)+"\n")
        elif rows != json.loads(path.read_text()):
            raise ValueError(f"case list mismatch in {path}")
        print(f"{path.name}: {len(rows)} pairs")
