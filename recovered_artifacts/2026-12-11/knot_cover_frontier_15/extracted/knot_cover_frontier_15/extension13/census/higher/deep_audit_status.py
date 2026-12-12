"""Count terminal endpoints and pairs with an independently recomputed full spectrum."""
from collections import Counter, defaultdict
from itertools import combinations
import json
import sqlite3
from full import BASE, DB, HERE, dump

PROJECT=BASE.parent


def main():
    con=sqlite3.connect(f"file:{DB}?mode=ro",uri=True)
    groups=json.loads((HERE/"ties_d6_through15.json").read_bytes())
    names=set(n for group in groups for n in group)
    expected={n:json.loads(s) for n,s in con.execute("select name,data from knots join sigs on knots.d7=sigs.id")}
    if set(expected)!=names:raise ValueError("d7 population mismatch")
    routes=defaultdict(set)
    def accept(n,s,route):
        if n not in expected:return
        if expected[n]!=s:raise ValueError((n,route,"mismatch"))
        routes[n].add(route)
    fast14=PROJECT/"fast/through14_d7_cached.jsonl"
    for line in fast14.read_text().splitlines():
        r=json.loads(line);accept(r["name"],r["spectrum"],"compiled crosscheck on the native 14-prefix")
    native=PROJECT/"fast/through15_native_d7.jsonl"
    if native.exists():
        for line in native.read_text().splitlines():
            r=json.loads(line)
            if r["status"]=="verified":
                accept(r["name"],r["spectrum"],"native subgroup enumeration")
    for file in (PROJECT/"higher/low_index").glob("*.json"):
        r=json.loads(file.read_bytes())
        if "7" in r.get("spectra",{}):
            accept(r["name"],r["spectra"]["7"],"PD triangulation and low_index")
    for file in (PROJECT/"higher").glob("*witness*.json"):
        r=json.loads(file.read_bytes())
        if "spectra" not in r:continue
        seventh=next((s for s in r["spectra"] if s["degree"]==7),None)
        if seventh is None:continue
        for side,inp in zip(("left","right"),r["inputs"]):
            native_name=inp["name"]
            nm=native_name[1:4]+"_"+native_name[4:] if native_name.startswith("K") else native_name
            accept(nm,seventh[side],"PD triangulation and low_index")
    pairs=[(a,b) for g in groups for a,b in combinations(g,2)]
    out={"all_required":len(names),"matched_full_spectra":len(routes),
         "unduplicated_pairs_with_both_endpoints_replayed":sum(a in routes and b in routes for a,b in pairs),
         "total_last_stage_pairs":len(pairs),"per_route":dict(Counter(s for rs in routes.values() for s in rs)),
         "pending":sorted(names-routes.keys()),"endpoint_routes":{n:sorted(rs) for n,rs in sorted(routes.items())}}
    dump(HERE/"deep_replay.json",out)
    print({k:v for k,v in out.items() if k not in ('pending','endpoint_routes')},flush=True)


if __name__=="__main__":
    main()
