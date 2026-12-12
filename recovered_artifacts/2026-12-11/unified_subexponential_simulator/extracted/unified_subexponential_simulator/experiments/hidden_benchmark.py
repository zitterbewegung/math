"""Independent signed reference for a hidden two-class, disjoint-defect family."""
from itertools import combinations,product
from math import comb
from pathlib import Path
from random import Random
from time import perf_counter
import csv

ROOT=Path(__file__).resolve().parents[1]


def fixture(n,seed):
    rng=Random(seed)
    perm=list(range(n)); rng.shuffle(perm)
    colours=[0]*n
    for tag,v in enumerate(perm):
        colours[v]=int(tag>=n//2)
    blocks=[perm[i:i+3] for i in range(0,n,3)]
    phase={}
    for t in combinations(range(n),3):
        if sum(colours[v] for v in t)%2==0:
            phase[sum(1<<v for v in t)]=4
    for t in blocks:
        mask=sum(1<<v for v in t)
        if mask in phase:
            del phase[mask]
        else:
            phase[mask]=4
    outcome=rng.randrange(1<<n)
    for v in range(n):
        if outcome>>v&1:
            phase[1<<v]=4
    return colours,blocks,outcome,phase


def independent_gap(colours,blocks,outcome):
    # The oracle receives the private generator labels. Count both classes
    # mod four by a direct recurrence over eight local assignments per triple.
    table={(0,0):1}
    for block in blocks:
        message={}
        for bits in product((0,1),repeat=3):
            a=sum(bit for v,bit in zip(block,bits) if colours[v]==0)
            b=sum(bits)-a
            negative=(all(bits) + sum(bit*((outcome>>v)&1) for v,bit in zip(block,bits)))%2
            message[a,b]=message.get((a,b),0)+(1-2*negative)
        nxt={}
        for (a,b),count in table.items():
            for (c,d),coef in message.items():
                key=((a+c)%4,(b+d)%4)
                nxt[key]=nxt.get(key,0)+count*coef
        table=nxt
    # The included-background triples have either zero or two class-one vertices.
    return sum(count*(-1 if (comb(a,3)+a*comb(b,2))%2 else 1)
               for (a,b),count in table.items())


def main():
    from unified_qsim import SimulatorConfig, UnifiedSimulator
    from unified_qsim.hidden_colours import discover_hidden_colours,hidden_sum
    from unified_qsim.width_elimination import WidthEliminator
    results=[]
    for n in (12,24,48,96):
        colours,blocks,outcome,phase=fixture(n,1782+n)
        expected=independent_gap(colours,blocks,outcome)
        start=perf_counter()
        certificate=discover_hidden_colours(n,phase)
        detected=perf_counter()
        assert certificate is not None
        stats={}
        observed=hidden_sum(certificate,WidthEliminator(),stats)
        end=perf_counter()
        assert observed==(expected,0,0,0)
        recovered=list(certificate.colours)
        assert recovered==colours or recovered==[1-c for c in colours]
        had=[("H",v) for v in range(n)]
        gates=had+[("CCZ",*(v for v in range(n) if m>>v&1))
                   for m in phase if m.bit_count()==3]+had
        start_public=perf_counter()
        sim=UnifiedSimulator(n,gates,config=SimulatorConfig(enable_colour_reduction=True))
        compiled=perf_counter()
        amplitude=sim.amplitude(outcome)
        finished=perf_counter()
        assert amplitude.coefficients==(expected,0,0,0) and amplitude.sqrt2_exponent==2*n
        assert sim.colour_iqp is not None
        results.append(dict(n=n,terms=len(phase),gate_count=len(gates),
                            native_compile_s=compiled-start_public,native_query_s=finished-compiled,
                            native_total_s=finished-start_public,outcome=outcome,signed_gap=expected,
                            exact=True,detected_up_to_swap=True,defects=certificate.defect_count,
                            nonzero_modes=len(certificate.modes),width=stats['width_max_actual'],
                            discover_s=detected-start,contract_s=end-detected,total_s=end-start))
    with (ROOT/'results/hidden_colours.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=results[0]);w.writeheader();w.writerows(results)
    print(results[-1])


if __name__=='__main__':
    main()
