"""Evaluate the opt-in general positive proof on historical and fresh query braids."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import median
import sys
from time import monotonic

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))
from no_poly_table.search import KnotTable
from no_poly_table.proof import replay

FRESH = ["10_78","10_144","11a_84","11n_61","12a_1276","12n_845"]
SEED = 91827463
SIGNS = [("direct",1),("sign_negated",-1)]


def fresh_rows(previous):
    import database_knotinfo
    from no_poly_table.vogel import diagram_input
    path = Path(database_knotinfo.__file__).parent / "csv_data/knotinfo_data_complete.csv"
    if sha256(path.read_bytes()).hexdigest() != previous["protocol"]["csv_sha256"]:
        raise ValueError("KnotInfo source differs from the fixed version")
    exclude = set(previous["protocol"]["earlier_names_excluded"]) | set(previous["protocol"]["frozen_names"])
    groups = defaultdict(list)
    with path.open(newline="") as stream:
        reader = csv.reader(stream,delimiter="|")
        header = next(reader)
        columns = [header.index(key) for key in ("name","dt_name","crossing_number","alternating","symmetry_type")]
        next(reader)
        for raw in reader:
            name, alias, n, alt, symmetry = [raw[k] for k in columns]
            if n in ("10","11","12") and symmetry=="reversible" and name not in exclude:
                groups[int(n),alt].append((name,alias))
    rng = Random(SEED)
    sources = []
    for n in (10,11,12):
        for alt in ("Y","N"):
            name,alias = rng.choice(groups[n,alt])
            dt_name = alias.replace("a_","a").replace("n_","n")
            sources.append(diagram_input(name,n,alt=="Y",dt_name))
    if [s["name"] for s in sources] != FRESH:
        raise ValueError("fresh sample differs from frozen preselection")
    return sources


def inputs():
    older_files = ROOT/"no_poly_table"
    old = json.loads((older_files/"queries.json").read_bytes())
    earlier = json.loads((older_files/"vogel_results.json").read_bytes())
    correction, = earlier["source_crosswalk"]["rows"]
    corrected = [correction if r["name"]==correction["name"] else r for r in earlier["rows"]]
    fresh = fresh_rows(earlier)
    groups = {}
    campaign = []
    for r in old:
        group = r["group"]
        campaign.append(dict(group=group,name=r["expected_name"],id=r["id"],query=r["query"]))
    for group, sources in [("corrected_vogel",corrected),("unseen_vogel",fresh)]:
        groups[group] = sources
        for source in sources:
            for sign, factor in SIGNS:
                row = dict(group=group,name=source["name"],id=source["name"]+"-"+sign,handedness=sign)
                if "direct_braid" in source:
                    n, word = source["direct_braid"]
                    row["query"] = [n,[factor*g for g in word]]
                else:
                    row["source_error"] = source["source_error"]
                campaign.append(row)
    return fresh, campaign


def summarize(rows):
    stats = {}
    for group in dict.fromkeys(r["group"] for r in rows):
        sample = [r for r in rows if r["group"]==group]
        matched = [r for r in sample if r["result"].get("match")==r["name"]]
        attempted = [r["result"] for r in sample if "total_seconds" in r["result"]]
        stages = Counter(a["stage"] for r in matched for a in r["result"]["attempts"]
                         if a["verdict"]=="equivalent")
        wrong = [(r["id"],r["result"]["match"]) for r in sample
                 if r["result"].get("match") is not None and r["result"]["match"]!=r["name"]]
        names = {r["name"] for r in sample}
        known = {r["name"] for r in matched}
        stats[group] = dict(input_rows=len(sample),names=len(names),correctly_verified_names=len(known),
            correctly_verified_inputs=len(matched),unknown_inputs=sum(r["result"]["status"]=="unknown" for r in sample),
            wrong_matches=wrong,names_without_a_verified_match=sorted(names-known),
            expected_candidate_retained=sum(r["name"] in r["result"].get("candidates",[]) for r in sample),
            matched_signs=dict(Counter(r["handedness"] for r in matched if "handedness" in r)),
            stages=dict(stages),median_total_s=median(x["total_seconds"] for x in attempted),
            total_s=sum(x["total_seconds"] for x in attempted))
    return stats


def audit(data):
    index = {r["name"]:r["braid"] for r in json.loads((ROOT/"no_poly_table/index.json").read_bytes())["rows"]}
    for row in data["rows"]:
        r = row["result"]
        if r.get("query")!=row.get("query"):
            raise ValueError("returned query differs from submitted input")
        if r.get("match") is None:
            continue
        candidates = [a for a in r["attempts"] if a["verdict"]=="equivalent" and a["name"]==r["match"]]
        if len(candidates)!=1:
            raise ValueError("reported name lacks unique proof")
        pair = [row["query"],index[r["match"]]]
        if replay(pair,candidates[0]["certificate"],seconds=1)["verdict"]!="equivalent":
            raise ValueError("external replay failed")
    if summarize(data["rows"])!=data["summary"]:
        raise ValueError("summary differs from raw rows")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run",action="store_true")
    p.add_argument("--seconds",type=float,default=1.0,help="allow one baseline and one extra budget of this size")
    p.add_argument("--historical-only",action="store_true",help="omit six prospective names for budget sensitivity")
    p.add_argument("--file",type=Path,default=HERE/"integrated.json")
    args=p.parse_args()
    if args.run:
        fresh,campaign = inputs()
        if args.historical_only:
            campaign=[row for row in campaign if row["group"]!="unseen_vogel"]
            fresh=[]
        start=monotonic()
        table=KnotTable(extended=True)
        setup=monotonic()-start
        rows=[]
        for row in campaign:
            if "query" not in row:
                result=dict(status="source_missing")
            else:
                # Supply only the oriented braid. Expected names are used below for scoring.
                result=table.lookup(row["query"],seconds=args.seconds)
            rows.append(dict(row,result=result))
            print(row["group"],row["id"],result.get("match"),flush=True)
        data = dict(policy="One baseline shared search/replay budget then, if unresolved, "
                    "a second positive-only budget. Lookup time includes filters.",
                    seconds_per_phase=args.seconds, maximum_seconds_per_candidate=2*args.seconds,
                    seed=SEED, fresh_selection="One reversible knot per alternating/nonalternating stratum "
                    "at crossings 10,11,12, excluding all previous sample names. Census DT aliases; "
                    "two handedness queries for every knot.", fresh_sources=fresh,
                    setup_seconds=setup, summary=summarize(rows), rows=rows)
        args.file.write_text(json.dumps(data,separators=(",",":"))+"\n")
    else:
        data=json.loads(args.file.read_bytes())
    audit(data)
    print(json.dumps(data["summary"],indent=2))


if __name__=="__main__":
    main()
