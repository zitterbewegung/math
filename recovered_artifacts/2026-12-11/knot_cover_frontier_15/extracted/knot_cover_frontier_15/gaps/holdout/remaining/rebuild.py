"""Reconstruct all remaining twelve-crossing Alexander–Jones ties and check each input word."""
import argparse
from collections import Counter
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build as source


def save(name, data, write):
    path = HERE / name
    serialized = json.dumps(data, indent=2) + "\n"
    if write:
        path.write_text(serialized)
    elif path.read_text() != serialized:
        raise ValueError(f"Reconstructed {name} differs from archive")


def sweep(write):
    for dist, required in source.PINS.items():
        if version(dist) != required:
            raise RuntimeError(f"{dist}=={required} required")
    protocol = source.read(HERE / "protocol.json")
    prior_path = HERE.parent / "selection.json"
    if hashlib.sha256(prior_path.read_bytes()).hexdigest() != protocol["source_selection_sha256"]:
        raise ValueError("Parent selection checksum differs")
    rows = source.census_rows()
    table = source.selection(rows)
    all_ties = [list(pair) for pair in table["all_negative_pairs"]]
    head = source.read(prior_path)["negatives"]
    tail = protocol["names"]
    if len(head) != 20 or len(tail) != 162 or all_ties != head + tail:
        raise ValueError("The disjoint concatenation of both panels must recover the complete ordered enumeration")
    cases = source.generate(rows, {"negatives": tail, "positives": []})
    for row in cases:
        row["family"] = "remaining_twelve_crossing_tie"
    save("cases.json", cases, write)
    audit = source.verify(cases)
    save("polynomial_audit.json", audit, write)
    shared_names = sorted({name for pair in tail for name in pair} & {name for pair in head for name in pair},
                          key=source.knot_order)
    distinct_braids = {json.dumps(b) for row in cases for b in row["pair"]}
    classes = Counter(tuple(tuple(row["polynomials"][k]) for k in ("alexander", "jones")) for row in cases)
    summary = {
        "eligible_pairs_at_12_crossings": len(all_ties), "earlier_pairs": len(head),
        "remaining_pairs": len(tail), "alternating_pairs": sum(a.startswith("12a_") and b.startswith("12a_") for a,b in tail),
        "nonalternating_pairs": sum(a.startswith("12n_") and b.startswith("12n_") for a,b in tail),
        "distinct_names": len({name for pair in tail for name in pair}),
        "distinct_literal_braids": len(distinct_braids),
        "distinct_polynomial_vectors_in_extension": len(classes),
        "shared_names_with_first_twenty_pairs": shared_names,
        "maximum_strand_count": max(b[0] for row in cases for b in row["pair"]),
        "maximum_word_length": max(len(b[1]) for row in cases for b in row["pair"]),
        "direct_checks_of_endpoint_occurrences": len(audit)*2,
        "all_vectors_match": all(all(row["matches_catalogue"]) for row in audit),
        "cases_sha256": hashlib.sha256((HERE / "cases.json").read_bytes()).hexdigest(),
    }
    save("summary.json", summary, write)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    sweep(parser.parse_args().write)
