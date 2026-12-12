"""Stratified lookup of closed braids against the entire prime table through 15.

Generate once with --run; --final adds a score using the released census database.
The default independently checks the stored presentation transforms and scores.
Use --rebuild to regenerate signed query inputs from their DT source.
"""
import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from random import Random
import sqlite3
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from extension13.catalog.lookup import DB, Table
from gaps.covers.cover_homology import normalize

STRATA = [(13, "a", 4878), (13, "n", 5110), (14, "a", 19536),
          (14, "n", 27436), (15, "a", 85263), (15, "n", 168030)]
SAMPLE_SEED = 13041503
WORD_SEED = 793169
PROTOCOL = {
    "strata": STRATA, "names_per_stratum": 3, "name_seed": SAMPLE_SEED, "word_seed": WORD_SEED,
    "selection": "Sample three labels without replacement from each numeric HT stratum in the fixed "
                 "order 13a,13n,14a,14n,15a,15n. The sampler uses only the stratum sizes.",
    "presentation": "Retrieve each signed alpha DT with crossing flips from Spherogram and use Vogel's "
                    "algorithm to form an oriented braid. For the direct and reflected braid words, "
                    "apply one Markov stabilization of opposite signs and then a nontrivial cyclic rotation. "
                    "Only the resulting strand count and word enter the lookup.",
    "scope": "The same cumulative 313,230-name table through 15 crossings for every input. "
             "The cover spectrum preserves an unmarked knot-exterior name up to mirror and reversal.",
    "scoring": "Correct inclusion and unique expected name. The two handedness variants of each name "
               "are paired controls; 36 presentations represent 18 independently drawn names.",
}


def compact(item):
    return json.dumps(item, separators=(",", ":"), sort_keys=True).encode()


def digest_file(path):
    with path.open("rb") as stream:
        h = sha256()
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
        return h.hexdigest()


def select():
    rng = Random(SAMPLE_SEED)
    return [(n, kind, f"{n}{kind}_{i}") for n, kind, size in STRATA
            for i in rng.sample(range(1, size+1), 3)]


def generate():
    from spherogram import Link
    from spherogram.links.links_base import lookup_DT_code_by_name
    rng = Random(WORD_SEED)
    samples = []
    for ordinal, (n, kind, name) in enumerate(select()):
        dt_id = "K" + name.replace("_", "")
        code = lookup_DT_code_by_name(dt_id)
        if not code:
            raise ValueError(f"missing frozen input {name}")
        diagram = Link("DT: " + code)
        if len(diagram.crossings) != n or len(diagram.link_components) != 1:
            raise ValueError(f"DT size or component count mismatch for {name}")
        source_word = list(map(int, diagram.braid_word()))
        width = 1 + max(map(abs, source_word))
        variants = []
        for handedness, factor in (("direct", 1), ("reflected", -1)):
            sign = factor * (1 if ordinal % 2 == 0 else -1)
            stabilized = [factor*g for g in source_word] + [sign*width]
            cut = rng.randrange(1,len(stabilized))
            query = [width+1, stabilized[cut:] + stabilized[:cut]]
            variants.append(dict(handedness=handedness, stabilization_sign=sign, rotate=cut, query=query))
        samples.append(dict(name=name, crossing=n, alternating=(kind=="a"), dt_id=dt_id,
                            signed_alpha_dt=code, vogel=[width,source_word], variants=variants))
    validate_inputs(samples)
    return samples


def validate_inputs(samples):
    if [s["name"] for s in samples] != [name for _, _, name in select()]:
        raise ValueError("selection differs from frozen seed")
    keys = set()
    for sample in samples:
        width, original = sample["vogel"]
        if [r["handedness"] for r in sample["variants"]] != ["direct", "reflected"]:
            raise ValueError("missing signed variant")
        for r in sample["variants"]:
            n, word = r["query"]
            normalize([r["query"], r["query"]])
            if n != width+1 or not 1 <= r["rotate"] < len(word) or r["stabilization_sign"] not in (-1,1):
                raise ValueError("invalid recorded transformation")
            # Undo cyclic conjugation, destabilize, then independently compare the source braid.
            restored = word[-r["rotate"]:] + word[:-r["rotate"]]
            if restored.pop() != r["stabilization_sign"]*width:
                raise ValueError("stabilization witness fails")
            factor = 1 if r["handedness"]=="direct" else -1
            if [factor*g for g in restored] != original:
                raise ValueError("transformation does not reach the source")
            keys.add(compact(r["query"]))
    if len(keys) != 36:
        raise ValueError("expected 36 distinct queries")


