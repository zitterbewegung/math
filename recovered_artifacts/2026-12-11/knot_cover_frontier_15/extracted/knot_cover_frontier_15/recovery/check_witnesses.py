"""Independently replay the saved positive proofs. No Sage or SnapPy required."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "diagram")]
from bridge_check import verify
from lift import validate
from markov.supplement import replay as replay_markov
from transport import replay as replay_transport


def rows(path):
    return [json.loads(x) for x in path.read_text().splitlines()]


def require(ok):
    if not ok:
        raise ValueError("certificate replay failed")


def check():
    all_cases = json.loads((HERE.parent / "forward/data/combined.json").read_text())
    pairs = {c["id"]:c["pair"] for c in all_cases}
    required = {c["id"] for c in all_cases if c["expected"]=="equivalent"}
    diagrams = set()
    for row in rows(HERE / "diagram/positives.jsonl"):
        require(verify(pairs[row["id"]], row["certificate"]))
        diagrams.add(row["id"])
    braids = set()
    for row in rows(HERE / "transport.jsonl"):
        if row["cert"] is not None:
            require(replay_transport(pairs[row["id"]],row["cert"])=="equivalent")
            braids.add(row["id"])
    for row in json.loads((HERE / "markov/certificates.json").read_text()):
        validate(pairs[row["id"]])
        require(replay_markov(pairs[row["id"]],row["certificate"])=="equivalent")
        braids.add(row["id"])
    if braids != required or diagrams != required:
        raise ValueError("saved witnesses do not cover exactly the stated positive pairs")
    other = json.loads((HERE / "validation/cases.json").read_text())
    hold = {c["id"]:c["pair"] for c in other}
    positives = {c["id"] for c in other if c["expected"]=="equivalent"}
    found = set()
    for r in rows(HERE / "validation/diagram_independent.jsonl"):
        if r["certificate"] is not None:
            require(verify(hold[r["id"]],r["certificate"]))
            found.add(r["id"])
    fixed = len(found)
    for r in rows(HERE / "validation/probe_9_5.jsonl"):
        if r["cert"] is not None:
            require(verify(hold[r["id"]],r["cert"]))
            found.add(r["id"])
    if found != positives:
        raise ValueError("extended holdout proof set differs from the expected positive set")
    print(f"{len(braids)} braid proofs and {len(diagrams)} diagram proofs cover the same {len(required)} pairs.")
    print(f"Fresh panel: {fixed} fixed-setting proofs, {len(found)-fixed} subsequent recovery.")


if __name__ == "__main__":
    check()
