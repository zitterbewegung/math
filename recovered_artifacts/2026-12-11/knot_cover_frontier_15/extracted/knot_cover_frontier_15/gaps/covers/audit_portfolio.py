"""Independently reconstruct every cover witness in the extended portfolio logs."""

from hashlib import sha256
from pathlib import Path
from time import perf_counter
import argparse
import json
import raw_replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    base = Path(__file__).resolve().parent.parent
    root = base.parent
    pairs = {r["id"]: r["pair"] for file in (
        root / "forward/data/combined.json", base / "holdout/cases.json",
        base / "holdout/remaining/cases.json", root / "recovery/validation/cases.json",
        root / "recovery/original85.json") for r in json.loads(file.read_text())}
    reports, digests = [], {}
    for log in sorted((base / "results/extended").glob("*.jsonl")):
        payload = log.read_bytes()
        digests[log.name] = sha256(payload).hexdigest()
        for line in payload.splitlines():
            row = json.loads(line)
            wrapped = row["discovery"]["certificate"]
            if not wrapped or wrapped.get("method") != "cover-homology":
                continue
            cert = wrapped["witness"]
            pair = pairs[row["id"]]
            t = perf_counter()
            valid = raw_replay.replay(pair, cert)
            reports.append({"id": row["id"], "file":log.name, "degree":cert["separating_degree"],
                            "raw_replay":valid, "raw_replay_s":perf_counter()-t})
    deep_data = (base / "results/deep.jsonl").read_bytes()
    digests["../deep.jsonl"] = sha256(deep_data).hexdigest()
    for line in deep_data.splitlines():
        row = json.loads(line)
        cert = row["cert"]
        pair = pairs[row["id"]]
        t = perf_counter()
        valid = raw_replay.replay(pair, cert)
        reports.append({"id":row["id"], "file":"deep.jsonl", "degree":cert["separating_degree"],
                        "raw_replay":valid,"raw_replay_s":perf_counter()-t})
    print("replayed",len(reports),"cover certificates",flush=True)
    valid = all(r["raw_replay"] for r in reports)
    args.output.write_text(json.dumps({"sources_sha256":digests,"verified_all":valid,
                                       "runs":reports},indent=2)+"\n")
    if not valid:
        raise SystemExit("independent verification failed")


if __name__ == "__main__":
    main()
