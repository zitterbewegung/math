"""Find the first odd two-braid in the listed family invisible to the fitted fingerprint."""
import json
import sys
from quandle_profile import ROOT, Q, load_tables
from gaps.quandles.alternate import scalar_count
from gaps.quandles.colorings import count_colors
sys.path.insert(0,str(ROOT/'forward/engine'))
from alexander import coefficients


def main():
    fitted=json.loads((ROOT/'gaps/results/profile.json').read_text())['minimum_subcatalog']
    tables=load_tables()
    a=[1,[]]
    reference={n:count_colors(a,tables[n]) for n in fitted}
    for k in range(3,202,2):
        b=[2,[1]*k]
        counts={n:count_colors(b,tables[n]) for n in fitted}
        if counts != reference:continue
        if any(scalar_count(b,tables[n])!=counts[n] for n in fitted):raise ValueError('independent count mismatch')
        polys=[coefficients(z) for z in [a,b]]
        determinants=[abs(sum(c*(-1)**i for i,c in enumerate(poly))) for poly in polys]
        if determinants[0]==determinants[1]:raise ValueError('expected a distinct knot')
        record=dict(pair=[a,b],family='unknot versus T(2,k)',k=k,profiles=[reference,counts],
                    alexander=polys,determinants=determinants)
        (ROOT/'gaps/results/torus_control.json').write_text(json.dumps(record,indent=2)+'\n')
        print(json.dumps(record))
        return
    raise ValueError('no match in the bounded search')


if __name__=='__main__':main()
