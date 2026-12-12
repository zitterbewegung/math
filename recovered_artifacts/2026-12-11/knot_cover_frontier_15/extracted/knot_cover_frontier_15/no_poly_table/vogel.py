"""Blind table lookups on direct and sign-negated independently sourced Vogel braids."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
ARCHIVE = HERE / "vogel_results.json"
SEED = 872041609
FROZEN = [
    "10_52", "10_57", "10_165", "10_126",
    "11a_311", "11a_230", "11n_54", "11n_106",
    "12a_246", "12a_279", "12n_595", "12n_451",
]
PRIOR_PANELS = [
    "gaps/holdout/cases.json", "gaps/holdout/remaining/cases.json",
    "forward/data/combined.json", "recovery/validation/cases.json", "no_poly_table/queries.json",
]
SIGNS = [("direct", 1), ("sign_negated", -1)]
PINS = {"database-knotinfo": "2026.11.2", "spherogram": "2.4.1", "snappy-manifolds": "1.4"}
SECONDS = 1.0


def filehash(path):
    return sha256(path.read_bytes()).hexdigest()


def exclusions():
    if all((ROOT / p).is_file() for p in PRIOR_PANELS):
        excluded = set()
        for p in PRIOR_PANELS:
            for row in json.loads((ROOT / p).read_bytes()):
                excluded.update(row.get("names", []))
                if row.get("expected_name"):
                    excluded.add(row["expected_name"])
        return sorted(excluded)
    # Allows a release without every historical benchmark to reproduce selection.
    return json.loads(ARCHIVE.read_bytes())["protocol"]["earlier_names_excluded"]


def diagram_input(name, crossing, alternating, dt_name):
    from spherogram import Link
    from spherogram.links.links_base import lookup_DT_code_by_name
    row = dict(name=name, crossing=crossing, alternating=alternating, dt_table_name=dt_name)
    try:
        code = lookup_DT_code_by_name(dt_name)
        if code is None:
            raise LookupError("DT code missing from Spherogram's table")
        row["dt_code"] = code
        diagram = Link("DT: " + code)
        if len(diagram.link_components) != 1 or len(diagram.crossings) != crossing:
            raise ValueError("DT diagram has unexpected crossings or component count")
        word = list(map(int, diagram.braid_word()))
        row["direct_braid"] = [1 + max(map(abs, word)), word]
    except Exception as exc:
        row["source_error"] = f"{type(exc).__name__}: {exc}"
    return row


def alias_input():
    """Recover the selected KnotInfo label from its independent HT table name."""
    import database_knotinfo
    path = Path(database_knotinfo.__file__).parent / "csv_data/knotinfo_data_complete.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        rows = csv.DictReader(handle, delimiter="|")
        item = next(r for r in rows if r["name"] == "10_165")
    alias = item["dt_name"].replace("n_", "n")
    return diagram_input(item["name"], int(item["crossing_number"]), item["alternating"] == "Y", alias)


def prepare():
    import database_knotinfo
    for package, pin in PINS.items():
        if version(package) != pin:
            raise RuntimeError(f"input generation requires {package}=={pin}")
    excluded = exclusions()
    blocked = set(excluded)
    source = Path(database_knotinfo.__file__).parent / "csv_data/knotinfo_data_complete.csv"
    strata = defaultdict(list)
    with source.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle, delimiter="|")
        header = next(reader)
        columns = [header.index(k) for k in ("name", "crossing_number", "alternating", "symmetry_type")]
        next(reader)
        for raw in reader:
            name, crossing, alternating, symmetry = [raw[k] for k in columns]
            if crossing in {"10", "11", "12"} and symmetry == "reversible" and name not in blocked:
                strata[int(crossing), alternating].append(name)
    rng = Random(SEED)
    selected = []
    sizes = {}
    for n in (10, 11, 12):
        for kind in ("Y", "N"):
            group = strata[n, kind]
            sizes[f"{n}-{kind}"] = len(group)
            selected.extend((name, n, kind == "Y") for name in rng.sample(group, 2))
    if [name for name, _, _ in selected] != FROZEN:
        raise ValueError("selection differs from the frozen names")
    inputs = []
    for name, crossing, alternating in selected:
        dt_name = name.replace("a_", "a").replace("n_", "n")
        inputs.append(diagram_input(name, crossing, alternating, dt_name))
    protocol = dict(selection="Seeded sample of two alternating then two nonalternating knots at each "
                    "of 10, 11, 12 crossings in KnotInfo CSV order, symmetry_type exactly reversible. "
                    "Exclude earlier benchmark names before sampling; no outcome-based replacement.",
                    seed=SEED, frozen_names=FROZEN, earlier_names_excluded=excluded,
                    prior_panel_paths=PRIOR_PANELS, eligible_stratum_sizes=sizes,
                    query_source="Spherogram literal DT code decoded to diagram, then Vogel braid_word(). "
                    "Both original and generatorwise sign-negated words are queried.",
                    source_packages=PINS, csv_sha256=filehash(source),
                    proof_seconds_per_candidate=SECONDS,
                    timing="The one-second candidate budget includes search and fresh proof replay. "
                    "Color counting and filtering precede that budget. Total query time includes both.",
                    polynomial_mirror_alignment=False, expected_names_used_only_for_scoring=True)
    return protocol, inputs


def run(inputs):
    from no_poly_table.search import KnotTable
    start = perf_counter()
    table = KnotTable()
    setup = perf_counter() - start
    rows = []
    for source in inputs:
        variants = []
        for label, sign in SIGNS:
            entry = dict(handedness=label)
            if "direct_braid" in source:
                n, word = source["direct_braid"]
                query = [n, [sign*g for g in word]]
                start = perf_counter()
                try:
                    # Neither name, DT code, crossing count nor sign label reaches lookup.
                    entry.update(table.lookup(query, seconds=SECONDS))
                except Exception as exc:
                    entry.update(query=query, status="error", error=f"{type(exc).__name__}: {exc}",
                                 match=None, total_seconds=perf_counter()-start)
            else:
                entry.update(status="source_missing", match=None)
            variants.append(entry)
        matched = [v["handedness"] for v in variants if v["match"] == source["name"]]
        rows.append(dict(source, variants=variants, matched_handedness=matched))
        print(source["name"], matched, [v["status"] for v in variants], flush=True)
    return setup, rows


def summarize(rows):
    variants = [v for r in rows for v in r["variants"]]
    counted = [v for v in variants if "total_seconds" in v]
    return dict(selected_names=len(rows), signed_queries=len(variants),
                held_out_names_with_verified_expected_match=sum(bool(r["matched_handedness"]) for r in rows),
                names_by_crossing={n:sum(bool(r["matched_handedness"]) for r in rows if r["crossing"]==int(n))
                                   for n in ("10","11","12")},
                expected_match_handedness=dict(Counter(s for r in rows for s in r["matched_handedness"])),
                query_status=dict(Counter(v["status"] for v in variants)),
                names_without_expected_match=[r["name"] for r in rows if not r["matched_handedness"]],
                source_missing=[r["name"] for r in rows if "source_error" in r],
                wrong_matches=[[r["name"],v["handedness"],v["match"]] for r in rows for v in r["variants"]
                               if v["match"] is not None and v["match"] != r["name"]],
                expected_candidate_retained=sum(r["name"] in v.get("candidates", [])
                                                for r in rows for v in r["variants"]),
                median_query_s=median(v["total_seconds"] for v in counted) if counted else None,
                total_query_s=sum(v["total_seconds"] for v in counted))


def check(archive):
    from no_poly_table.proof import replay
    index = {r["name"]:r["braid"] for r in json.loads((HERE/"index.json").read_bytes())["rows"]}
    expected = summarize(archive["rows"])
    if (expected != archive["summary"] or [r["name"] for r in archive["rows"]] != FROZEN or
            expected["signed_queries"] != 24):
        raise ValueError("inconsistent stored summary or missing variants")
    inputs = list(archive["rows"])
    if "source_crosswalk" in archive:
        extra = archive["source_crosswalk"]
        supplement = extra["rows"]
        if len(supplement) != 1 or extra["summary"] != summarize(supplement):
            raise ValueError("incorrectly scored source correction")
        corrected = [supplement[0] if r["name"] == supplement[0]["name"] else r for r in inputs]
        if extra["corrected_twelve_names"] != summarize(corrected):
            raise ValueError("incorrectly scored combined results")
        inputs.extend(supplement)
    for row in inputs:
        actual = [v["handedness"] for v in row["variants"] if v.get("match") == row["name"]]
        if row["matched_handedness"] != actual:
            raise ValueError("scored handedness differs from the returned matches")
        if [v["handedness"] for v in row["variants"]] != [k for k,_ in SIGNS]:
            raise ValueError("incorrectly labeled variants")
        for (_, sign), variant in zip(SIGNS, row["variants"]):
            if "direct_braid" in row:
                n, word = row["direct_braid"]
                if variant.get("query") != [n, [sign*g for g in word]]:
                    raise ValueError("signed query differs from the source")
            if variant.get("match") is None:
                continue
            name = variant["match"]
            wins = [a for a in variant["attempts"] if a["verdict"] == "equivalent"]
            if len(wins)!=1 or wins[0]["name"]!=name:
                raise ValueError("lookup disagrees with its winning candidate")
            pair = [variant["query"],index[name]]
            if replay(pair, wins[0]["certificate"], seconds=SECONDS)["verdict"] != "equivalent":
                raise ValueError("stored certificate fails fresh replay")


def append_crosswalk(data):
    source = alias_input()
    setup, rows = run([source])
    corrected = [rows[0] if r["name"] == source["name"] else r for r in data["rows"]]
    data["source_crosswalk"] = dict(kind="post-run correction of a source-name mapping",
        explanation="Spherogram Rolfsen 10_165 denotes KnotInfo 10_164. The original two "
        "lookups and all frozen scores remain above. These extra two signed lookups use "
        "the KnotInfo row's published DT alias 10n_37 to test the intended knot.",
        mapping_reference="https://doc.sagemath.org/html/en/reference/knots/sage/knots/link.html",
        source_label="10_165", source_dt_alias="10n_37", table_setup_s=setup,
        summary=summarize(rows), rows=rows, corrected_twelve_names=summarize(corrected))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--run", action="store_true", help="generate independent inputs and benchmark all signs")
    mode.add_argument("--add-crosswalk", action="store_true", help="append two alias queries to a frozen raw-label run")
    mode.add_argument("--rebuild", action="store_true", help="regenerate inputs and compare with archive")
    p.add_argument("--file", type=Path, default=ARCHIVE)
    args = p.parse_args()
    if args.run:
        start = perf_counter()
        protocol, inputs = prepare()
        input_s = perf_counter()-start
        setup, rows = run(inputs)
        data = dict(protocol=protocol, input_generation_s=input_s, table_setup_s=setup,
                    database_sha256={f:filehash(HERE/f) for f in ("index.json","refine.json")},
                    code_sha256={f:filehash(HERE/f) for f in ("search.py","proof.py")},
                    summary=summarize(rows),rows=rows)
        append_crosswalk(data)
        args.file.write_text(json.dumps(data, indent=2)+"\n")
    else:
        data = json.loads(args.file.read_bytes())
        if args.add_crosswalk:
            if "source_crosswalk" in data:
                raise ValueError("source crosswalk already present")
            append_crosswalk(data)
            args.file.write_text(json.dumps(data, indent=2)+"\n")
        if args.rebuild:
            expected_alias = alias_input()
            actual_alias = data["source_crosswalk"]["rows"][0]
            if any(actual_alias.get(k) != v for k, v in expected_alias.items()):
                raise ValueError("alias source differs from archive")
            protocol, inputs = prepare()
            fields = [{k:v for k,v in r.items() if k not in ("variants","matched_handedness")} for r in data["rows"]]
            if protocol != data["protocol"] or inputs != fields:
                raise ValueError("input generation differs from the archive")
    check(data)
    print(json.dumps({"literal_names":data["summary"],
                      "after_documented_source_crosswalk":data.get("source_crosswalk", {}).get("corrected_twelve_names")},
                     indent=2))


if __name__ == "__main__":
    main()
