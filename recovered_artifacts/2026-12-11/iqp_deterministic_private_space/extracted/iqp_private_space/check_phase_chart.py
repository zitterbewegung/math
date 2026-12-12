"""Verify signs, complete small spectra and phase-compiler timing from supplied W."""
from random import Random
from time import perf_counter
from phase_chart import SignedChartPlan
from check_extension import pullback_basis
from fast_basis import fast_transform
from fibre import evaluate, family, random_basis
from geometry import combine
from verify_geometry import make_forms
from large_audit import reference


def full_walsh(n, f):
    table = [1-2*evaluate(f, x) for x in range(1 << n)]
    step = 1
    while step < len(table):
        for start in range(0, len(table), 2*step):
            for j in range(start, start+step):
                a, b = table[j], table[j+step]
                table[j], table[j+step] = a+b, a-b
        step *= 2
    return table


def scrambled_w(cols, r):
    basis = pullback_basis(cols)[r:]
    return [combine(basis, z) for z in random_basis(len(basis), Random(114))]


def test_small():
    checks = 0
    signs = set()
    for seed in range(10):
        n, f, r, p, _ = family([(0,1)],seed=seed)
        plan = SignedChartPlan(n, f, scrambled_w(p,r))
        signs.update(x for m in plan.metadata["modules"] for x in m["sign_truth_table"])
        for y, actual in enumerate(full_walsh(n,f)):
            a, e = plan.amplitude(y)
            assert a*(1 << n) == actual*(1 << e)
            checks += 1
    assert signs == {0,1}
    print(f"{checks} complete-spectrum signed amplitude comparisons; both Gauss signs observed.")
    # A cubic residual, a base cross-block quadratic, and a singular affine
    # fibre each require refusal by this compiler.
    n, _, r, p, raw = family([(0,1),(1,2)],seed=77,scramble=False)
    w = [1 << j for j in range(r,n)]
    for bad, reason in ((raw ^ {7}, "conditional dual exceeds"),
                        (raw ^ {(1<<r)|(1<<(r+8))}, "cross-block polar"),
                        ({x for x in raw if x.bit_count()==3}, None)):
        try:
            SignedChartPlan(n,bad,w)
        except ValueError as e:
            assert reason is None or reason in str(e)
        else:
            raise AssertionError("expected certificate refusal")
    print("Three signed-backend negative controls rejected.")


def main():
    test_small()
    rng = Random(998)
    print("n,r,terms,chart_plan_from_anf_W_seconds,reference_amplitudes")
    for r in (3,5,10,14,20):
        forms = [(1 << j,1 << (j+1)) for j in range(r-1)]
        n,f,r,p,g = make_forms(r, forms, 77)
        w = scrambled_w(p,r)
        start = perf_counter()
        plan = SignedChartPlan(n,f,w)
        elapsed = perf_counter()-start
        labels = [rng.getrandbits(n) for _ in range(64)]
        for y,(b,h) in zip(labels,reference(n,r,p,g,forms,labels)):
            a,e = plan.amplitude(y)
            assert a*(1 << h) == b*(1 << e)
        print(f"{n},{r},{len(f)},{elapsed:.6f},64",flush=True)


if __name__ == '__main__':
    main()
