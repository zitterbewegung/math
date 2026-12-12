"""Unplanted dense Boolean cubics; track acceptance separately from exact results."""
from itertools import combinations
import json
from pathlib import Path
from random import Random

import numpy as np
from unified_qsim import SimulatorConfig, UnifiedSimulator

ROOT=Path(__file__).resolve().parents[1]


def main():
    rng=Random(591112)
    results=[]
    for n in (10,12):
        assignments=np.arange(1<<n,dtype=np.uint32)
        for instance in range(12):
            triples=[t for t in combinations(range(n),3) if rng.randrange(2)]
            target=rng.randrange(1<<n)
            signs=np.zeros(len(assignments),dtype=bool)
            for t in triples:
                mask=sum(1<<v for v in t)
                signs ^= (assignments & mask)==mask
            for v in range(n):
                if target>>v&1:
                    signs ^= ((assignments>>v)&1).astype(bool)
            reference=(1<<n)-2*int(signs.sum())
            had=[("H",v) for v in range(n)]
            sim=UnifiedSimulator(n,had+[("CCZ",*t) for t in triples]+had,
                config=SimulatorConfig(enable_width_reduction=True,enable_colour_reduction=True,width_limit=3,max_seconds=10))
            a=sim.amplitude(target)
            assert a.coefficients[1:]==(0,0,0) and a.sqrt2_exponent%2==0
            assert a.coefficients[0]*(1<<n)==reference*(1<<(a.sqrt2_exponent//2))
            stats=sim.stats()["contraction"]
            results.append(dict(n=n,instance=instance,triples=len(triples),outcome=target,
                                signed_gap=reference,matched=True,
                                background_found=bool(sim.weight_iqp),hidden_classes_verified=sim.colour_iqp is not None,
                                hidden_contraction_completed=bool(stats.get("hidden_colours_hits",0)),
                                fourier_contraction_completed=bool(stats.get("weight_hits",0)),
                                width_calls=stats.get("width_calls",0),width_hits=stats.get("width_accepts",0)))
    (ROOT/"results/random_controls.json").write_text(json.dumps(results,indent=2)+"\n")
    print(len(results),"matched,",sum(r["fourier_contraction_completed"] for r in results),"Fourier hits")


if __name__=="__main__":
    main()
