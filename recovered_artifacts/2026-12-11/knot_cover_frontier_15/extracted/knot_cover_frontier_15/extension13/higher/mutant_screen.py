"""Test the fixed first 256 published mutant groups at each crossing number.

Compute full multisets of first integral homology of connected unbranched
covers, with one occurrence per conjugacy class of index-d subgroups.
"""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
from time import perf_counter

import regina
import snappy

HERE = Path(__file__).resolve().parent
PREFIX = 256
ALT = {14:19536, 15:85263}


def convert(cross, index):
    return f"K{cross}a{index}" if index <= ALT[cross] else f"K{cross}n{index-ALT[cross]}"


def make_manifest(files):
    out = {"groups_per_source":PREFIX,"groups":{},"sources":{}}
    for cross,path in zip((14,15),files):
        data = path.read_bytes()
        groups = []
        for line in data.decode().splitlines()[:PREFIX]:
            codes = [int(v) for v in re.findall(fr"{cross}_([0-9]+)",line)]
            if len(codes)<2 or len(set(codes))!=len(codes):
                raise ValueError(f"malformed published group {line}")
            groups.append([convert(cross,k) for k in codes])
        if len(groups)!=PREFIX:
            raise ValueError("short mutant source")
        out["groups"][cross]=groups
        out["sources"][cross]={"sha256":sha256(data).hexdigest(),
          "url":f"https://stoimenov.net/stoimeno/homepage/ptab/{cross}mut.out",
          "groups_in_source":len(data.decode().splitlines()),"alternating_offset":ALT[cross]}
    return out


def histogram(divisors):
    counts=Counter(map(tuple,divisors))
    return [[list(v),counts[v]] for v in sorted(counts)]


def regina_spectrum(group,d):
    factors=[]
    for cover in group.enumerateCovers(d):
        h=cover.abelianisation()
        factors.append([int(str(h.invariantFactor(i))) for i in range(h.countInvariantFactors())]+[0]*h.rank())
    return histogram(factors)


@lru_cache(maxsize=16)
def group(name):
    link=snappy.Link(name)
    dt,=link.DT_code()
    return regina.Link.fromDT(dt).group()


def process_group(cross,idx,names):
    unresolved=list(combinations(names,2))
    separated={}
    records=[]
    for degree in range(2,8):
        if not unresolved:
            break
        values={k:regina_spectrum(group(k),degree) for k in sorted({x for p in unresolved for x in p})}
        candidates=[]
        for a,b in unresolved:
            if values[a]==values[b]:
                candidates.append((a,b))
            else:
                separated[(a,b)]=degree
        records.append({"degree":degree,"spectra":values})
        unresolved=candidates
    results=[{"names":[a,b],"first_unequal_degree":separated.get((a,b))}
             for a,b in combinations(names,2)]
    return {"crossings":cross,"group_number":idx,"results":results,"rounds":records}


def screen(cross):
    start=perf_counter()
    groups=json.loads((HERE/"panel.json").read_text())["groups"][str(cross)]
    with (HERE/f"screen_{cross}.jsonl").open("w") as out:
        for idx,names in enumerate(groups,1):
            rec=process_group(cross,idx,names)
            out.write(json.dumps(rec,separators=(",",":"))+"\n")
            out.flush()
            depths=[r["first_unequal_degree"] or 8 for r in rec["results"]]
            if max(depths)>=7 or idx%32==0:
                print(cross,idx,max(depths),round(perf_counter()-start,2),flush=True)


def literature_pairs():
    named={
        14:[(41721,42125),(41739,42126),(41763,42021),(42947,43476),
            (42953,43572),(43904,46158),(43907,46187)],
        15:[(13571,13629)],
    }
    return [process_group(d,i,[convert(d,a),convert(d,b)])
            for d,pairs in named.items() for i,(a,b) in enumerate(pairs)]


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    action=p.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-files",nargs=2,type=Path)
    action.add_argument("--screen",type=int,choices=(14,15))
    action.add_argument("--literature",action="store_true")
    args=p.parse_args()
    if args.source_files:
        (HERE/"panel.json").write_text(json.dumps(make_manifest(args.source_files),indent=2)+"\n")
    elif args.literature:
        path=HERE/"literature_pairs.json"
        if json.loads(path.read_text())!=literature_pairs():
            raise ValueError("Supplemental literature results differ")
    else:
        screen(args.screen)
