"""Audit single-bridge certificates across distinct published prime knot names."""
import csv
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'diagram'))
from bridge_check import braid_diagram,faces
from bridge_search import keycuts


def screen():
    import database_knotinfo
    path=Path(database_knotinfo.__file__).parent/'csv_data/knotinfo_data_complete.csv'
    owners={}
    collisions=set()
    n=0
    cuts=0
    with path.open() as f:
        rows=csv.DictReader(f,delimiter='|')
        next(rows)
        for r in rows:
            if not 3<=int(r['crossing_number'])<=12:continue
            words=json.loads(r['braid_notation'])
            w=words[0] if isinstance(words[0],list) else words
            d=braid_diagram([max(map(abs,w))+1,w])
            faces(d,False)
            n+=1
            for key,_ in keycuts(d,True):
                code,over=key
                compact=(bytes(code),over)
                other=owners.setdefault(compact,r['name'])
                if other!=r['name']:collisions.add((other,r['name']))
                cuts+=1
    return dict(knots=n,distinct_name_pairs=n*(n-1)//2,cut_occurrences=cuts,
                distinct_keys=len(owners),cross_name_collisions=sorted(collisions))


if __name__=='__main__':
    r=screen()
    (ROOT/'catalog_screen.json').write_text(json.dumps(r,indent=2)+'\n')
    print(r)
