"""Verified marked-exterior comparison for oriented one-component braid closures.

Run "python compare.py --help" for the batch discovery and replay interfaces.
SnapPy must be installed in a SageMath-compatible Python.
"""
import argparse
import collections
import hashlib
import importlib.metadata
import json
import multiprocessing
from pathlib import Path
import platform
import random
import resource
import statistics
import sys
import time

ALGORITHM = "snappy-verified-signed-canonical-v1"
MARKINGS = dict(decorated=True, ignore_cusp_ordering=False, ignore_curves=False,
                ignore_curve_orientations=False, ignore_filling_orientations=False,
                ignore_orientation=False)
NS = 1_000_000_000


class CertificateMismatch(ValueError):
    """The independently reproduced evidence disagrees with the saved claim."""


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def validate_braid(braid):
    if not isinstance(braid, list) or len(braid) != 2:
        raise ValueError("expected [strand_count, signed_generators]")
    n, word = braid
    if type(n) is not int or n < 1 or not isinstance(word, list):
        raise ValueError("invalid braid size or word")
    if any(type(i) is not int or not 1 <= abs(i) < n for i in word):
        raise ValueError("invalid generator index")
    perm = list(range(n))
    for i in word:
        j = abs(i) - 1
        perm[j], perm[j + 1] = perm[j + 1], perm[j]
    seen = set()
    j = 0
    while j not in seen:
        seen.add(j)
        j = perm[j]
    if len(seen) != n:
        raise ValueError("closure has more than one component")
    if not word:
        raise ValueError("empty one-strand braid is the non-hyperbolic unknot")
    # For a knot closure every strand must participate, so the public
    # Spherogram constructor infers precisely the supplied strand count.
    if max(map(abs, word)) + 1 != n:
        raise ValueError("inferred strand count differs")
    return word


def canonical(braid):
    import snappy
    word = validate_braid(braid)
    link = snappy.Link(braid_closure=word)
    if len(link.link_components) != 1:
        raise ValueError("expected a knot diagram")
    m = link.exterior()
    if m.num_cusps() != 1 or not m.is_orientable() or not m.cusp_info(0)["complete?"]:
        raise ValueError("expected an orientable, one-cusped, unfilled knot exterior")
    # Never substitute an unverified canonical triangulation here.
    tri = m.canonical_retriangulation(verified=True)
    if tri is None:
        raise ValueError("canonical verification did not produce a triangulation")
    sig = tri.triangulation_isosig(**MARKINGS)
    if not isinstance(sig, str) or not sig or "_" not in sig:
        raise ValueError("missing peripheral decoration")
    return tri, sig


def cusp_matrices(a, b):
    mats = []
    for iso in a.isomorphisms_to(b):
        if list(iso.cusp_images()) != [0] or len(iso.cusp_maps()) != 1:
            raise ValueError("unexpected one-cusp map")
        m = iso.cusp_maps()[0]
        mats.append([[int(m[i, j]) for j in range(2)] for i in range(2)])
    return sorted(mats)


def classify(match):
    return "equivalent" if match else "inequivalent"


def solve(case, saved, mode):
    import snappy
    pair = case["pair"]
    if len(pair) != 2:
        raise ValueError("expected exactly two braids")
    digest = hashlib.sha256(encoded(pair)).hexdigest()
    seed = int.from_bytes(hashlib.sha256((mode + digest).encode()).digest()[:4], "big") % (2**31)
    random.seed(seed)
    snappy.set_rand_seed(seed)
    timings = []
    tris, signatures = [], []
    for braid in pair:
        start = time.perf_counter_ns()
        tri, sig = canonical(braid)
        timings.append((time.perf_counter_ns() - start) / NS)
        tris.append(tri)
        signatures.append(sig)
    result = classify(signatures[0] == signatures[1])
    cert = {"algorithm": ALGORITHM, "id": case["id"], "input_sha256": digest,
            "signatures": signatures, "decision": result}
    row = {"decision": result, "seed": seed, "side_seconds": timings,
           "canonical_tetrahedra": [t.num_tetrahedra() for t in tris]}
    if mode == "discover":
        row["certificate"] = cert
    else:
        start = time.perf_counter_ns()
        matrices = cusp_matrices(*tris)
        row["enumeration_seconds"] = (time.perf_counter_ns() - start) / NS
        row["cusp_matrices"] = matrices
        # An identity matrix has determinant +1 on the oriented boundary.
        # For a one-cusped connected oriented 3-manifold the extension
        # therefore preserves ambient orientation too.
        if result != classify([[1, 0], [0, 1]] in matrices):
            raise CertificateMismatch("signed cusp maps disagree with decorated signatures")
        if saved != cert:
            raise CertificateMismatch("missing certificate or differing input hash, metadata, or signatures")
        row["verified"] = True
    return row


