"""Import independently reproduced literal-diagram spectra, checking prior entries."""

import argparse
import json
from pathlib import Path
import sqlite3
from full import HERE, DB, digest, pack


def main():
    import snappy
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("certificate",type=Path)
    a=p.parse_args()
    w=json.loads(a.certificate.read_bytes())
    con=sqlite3.connect(DB,timeout=120)
    con.execute("begin immediate")
    inserted=[]
    for side, endpoint in zip(("left","right"),w["inputs"]):
        name=endpoint["name"]
        if len(name)<5 or name[0]!="K" or name[3] not in "an":
            raise ValueError(name)
        table_name=name[1:4]+"_"+name[4:]
        diagram=snappy.Link(name)
        if list(diagram.DT_code()[0])!=endpoint["dt"] or [list(c) for c in diagram.PD_code()]!=endpoint["pd"]:
            raise ValueError(("literal diagrams differ",name))
        for row in w["spectra"]:
            d=row["degree"]
            if type(d) is not int or not 2<=d<=8:
                raise ValueError("unsupported degree")
            val=pack(row[side])
            query=con.execute(f"select knots.d{d},sigs.data from knots left join sigs on sigs.id=knots.d{d} where name=?",(table_name,)).fetchone()
            if query is None:
                raise ValueError(table_name)
            if query[0] is not None:
                if query[1]!=val: raise ValueError(("spectrum disagrees",name,d))
                continue
            con.execute("insert or ignore into sigs(degree,data) values(?,?)",(d,val))
            ix=con.execute("select id from sigs where degree=? and data=?",(d,val)).fetchone()[0]
            con.execute(f"update knots set d{d}=? where name=?",(ix,table_name))
            inserted.append([table_name,d])
    con.commit();con.close()
    rec={"source":a.certificate.name,"sha256":digest(a.certificate),"inserted":inserted}
    if inserted:
        with (HERE/"imports.jsonl").open("a") as f:f.write(pack(rec)+"\n")
    print(rec,flush=True)


if __name__=="__main__":
    main()
