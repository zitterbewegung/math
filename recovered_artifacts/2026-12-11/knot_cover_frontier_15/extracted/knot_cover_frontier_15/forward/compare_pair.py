"""Find or replay a certificate for two oriented knot closures."""

import argparse
import hashlib
import json
import math
import multiprocessing
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "engine"))
from bracket_certify import validate


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def run_local(pair, saved, args):
    from benchmark import guarded, timed_replay, timed_solve

    if saved is None:
        row = guarded(timed_solve, (pair, False, args.limit), args.timeout)
        cert = row.get("certificate")
        if row["status"] == "solved" and cert:
            return cert["verdict"], cert
    else:
        row = guarded(timed_replay, (pair, saved), args.timeout)
        if row["status"] == "verified":
            return row["verdict"], saved
    raise RuntimeError(row.get("error") or row["status"])


def run_geometry(pair, saved, args):
    from hyper.compare import ALGORITHM, run_case

    if saved is not None and (saved.get("algorithm") != ALGORITHM
                              or not isinstance(saved.get("id"), str)):
        raise ValueError("unrecognized geometry certificate")
    case = {"id": saved["id"] if saved is not None else digest(pair), "pair": pair}
    mode = "replay" if saved is not None else "discover"
    row = run_case(multiprocessing.get_context("fork"), case, saved, mode, args.timeout)
    if row["decision"] == "unknown":
        raise RuntimeError(row.get("error", "geometry comparison inconclusive"))
    if saved is not None and row.get("verified") is not True:
        raise RuntimeError("geometry replay returned without verification")
    return row["decision"], saved if saved is not None else row["certificate"]


def write_certificate(path, cert):
    # Atomic replacement keeps a previous certificate intact on write failure.
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        temporary = Path(tmp.name)
        try:
            json.dump(cert, tmp, allow_nan=False, indent=2)
            tmp.write("\n")
            tmp.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples (from the extracted directory)
  python compare_pair.py pair.json --backend local --certificate proof.json
  python compare_pair.py pair.json --backend local --verify proof.json
  sage -python compare_pair.py pair.json --backend geometry --certificate geo.json
  sage -python compare_pair.py pair.json --backend geometry --verify geo.json

Both backends use a separate worker and require fork (Linux/macOS). Geometry
requires SnapPy in SageMath. Exit 0 means a verdict, 1 means the worker could
not produce or verify one, and 2 means a usage, input or output error.
Only a JSON summary goes to stdout. Saved files contain native certificates.""")
    parser.add_argument("pair", type=Path, help="JSON array of two [strand count, signed word] braids")
    parser.add_argument("--backend", choices=("local", "geometry"), default="local")
    files = parser.add_mutually_exclusive_group()
    files.add_argument("--certificate", type=Path, help="write a discovered certificate to this file")
    files.add_argument("--verify", type=Path, help="replay the native certificate in this file")
    parser.add_argument("--timeout", type=float, default=30, help="wall deadline per worker in seconds (default 30)")
    parser.add_argument("--limit", type=int, default=1000, help="local fallback search iterations (default 1000)")
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0 or args.limit < 0:
        parser.error("--timeout must be finite and positive and --limit must be nonnegative")

    summary = {"backend": args.backend, "operation": "replay" if args.verify else "discover"}
    try:
        if args.certificate and args.certificate.resolve() == args.pair.resolve():
            raise ValueError("the certificate output path must differ from the input pair")
        pair = json.loads(args.pair.read_text(encoding="utf-8"))
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("expected a JSON array of exactly two braids")
        for braid in pair:
            if not isinstance(braid, list) or len(braid) != 2:
                raise ValueError("expected [strand count, signed word] for each braid")
            validate(braid)
        input_hash = summary["input_sha256"] = digest(pair)
        saved = None
        if args.verify:
            saved = json.loads(args.verify.read_text(encoding="utf-8"))
            if not isinstance(saved, dict):
                raise ValueError("expected a certificate object")
            # Local certificates embed the complete pair. Geometry certificates
            # record its SHA-256. Check either binding before starting a worker.
            bound_hash = digest(saved.get("pair")) if args.backend == "local" else saved.get("input_sha256")
            if bound_hash != input_hash:
                raise ValueError("the certificate belongs to a different input or backend")

        run = run_local if args.backend == "local" else run_geometry
        verdict, cert = run(pair, saved, args)
        if verdict not in ("equivalent", "inequivalent"):
            raise RuntimeError("backend returned no verdict")
        if args.certificate:
            write_certificate(args.certificate, cert)
            summary["certificate_file"] = str(args.certificate)
        summary.update(status="verified" if saved is not None else "found", verdict=verdict,
                       method=cert.get("method") or cert.get("algorithm"))
        code = 0
    except (RuntimeError, ImportError) as err:
        summary.update(status="unknown", reason=str(err))
        code = 1
    except (OSError, ValueError) as err:
        summary.update(status="error", reason=str(err))
        code = 2
    print(json.dumps(summary, allow_nan=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