def task(writer, case, cert, mode):
    start = time.perf_counter_ns()
    try:
        answer = solve(case, cert, mode)
    except CertificateMismatch as exc:
        answer = {"decision": "unknown", "verification_error": str(exc)}
    except Exception as exc:
        answer = {"decision": "unknown", "error": f"{type(exc).__name__}: {exc}"}
    answer["compute_seconds"] = (time.perf_counter_ns() - start) / NS
    answer["maxrss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    writer.send(answer)
    writer.close()


def run_case(ctx, case, cert, mode, deadline):
    start = time.perf_counter_ns()
    reader, writer = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=task, args=(writer, case, cert, mode))
    proc.start()
    writer.close()
    try:
        if reader.poll(deadline):
            try:
                answer = reader.recv()
            except EOFError:
                answer = {"decision": "unknown", "error": "worker exited without a result"}
        else:
            answer = {"decision": "unknown", "error": "deadline exceeded"}
    finally:
        reader.close()
        proc.join(timeout=0.2)
        if proc.is_alive():
            proc.kill()
            proc.join()
    answer["wall_seconds"] = (time.perf_counter_ns() - start) / NS
    return {"id": case["id"], **answer}


def read_cases(paths):
    cases = [case for path in paths for case in json.loads(path.read_text())]
    ids = [case["id"] for case in cases]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate input case IDs")
    return cases


def read_certs(path):
    certs = {}
    for line in path.read_text().splitlines():
        record = json.loads(line)
        key = record["id"]
        if key in certs:
            raise ValueError("duplicate certificate ID")
        certs[key] = record
    return certs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("discover", "replay"))
    p.add_argument("--cases", type=Path, nargs="+", required=True, help="JSON arrays of case records")
    p.add_argument("--outdir", type=Path, required=True)
    p.add_argument("--timeout", type=float, default=30, help="seconds per case, including both exteriors")
    args = p.parse_args()
    start = time.perf_counter_ns()
    import snappy
    from snappy.sage_helper import _within_sage
    if not _within_sage:
        raise SystemExit("Verified canonical retriangulation requires SageMath-compatible arithmetic.")
    startup = (time.perf_counter_ns() - start) / NS
    cases = read_cases(args.cases)
    out = args.outdir
    out.mkdir(parents=True, exist_ok=True)
    cert_path = out / "certificates.jsonl"
    saved = read_certs(cert_path) if args.mode == "replay" else {}
    if set(saved).difference(case["id"] for case in cases):
        raise ValueError("certificate IDs missing from input")
    # Every pair gets a fresh child of the import-only parent. No discovered
    # triangulation or result from another pair is accessible to that child.
    ctx = multiprocessing.get_context("fork")
    rows = []
    phase = "discovery" if args.mode == "discover" else "replay"
    certout = cert_path.open("w") if args.mode == "discover" else None
    try:
        with (out / (phase + ".jsonl")).open("w") as log:
            for case in cases:
                row = run_case(ctx, case, saved.get(case["id"]), args.mode, args.timeout)
                cert = row.pop("certificate", None)
                if cert is not None:
                    certout.write(encoded(cert).decode() + "\n")
                    certout.flush()
                log.write(encoded(row).decode() + "\n")
                log.flush()
                rows.append(row)
    finally:
        if certout is not None:
            certout.close()
    distributions = {}
    for name in ("snappy", "spherogram", "sagemath-standard", "passagemath-modules"):
        try:
            distributions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            pass
    from sage.version import version as sage_version
    distributions["sage.version"] = sage_version
    decisive = [r for r in rows if r["decision"] != "unknown"]
    expected = {c["id"]: c.get("expected") for c in cases}
    mismatches = [r["id"] for r in decisive if expected[r["id"]] not in (None, r["decision"])]
    times = [r["compute_seconds"] for r in decisive]
    summary = {"phase": phase, "python": sys.version, "packages": distributions,
               "system": platform.platform(), "import_seconds": startup,
               "timeout_seconds": args.timeout, "n": len(rows),
               "decisions": dict(collections.Counter(r["decision"] for r in rows)),
               "mismatches_to_labels": mismatches, "sum_wall_seconds": sum(r["wall_seconds"] for r in rows),
               "median_decisive_compute_seconds": statistics.median(times) if times else None}
    (out / (phase + "_summary.json")).write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    if mismatches or (args.mode == "replay" and any(r["decision"] == "unknown" and (r["id"] in saved or "verification_error" in r) for r in rows)):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
