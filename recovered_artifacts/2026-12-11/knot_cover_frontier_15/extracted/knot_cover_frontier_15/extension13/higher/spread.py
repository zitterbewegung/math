"""Search for stronger lower bounds on fixed, evenly spread mutant groups."""
import argparse
import json
from pathlib import Path
import re
from time import perf_counter
from mutant_screen import HERE, PREFIX, convert, make_manifest, process_group

COUNT=1536


def prepare(paths):
    frozen=json.loads((HERE/"panel.json").read_text())
    if make_manifest(paths)!=dict(frozen,groups={int(k):v for k,v in frozen["groups"].items()},
            sources={int(k):v for k,v in frozen["sources"].items()}):
        raise ValueError("published sources differ from the initial panel")
    record={}
    for c,path in zip((14,15),paths):
        lines=path.read_text().splitlines()
        rest=len(lines)-PREFIX
        indices=[PREFIX+i*(rest-1)//(COUNT-1) for i in range(COUNT)]
        record[c]=[{"line":i+1,"knots":[convert(c,int(v)) for v in re.findall(fr"{c}_([0-9]+)",lines[i])]} for i in indices]
    return record


def run(c,resume=False):
    panels=json.loads((HERE/"spread_panel.json").read_text())[str(c)]
    expected={p["line"]:p["knots"] for p in panels}
    start=perf_counter()
    path=HERE/f"spread_{c}.jsonl"
    completed={}
    if resume and path.exists():
        for line in path.read_text().splitlines():
            row=json.loads(line)
            index=row["group_number"]
            if index in completed or index not in expected or row["rounds"][0]["spectra"].keys()!=set(expected[index]):
                raise ValueError("Invalid checkpoint")
            completed[index]=row
    # On a resumed bounded job, visit the other end of the frozen panel first.
    pending=[p for p in panels if p["line"] not in completed]
    if resume:
        pending.reverse()
    with path.open("a" if resume else "w") as out:
        for panel in pending:
            rec=process_group(c,panel["line"],panel["knots"])
            out.write(json.dumps(rec,separators=(",",":"))+"\n")
            out.flush()
            completed[panel["line"]]=rec
            if any((r["first_unequal_degree"] or 8)>=7 for r in rec["results"]) or len(completed)%128==0:
                print(c,len(completed),panel["line"],rec["results"],round(perf_counter()-start,2),flush=True)
    # Restore the frozen ordering after a resumed job.
    path.write_text("".join(json.dumps(completed[p["line"]],separators=(",",":"))+"\n" for p in panels))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    action=p.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-files",type=Path,nargs=2)
    action.add_argument("--screen",type=int,choices=(14,15))
    p.add_argument("--resume",action="store_true")
    args=p.parse_args()
    if args.source_files:
        (HERE/"spread_panel.json").write_text(json.dumps(prepare(args.source_files),separators=(",",":"))+"\n")
    else:
        run(args.screen,args.resume)