def score(rows):
    def group(sample):
        results = [v for s in sample for v in s["variants"]]
        return dict(names=len(sample), presentations=len(results), correct_inclusions=sum(
            r["expected_in_candidates"] for r in results),
            correct_singletons=sum(r["unique_expected"] for r in results),
            names_with_both_correct_singletons=sum(all(v["unique_expected"] for v in s["variants"]) for s in sample),
            names_with_equal_mirror_candidates=sum(s["variants"][0]["result"]["candidates"] ==
                                                   s["variants"][1]["result"]["candidates"] for s in sample),
            largest_candidate_set=max(len(v["result"]["candidates"]) for v in results),
            final_degree_histogram=dict(sorted(Counter(str(v["result"]["trace"][-1]["degree"])
                                     if v["result"]["trace"] else "none" for v in results).items())),
            median_lookup_s=median(v["seconds"] for v in results), total_lookup_s=sum(v["seconds"] for v in results))
    strata = {f"{n}{k}":group([s for s in rows if s["crossing"]==n and s["alternating"]==(k=="a")])
              for n,k,_ in STRATA}
    return dict(overall=group(rows), strata=strata)


def evaluate(samples, source):
    with TemporaryDirectory() as working:
        # The online-backup API fixes a single read snapshot and releases the writer's WAL.
        snapshot = Path(working) / "snapshot.sqlite"
        src = sqlite3.connect(source.resolve().as_uri()+"?mode=ro",uri=True)
        dest = sqlite3.connect(snapshot)
        try:
            src.backup(dest)
        finally:
            dest.close()
            src.close()
        table = Table(15,snapshot)
        try:
            row_count = table.connection.execute("select count(*) from knots where crossings<=15").fetchone()[0]
            if row_count != 313230:
                raise ValueError("incomplete candidate name roster")
            coverage = {str(d):table.connection.execute(f"select count(d{d}) from knots").fetchone()[0]
                        for d in table.degrees}
            rows = []
            for s in samples:
                variants = []
                for v in s["variants"]:
                    t = perf_counter()
                    result = table.query(v["query"])
                    elapsed = perf_counter()-t
                    names = result["candidates"]
                    variants.append(dict(handedness=v["handedness"], result=result, seconds=elapsed,
                                         expected_in_candidates=s["name"] in names, unique_expected=names==[s["name"]]))
                rows.append(dict(name=s["name"], crossing=s["crossing"], alternating=s["alternating"], variants=variants))
        finally:
            table.connection.close()
        return dict(snapshot_backup_sha256=digest_file(snapshot), roster=row_count, indexed_degree_counts=coverage,
                    scores=score(rows), rows=rows)


def audit(record):
    samples = record["sources"]
    validate_inputs(samples)
    if record["source_sha256"] != sha256(compact(samples)).hexdigest():
        raise ValueError("source fingerprint mismatch")
    for run in record["snapshots"].values():
        if [r["name"] for r in run["rows"]] != [s["name"] for s in samples] or run["scores"] != score(run["rows"]):
            raise ValueError("score or roster mismatch")
        for r in run["rows"]:
            for v in r["variants"]:
                names = v["result"]["candidates"]
                if (v["expected_in_candidates"] != (r["name"] in names)
                        or v["unique_expected"] != (names==[r["name"]])):
                    raise ValueError("score differs from returned candidate names")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--run",action="store_true")
    mode.add_argument("--final",action="store_true",help="rescore identical frozen braids on the released database")
    mode.add_argument("--rebuild",action="store_true",help="regenerate sources and verify equality")
    p.add_argument("--database",type=Path,default=DB)
    p.add_argument("--output",type=Path,default=HERE/"upper_queries.json")
    args = p.parse_args()
    if args.run:
        sources = generate()
        record = dict(protocol=PROTOCOL, packages={k:version(k) for k in ("regina","spherogram","snappy-15-knots")},
                      sources=sources,source_sha256=sha256(compact(sources)).hexdigest(),snapshots={})
    else:
        record = json.loads(args.output.read_bytes())
    if args.rebuild and record["sources"]!=generate():
        raise ValueError("DT-derived presentations differ from the archive")
    if args.run or args.final:
        label = "final" if args.final else "initial"
        record["snapshots"][label] = evaluate(record["sources"],args.database)
        audit(record)
        pending = args.output.with_suffix(".tmp")
        pending.write_text(json.dumps(record, separators=(",",":"))+"\n")
        pending.replace(args.output)
    audit(record)
    print(json.dumps({k:v["scores"]["overall"] for k,v in record["snapshots"].items()},indent=2))


if __name__=="__main__":
    main()
