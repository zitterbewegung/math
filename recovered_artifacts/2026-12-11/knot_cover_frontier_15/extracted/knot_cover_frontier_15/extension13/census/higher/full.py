"""Checkpointed cumulative degree-d cover-homology census through 15 crossings."""
import argparse
from functools import lru_cache
import os
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib.metadata import version
import json
import shutil
from multiprocessing import Pool
from pathlib import Path
import sqlite3
import subprocess
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
TOTALS = {13:12965, 14:59937, 15:313230}
DB = HERE / "checkpoint.sqlite"


def pack(obj):
    return json.dumps(obj, separators=(",", ":"))


def dump(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(pack(obj) + "\n")
    tmp.replace(path)


def digest(path):
    h = sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def decode(code):
    if code.startswith("["):
        return json.loads(code)
    head, flips = code.split(".")
    word = head[3:]
    n = len(word)
    if head[:3] != chr(96+n)+"a"+chr(96+n) or len(flips)!=n or set(flips)-{"0","1"}:
        raise ValueError(code)
    dt = [(ord(c.lower())-96)*2*(1 if c.islower() else -1) for c in word]
    if sorted(map(abs,dt)) != list(range(2,2*n+1,2)):
        raise ValueError(code)
    return dt


def spectrum(group, d):
    counts = Counter()
    for cover in group.enumerateCovers(d):
        h = cover.abelianisation()
        key = tuple(int(str(h.invariantFactor(i))) for i in range(h.countInvariantFactors()))+(0,)*h.rank()
        counts[key] += 1
    return [[list(k),n] for k,n in sorted(counts.items())]


@lru_cache(maxsize=1)
def fast_engine():
    fast_dir = BASE.parent / "fast"
    if ((fast_dir / "fast.py").is_file() and (fast_dir / "monodromy.cpp").is_file()
            and ((fast_dir / "monodromy").is_file() or shutil.which("c++"))):
        sys.path.insert(0,str(fast_dir))
        from fast import spectrum as meridian_spectrum
        return meridian_spectrum
    return None


def calculate(task):
    import regina
    rowid, code, degrees = task
    dt = decode(code)
    if degrees == [6] and os.environ.get("COVER_FAST_SIX") == "1" and fast_engine():
        return rowid, [(6,pack(fast_engine()(dt,6)))]
    link = regina.Link.fromDT(dt)
    if link.size() != len(dt) or link.countComponents() != 1:
        raise ValueError(code)
    group = link.group()
    if min(degrees) >= 6:
        # Move the traversal basepoint by an even number of visits. Odd
        # labels stay odd and the signed crossing data are preserved.
        n = len(dt)
        for shift in (1, 2, 4, 7):
            shift %= n
            shifted_dt = [
                (1 if x > 0 else -1) * (1 + (abs(x) - 1 - 2*shift) % (2*n))
                for x in dt[shift:] + dt[:shift]
            ]
            candidate = regina.Link.fromDT(shifted_dt).group()
            if (candidate.countGenerators(), candidate.relatorLength()) < (group.countGenerators(), group.relatorLength()):
                group = candidate
    return rowid, [(d,pack(spectrum(group,d))) for d in degrees]


def connect():
    c=sqlite3.connect(DB)
    c.execute("pragma journal_mode=WAL")
    c.execute("pragma synchronous=NORMAL")
    c.execute("create table if not exists knots(id integer primary key,name text not null unique,crossings integer not null,dt text not null,d2 integer,d3 integer,d4 integer,d5 integer,d6 integer,d7 integer,d8 integer)")
    c.execute("create table if not exists sigs(id integer primary key,degree integer not null,data text not null, unique(degree,data))")
    return c


class Signatures:
    def __init__(self, con):
        self.con=con
        self.lookup={(d,val):i for i,d,val in con.execute("select id,degree,data from sigs")}
    def ident(self,d,val):
        key=(d,val)
        if key not in self.lookup:
            self.lookup[key]=self.con.execute("insert into sigs(degree,data) values(?,?)",(d,val)).lastrowid
        return self.lookup[key]


def prepare(con):
    import snappy_15_knots
    source=next(Path(snappy_15_knots.__file__).parent.rglob("15_knots.sqlite"))
    csvdata=json.loads((BASE/"manifest.json").read_bytes())
    total,=con.execute("select count(*) from knots").fetchone()
    if total==TOTALS[15]:
        meta=json.loads((HERE/"sources.json").read_bytes())
        if (meta["through13_manifest_sha256"] != digest(BASE/"manifest.json")
                or meta["version"] != version("snappy-15-knots")
                or meta["sqlite_sha256"] != digest(source)):
            raise ValueError("census source changed since this checkpoint was created")
        return
    if total:
        raise ValueError("unexpected incomplete input manifest")
    con.executemany("insert into knots(name,crossings,dt) values(?,?,?)",((r["name"],r["crossings"],pack(r["dt"])) for r in csvdata["rows"]))
    counts={}
    source_db=sqlite3.connect(f"file:{source}?mode=ro",uri=True)
    for cross in (14,15):
        for category in "an":
            prefix=f"K{cross}{category}"
            dbrows=source_db.execute("select name,DT from HT_links where name glob ? order by id",(prefix+"*",))
            n=0
            for name,code in dbrows:
                n+=1
                if name!=prefix+str(n) or len(decode(code))!=cross:
                    raise ValueError((name,n,code))
                con.execute("insert into knots(name,crossings,dt) values(?,?,?)",(f"{cross}{category}_{n}",cross,code))
            counts[prefix]=n
    if counts!={"K14a":19536,"K14n":27436,"K15a":85263,"K15n":168030}:
        raise ValueError(counts)
    source_db.close()
    ss=Signatures(con)
    old=0
    for line in (BASE/"spectra.jsonl").open():
        r=json.loads(line);d=r["degree"]
        con.execute(f"update knots set d{d}=? where name=?",(ss.ident(d,pack(r["spectrum"])),r["name"]));old+=1
    con.commit()
    dump(HERE/"sources.json",{"package":"snappy-15-knots","version":version("snappy-15-knots"),
        "sqlite_sha256":digest(source),"fields":["name","DT"],"new_crossing_strata":counts,
        "through13_manifest_sha256":digest(BASE/"manifest.json"),
        "through13_reused_spectra":old,"regina":version("regina")})


def isolated(task):
    """Use exact meridional enumeration on deep rows when its compiled tool is installed."""
    rowid, code, degrees = task
    meridian_spectrum=fast_engine() if min(degrees)>=7 else None
    if meridian_spectrum is not None:
        start=perf_counter()
        result=[(d,pack(meridian_spectrum(decode(code),d))) for d in degrees]
        rec={"id":rowid,"degrees":degrees,"method":"meridian-enumeration-smith",
             "seconds":perf_counter()-start,"values_sha256":sha256(pack(result).encode()).hexdigest()}
        with (HERE/"meridional_jobs.jsonl").open("a") as log:
            log.write(pack(rec)+"\n")
        return rowid,result
    return calculate(task)


def high_job(task_timeout):
    task, timeout=task_timeout
    try:
        p=subprocess.run([sys.executable,str(Path(__file__).resolve()),"one",pack(task)],
                         capture_output=True,text=True,timeout=timeout)
    except subprocess.TimeoutExpired:
        return task[0], [], "timeout"
    if p.returncode:
        return task[0], [], p.stderr[-500:] or f"exit {p.returncode}"
    rowid,values=json.loads(p.stdout)
    return rowid,values,None


def calculate_batch(con, jobs, workers, time_limit):
    if not jobs:
        return 0,{}
    ss=Signatures(con)
    count=0
    errors={}
    high=len(jobs[0][2])==1 and jobs[0][2][0]>=7
    pool=ThreadPoolExecutor(max_workers=workers) if high else Pool(workers)
    try:
        if high:
            answers=pool.map(high_job,((t,time_limit) for t in jobs))
        else:
            answers=((i, vals,None) for i,vals in pool.imap_unordered(calculate,jobs,chunksize=16 if len(jobs)>5000 else 1))
        for rowid, vals,error in answers:
            if error is not None:
                errors[rowid]=error
            for d,val in vals:
                con.execute(f"update knots set d{d}=? where id=?",(ss.ident(d,val),rowid))
            count+=1
            if high or count%128==0:
                con.commit()
            if count%20000==0:
                print(f"  {count}/{len(jobs)}",flush=True)
        con.commit()
    finally:
        if high:
            pool.shutdown(wait=True)
        else:
            pool.close();pool.join()
    return count-len(errors),errors


def stats(groups,endpoint):
    sizes=Counter()
    for members in groups:
        n=sum(i<=endpoint for i in members)
        if n:
            sizes[n]+=1
    return {"buckets":sum(sizes.values()),"singletons":sizes[1],
            "collision_pairs":sum(n*(n-1)*v//2 for n,v in sizes.items()),"largest":max(sizes,default=0),
            "bucket_sizes":dict(sorted(sizes.items()))}


def run(workers,maxdegree,timeout,max_cross):
    con=connect();prepare(con)
    endpoints={cross:TOTALS[cross] for cross in TOTALS if cross<=max_cross}
    maxid=endpoints[max_cross]
    allrows=con.execute("select id,name,dt from knots where id<=? order by id",(maxid,)).fetchall()
    by_id={i:(n,code) for i,n,code in allrows}
    report={"scope":"all catalog rows; equivalent under reflection and reversal for naming",
            "new_degree_six_backend":"meridional actions/Smith" if os.environ.get("COVER_FAST_SIX")=="1" else "Regina native subgroups",
            "cumulative_limits":endpoints,"stages":[],"regina":version("regina")}
    # These inexpensive degrees are grouped so DT reconstruction and group
    # simplification run only once per new knot. Partitions still refine only ties.
    jobs=[]
    for i,d2,d3,d4 in con.execute("select id,d2,d3,d4 from knots where id<=? order by id",(maxid,)):
        missing=[d for d,v in zip((2,3,4),(d2,d3,d4)) if v is None]
        if missing:
            jobs.append((i,by_id[i][1],missing))
    print("base degrees 2-4",len(jobs),"missing endpoints",flush=True)
    t=perf_counter();calculate_batch(con,jobs,workers,timeout)
    report["base_batch_session_seconds"]=perf_counter()-t
    groups=[list(by_id)]
    cumulative_misses={n:False for n in endpoints}
    for d in range(2,maxdegree+1):
        active=[i for g in groups if len(g)>1 for i in g]
        if not active:
            break
        known=dict(con.execute(f"select id,d{d} from knots where id<=? and d{d} is not null",(maxid,)))
        jobs=[(i,by_id[i][1],[d]) for i in active if i not in known]
        print("degree",d,"needed",len(active),"new",len(jobs),flush=True)
        start=perf_counter();_,errors=calculate_batch(con,jobs,workers,timeout)
        if jobs:
            known=dict(con.execute(f"select id,d{d} from knots where id<=? and d{d} is not null",(maxid,)))
        refined=[]
        for g in groups:
            if len(g)==1:
                refined.append(g)
                continue
            if any(i not in known for i in g):
                # Leave the entire bucket together. Equalities involving a
                # missing spectrum have not been established.
                refined.append(g)
                for n,limit in endpoints.items():
                    if sum(i<=limit for i in g)>1:
                        cumulative_misses[n]=True
                continue
            split=defaultdict(list)
            for i in g:split[known[i]].append(i)
            refined.extend(split.values())
        groups=refined
        stage={"degree":d,"required":len(active),"new_jobs":len(jobs),"session_seconds":perf_counter()-start,
               "errors":{by_id[i][0]:s for i,s in errors.items()},
               "panels":{n:{**stats(groups,lim),"exact_through_this_degree":not cumulative_misses[n]} for n,lim in endpoints.items()}}
        report["stages"].append(stage)
        report["unresolved"]={n:[[by_id[i][0] for i in g if i<=lim] for g in groups if sum(i<=lim for i in g)>1] for n,lim in endpoints.items()}
        for n in endpoints:print(n,d,stage["panels"][n]["buckets"], stage["panels"][n]["collision_pairs"],flush=True)
        dump(HERE/f"cumulative_{max_cross}.json",report)
        if d >= 6:
            dump(HERE/f"ties_d{d}_through{max_cross}.json",report["unresolved"][max_cross])
        if errors and d >= 7:
            print("Resolve timed-out spectra before attempting a larger degree.",flush=True)
            break
    con.execute("pragma wal_checkpoint(truncate)");con.close()


if __name__=="__main__":
    if len(sys.argv)>2 and sys.argv[1]=="one":
        print(pack(isolated(json.loads(sys.argv[2]))))
    else:
        p=argparse.ArgumentParser(description=__doc__)
        p.add_argument("--fast-six",action="store_true",help="use compiled meridional actions and Smith forms for new d6 rows")
        p.add_argument("--workers",type=int,default=5)
        p.add_argument("--max-cross",type=int,choices=(14,15),default=15)
        p.add_argument("--max-degree",type=int,choices=range(5,9),default=7)
        p.add_argument("--timeout",type=float,default=45.0)
        a=p.parse_args()
        if a.fast_six:os.environ["COVER_FAST_SIX"]="1"
        run(a.workers,a.max_degree,a.timeout,a.max_cross)
