"""Cold comparison on identical phase objects, ground truth excluded from compilers."""
import csv
from fractions import Fraction
from random import Random
from time import perf_counter
from pathlib import Path
from contraction_cover import deterministic_plan
from geometry import GeometryPlan, combine
from verify_geometry import make_forms, walsh
from large_audit import reference


def main():
    results = []
    checks = 0
    for r in (2,3,5,10,14,20):
        edges = [(1 << i,1 << (i+1)) for i in range(r-1)]
        n, f, _, transform, original = make_forms(r, edges, 77)
        repeats = 3 if r == 20 else 1
        for trial in range(repeats):
            plans = {}
            times = {}
            order = ('cover','consensus') if (r+trial)%2 else ('consensus','cover')
            for method in order:
                t = perf_counter()
                plan = (deterministic_plan(n, f) if method == 'cover'
                        else GeometryPlan(n, f, seed=42))
                times[method] = perf_counter()-t
                plans[method] = plan
                assert plan.d == n-r and all(combine(transform,w) >> 0 & ((1 << r)-1) == 0
                                             for w in plan.cols[r:])
            p = plans['cover']
            if trial == 0:
                rng = Random(205+n)
                if n == 10:
                    amplitudes = [(y,(int(a),n)) for y,a in enumerate(walsh(n,f))]
                else:
                    labels = [rng.getrandbits(n) for _ in range(64)]
                    amplitudes = zip(labels, reference(n,r,transform,original,edges,labels))
                for y,(b,h) in amplitudes:
                    for plan in plans.values():
                        a,e = plan.amplitude(y)
                        assert a*(1 << h) == b*(1 << e)
                    checks += 1
                # Warm samples are drawn after cold measurements.
                count = 1000 if r == 20 else 100
                t = perf_counter()
                outputs = [p.sample(rng) for _ in range(count)]
                sampling = perf_counter()-t
                assert all(p.probability(y)>0 for y in outputs[:16])
            else:
                count, sampling = 0, ''
            m = p.metadata
            row = dict(n=n,r=r,terms=len(f),trial=trial+1,order='/'.join(order),
                       consensus_cold_s=times['consensus'],cover_cold_s=times['cover'],
                       input_s=m['input_seconds'],tensor_discovery_s=m['tensor_discovery_seconds'],
                       verification_and_phase_s=m['verification_and_phase_seconds'],
                       planes=m['seven_planes'],last_flat=m['last_flat'],samples=count,
                       warm_sampling_s=sampling)
            print(row,flush=True)
            results.append(row)
    print('Independent signed outputs checked for both compilers:', checks)
    with Path('comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=results[0])
        writer.writeheader()
        writer.writerows(results)


if __name__ == '__main__':
    main()
