"""Independently compare exact cover homology from literal DT and planar diagrams."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path

import regina
import snappy
from mutant_screen import HERE, histogram, regina_spectrum


def source_record(name):
    link=snappy.Link(name)
    dt,=link.DT_code()
    return {"name":name, "dt":list(dt), "pd":[list(x) for x in link.PD_code()]}


def reconstruct(inputs, max_degree=8):
    if len(inputs)!=2:
        raise ValueError("expected two input diagrams")
    endpoints=[regina.Link.fromDT(row["dt"]) for row in inputs]
    if any(diagram.countComponents()!=1 for diagram in endpoints):
        raise ValueError("bad DT knot")
    groups=[diagram.group() for diagram in endpoints]
    # This route constructs a triangulated exterior from the PD, enumerates
    # transitive actions with low_index, and computes the homology of each cover.
    diagrams=[snappy.Link(row["pd"]) for row in inputs]
    if any(len(diagram.link_components)!=1 for diagram in diagrams):
        raise ValueError("bad PD knot")
    triangulations=[link.exterior(with_hyperbolic_structure=False) for link in diagrams]
    spectra=[]
    for d in range(2,max_degree+1):
        a=[regina_spectrum(g,d) for g in groups]
        b=[histogram([int(x) for x in c.homology().elementary_divisors()]
                     for c in t.covers(d,method="low_index",cover_type="all"))
           for t in triangulations]
        if a!=b:
            raise ValueError(f"two independent enumerations disagree at degree {d}: {a} / {b}")
        spectra.append({"degree":d,"left":a[0],"right":a[1]})
        if a[0]!=a[1]:
            break
    return {"inputs":inputs,"spectra":spectra,
            "first_unequal_degree":spectra[-1]["degree"] if spectra[-1]["left"]!=spectra[-1]["right"] else None,
            "enumerators":["Regina from DT and group presentation","SnapPy low_index from PD and triangulated covers"],
            "versions":{p:version(p) for p in ("regina","snappy","low-index","spherogram","snappy-15-knots","snappy-manifolds")}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--names",nargs=2,help="construct fresh evidence from the source tables")
    mode.add_argument("--verify",type=Path,help="recompute evidence from its literal DT and PD inputs")
    p.add_argument("--output",type=Path)
    p.add_argument("--max-degree",type=int,choices=range(2,10),default=8)
    args=p.parse_args()
    if args.names:
        rec=reconstruct([source_record(n) for n in args.names],args.max_degree)
        if args.output:
            args.output.write_text(json.dumps(rec,indent=2)+"\n")
    else:
        saved=json.loads(args.verify.read_text())
        rec=reconstruct(saved["inputs"],saved["spectra"][-1]["degree"])
        if rec["spectra"]!=saved["spectra"] or rec["first_unequal_degree"]!=saved["first_unequal_degree"]:
            raise ValueError("independent replays differ from the archived histograms")
    print([x["name"] for x in rec["inputs"]],rec["first_unequal_degree"],flush=True)


if __name__=="__main__":
    main()
