"""Independently enumerate every connected cover using literal planar diagrams.

Runs one SnapPy computation per knot in a bounded subprocess, retaining its
full homology histogram. Names only select the census diagrams. The worker
reads its literal PD, and never sees a name or a Regina result.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def sparse_histogram(groups):
    return [[list(k),n] for k,n in sorted(Counter(map(tuple,groups)).items())]


def spectra(pd,degrees,alternate=False,single_core=False):
    import snappy
    diagram=snappy.Link(pd)
    if len(diagram.link_components)!=1:
        raise ValueError("Expected a knot diagram")
    tr=diagram.exterior(with_hyperbolic_structure=False)
    if alternate:
        # Retriangulations preserve the exterior. Choose a smaller presentation
        # before exact low-index enumeration for previously slow diagrams.
        best=tr
        def cost(t):
            g=t.fundamental_group()
            return len(g.generators()),sum(len(r) for r in g.relators())
        best_cost=cost(best)
        for _ in range(12):
            candidate=tr.copy()
            candidate.randomize()
            candidate_cost=cost(candidate)
            if candidate_cost<best_cost:
                best,best_cost=candidate,candidate_cost
        tr=best
    if single_core:
        import low_index
        group=tr.fundamental_group()
        # Apply the same short-relator split as SnapPy's _covers_low_index.
        # Spinning long relators delays coset-table enumeration substantially.
        bound=max(degrees)
        relators=sorted(group.relators(as_int_list=True), key=len)
        short=[]
        strategy=""
        if relators and len(relators[0])<=2*bound:
            short=[r for r in relators if len(r)<=2*bound]
            strategy="spin_short"
        elif relators and len(relators[0])<=3*bound:
            short=[r for r in relators if len(r)<=3*bound]
        reps=low_index.permutation_reps(len(group.generators()),short,relators[len(short):],
                                        bound,strategy=strategy,num_threads=1)
        values={d:[] for d in degrees}
        for rep in reps:
            d=len(rep[0])
            if d in values:
                cover=tr.cover(rep)
                values[d].append([int(v) for v in cover.homology().elementary_divisors()])
        return {d:sparse_histogram(h) for d,h in values.items()}
    values={}
    for d in degrees:
        covers=tr.covers(d,method="low_index",cover_type="all")
        values[d]=sparse_histogram([int(x) for x in cover.homology().elementary_divisors()] for cover in covers)
    return values


def census_name(k):
    if k.startswith("K") or not ("a" in k or "n" in k):
        return k
    return "K"+k.replace("_","")


def audit(names,degrees,folder,workers,timeout,alternate,single_core):
    import snappy
    folder.mkdir(exist_ok=True,parents=True)
    jobs=[]
    for name in dict.fromkeys(names):
        path=folder/(name+".json")
        knot=snappy.Link(census_name(name))
        pd=[list(x) for x in knot.PD_code()]
        if path.exists():
            stored=json.loads(path.read_text())
            if stored["pd"]!=pd:
                raise ValueError(f"Changed PD for {name}")
            if all(str(d) in stored["spectra"] for d in degrees):
                continue
        jobs.append((name,path,pd))

    def run(job):
        name,path,pd=job
        cmd=[sys.executable,"-B",str(Path(__file__).resolve()),"--worker"]
        try:
            res=subprocess.run(cmd,input=json.dumps([pd,degrees,alternate,single_core]),text=True,capture_output=True,timeout=timeout)
        except subprocess.TimeoutExpired:
            return name,"timeout"
        if res.returncode:
            return name,res.stderr[-300:]
        data=json.loads(path.read_text()) if path.exists() else {"name":name,"pd":pd,"spectra":{}}
        for key,value in json.loads(res.stdout).items():
            if key in data["spectra"] and data["spectra"][key]!=value:
                raise ValueError((name,key,"previous value differs"))
            data["spectra"][key]=value
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data,separators=(",",":"))+"\n")
        tmp.replace(path)
        return name,"complete"

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for name,status in pool.map(run,jobs):
            print(name,status,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker",action="store_true")
    p.add_argument("--names",nargs="*")
    p.add_argument("--pairs",type=Path)
    p.add_argument("--degrees",type=int,nargs="+",default=[7])
    p.add_argument("--folder",type=Path,default=HERE/"low_index")
    p.add_argument("--workers",type=int,default=2)
    p.add_argument("--timeout",type=int,default=90)
    p.add_argument("--alternate",action="store_true",help="try 12 retriangulations and choose a smaller group presentation")
    p.add_argument("--single-core",action="store_true",help="enumerate every requested index in one bounded-thread low_index pass")
    args=p.parse_args()
    if args.worker:
        pd,degrees,alternate,single_core=json.load(sys.stdin)
        print(json.dumps(spectra(pd,degrees,alternate,single_core)))
        return
    names=args.names or []
    if args.pairs:
        names=names+[name for pair in json.loads(args.pairs.read_text()) for name in pair]
    if not names:
        p.error("supply names or a pair list")
    audit(names,args.degrees,args.folder,args.workers,args.timeout,args.alternate,args.single_core)


if __name__=="__main__":
    main()
