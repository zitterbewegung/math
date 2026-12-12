"""Verify the frozen SQLite partition, every referenced histogram and the published totals."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import sqlite3
from full import DB, HERE, digest, dump


def verify():
    con=sqlite3.connect(f"file:{DB}?mode=ro",uri=True)
    if con.execute("pragma integrity_check").fetchone()!=("ok",):
        raise ValueError("SQLite integrity check failed")
    count_for={}
    double_three_ranks={}
    stored=Counter()
    for ident,d,raw in con.execute("select id,degree,data from sigs"):
        sigma=json.loads(raw)
        keys=[tuple(v) for v,count in sigma]
        if not keys or keys!=sorted(set(keys)):
            raise ValueError(("unordered or duplicated groups",ident))
        total=0
        for factors,m in sigma:
            if type(m) is not int or m<=0 or not factors or factors[-1]!=0:
                raise ValueError(("bad cover homology",ident))
            onset=factors.index(0)
            if any(type(v) is not int or v<2 for v in factors[:onset]) or any(factors[onset:]):
                raise ValueError(("invalid elementary divisors",ident))
            if any(b%a for a,b in zip(factors[:onset],factors[1:onset])):
                raise ValueError(("noncanonical torsion",ident))
            total+=m
        count_for[ident]=(d,total)
        if d==2:
            if len(sigma)!=1 or total!=1:raise ValueError("a knot must have one connected double cover")
            double_three_ranks[ident]=sum(v>0 and v%3==0 for v in sigma[0][0])
    rows=con.execute("select name,crossings,d2,d3,d4,d5,d6,d7 from knots order by id").fetchall()
    for name,_,d2,d3,*_ in rows:
        # A transitive S3 action is cyclic, or maps meridians to transpositions.
        # The latter are the nonconstant Fox 3-colorings modulo the 6 relabelings.
        expected_count=1+(3**double_three_ranks[d2]-1)//2
        if count_for[d3][1]!=expected_count:
            raise ValueError(("S3/Fox 3-coloring count mismatch",name))
    groups=[list(range(len(rows)))]
    seen=Counter()
    rounds=[]
    for d in range(2,8):
        split=[]
        for row in rows:
            v=row[d]
            if v is not None:
                if count_for[v][0]!=d:raise ValueError(("bad index degree",row[0],d))
                stored[d]+=1
        for ids in groups:
            if len(ids)==1:
                split.append(ids)
                continue
            new=defaultdict(list)
            for i in ids:
                key=rows[i][d]
                if key is None:raise ValueError(("missing active spectrum",rows[i][0],d))
                new[key].append(i)
                seen[d]+=1
            split.extend(new.values())
        groups=split
        counts={}
        for cap in (13,14,15):
            sizes=Counter()
            for g in groups:
                n=sum(rows[i][1]<=cap for i in g)
                if n:sizes[n]+=1
            counts[cap]={"buckets":sum(sizes.values()),"singleton_names":sizes[1],
                "collision_pairs":sum(n*(n-1)*v//2 for n,v in sizes.items())}
        rounds.append({"degree":d,"panels":counts})
        if d==6:d6=[g for g in groups if len(g)>1]
    if any(len(g)>1 for g in groups):raise ValueError("residual collision")
    equal_counts=[]
    for g in d6:
        for i,j in combinations(g,2):
            a,b=rows[i],rows[j]
            na,nb=count_for[a[7]][1],count_for[b[7]][1]
            if na==nb:equal_counts.append({"names":[a[0],b[0]],"number_of_degree_seven_covers":na})
    reported=json.loads((HERE/"cumulative_15.json").read_bytes())["stages"]
    for a,b in zip(rounds,reported,strict=True):
        for cap,vals in a["panels"].items():
            other=b["panels"][str(cap)]
            if ((vals["buckets"],vals["singleton_names"],vals["collision_pairs"]) !=
                (other["buckets"],other["singletons"],other["collision_pairs"]) or not other["exact_through_this_degree"]):
                raise ValueError(("inconsistent published totals",a["degree"],cap))
    out={"all_partitions_match_run_report":True,"all_histograms_well_formed":True,"knots":len(rows),
         "degree_three_cover_counts_checked_by_fox_formula":len(rows),
         "signature_dictionary_size":len(count_for),"stored_spectra":dict(stored),
         "total_stored_spectra":sum(stored.values()),"required_spectra":dict(seen),
         "partitions":rounds,"equal_d7_cover_counts_among_d6_pairs":equal_counts,
         "sqlite_sha256_before_optional_secondary_indexes":digest(DB)}
    dump(HERE/"final_audit.json",out)
    print("verified",len(rows),"rows and",sum(stored.values()),"stored spectra",flush=True)


if __name__=="__main__":
    verify()
