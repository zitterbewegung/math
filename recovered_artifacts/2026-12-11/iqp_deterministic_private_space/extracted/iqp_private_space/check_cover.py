"""Universal-cover, contamination, negative and independent small-input checks."""
from itertools import combinations
from random import Random
from contraction_cover import (FIVE, certified_private_space, cover_steps,
    deterministic_plan, recover_contraction_span, universal_seven_spaces, _front_spaces,
    randomized_upper_bound, confidence_groups)
from geometry import Span, combine, contract, slices
from check_extension import make_family
from verify_geometry import make_forms
from large_audit import reference


def same_space(a, b):
    return len(Span(a)) == len(Span(b)) == len(Span(list(a)+list(b)))


def main():
    assert len(FIVE) == len(set(FIVE)) == 2667
    for points in FIVE:
        assert len(points) == 31 and len(Span(points)) == 5

    # Force the algebraic evaluation family by disabling hash-based prefixes.
    for seed in (5,15,111):
        for b in (6,8):
            n, f, modules = make_family(2,[(0,1)],b,seed)
            w, groups, meta = certified_private_space(n,f,front_count=0)
            assert same_space(w,modules[0]) and same_space(w,groups[0])
            t = slices(f,n)
            truth = Span(v for v in range(1<<n) if len(Span(contract(t,v)))<=4)
            assert same_space(w,truth.rows())
    print('Six forced universal-tail recoveries with independent exhaustive rank spans.')
    # Direct determinant-free proof check for all rank-7 maps in dimension 8:
    # kernels are the 255 rational lines. Each must miss a returned 7-space.
    missing = set(range(1,256))
    for h in universal_seven_spaces(8):
        sp = Span(h)
        missing &= {combine(sp.rows(), k) for k in range(1,1<<7)}
        if not missing:
            break
    assert not missing
    print('All 255 rank-seven quotient kernels in dimension eight covered.')

    # Regardless of promise, low-rank vectors survive each individually tested flat.
    rng = Random(43)
    for _ in range(5):
        n = 8
        f = {sum(1<<i for i in c) for c in combinations(range(n),3) if rng.getrandbits(1)}
        t = slices(f,n)
        truth = Span(x for x in range(1<<n) if len(Span(contract(t,x)))<=4).rows()
        h = next(_front_spaces(n,1))
        for flat in FIVE[::47]:
            upper = Span()
            for j in flat:
                upper.extend(Span(contract(t,combine(h,j))).null(n))
            d = len(upper)
            upper.extend(truth)
            assert len(upper) == d
        try:
            deterministic_plan(n,f,planes=[h])
        except ValueError:
            pass
        else:
            raise AssertionError('unexpected acceptance on dense control input')
    print('285 off-promise flat containments and five bounded compiler refusals.')

    # Single active endpoint of a two-edge path: rank T_c = 8. Select a bad
    # first 7-space inside its kernel in the actual scrambled coordinates.
    forms = [(1,2),(2,4)]
    n,f,r,P,g = make_forms(3,forms,77)
    from check_extension import pullback_basis
    c = pullback_basis(P)[2]
    t = slices(f,n)
    k = Span(contract(t,c)).null(n)
    assert len(k) == n-8
    bad = tuple(k[:7])
    upper = [1<<i for i in range(n)]
    for upper, _, _ in cover_steps(t,bad,upper):
        pass
    assert not Span(upper).add(c) and (combine(P,c)&7) == 4
    try:
        recover_contraction_span(n,f,planes=[bad])
    except ValueError:
        pass
    else:
        raise AssertionError('incorrect early stop after an adversarial first group')
    from itertools import chain
    w,_,m = certified_private_space(n,f,planes=chain([bad],universal_seven_spaces(n)))
    assert m['seven_planes']>1 and same_space(w,pullback_basis(P)[r:])
    print('Adversarial prefix retained an outsider. The algebraic continuation recovered W.')

    for r, forms in [(3,[(3,4),(5,2),(1,6)]),(4,[(3,12),(5,10),(1,2),(3,12)])]:
        for seed in (9,33):
            n,f,r,P,g = make_forms(r,forms,seed)
            plan = deterministic_plan(n,f)
            assert same_space(plan.cols[r:],pullback_basis(P)[r:])
            labels = [rng.getrandbits(n) for _ in range(32)]
            for y,(b,e) in zip(labels,reference(n,r,P,g,forms,labels)):
                a,h = plan.amplitude(y)
                assert a*(1<<e) == b*(1<<h)
    print('128 signed comparisons with arbitrary, shared and repeated control planes.')
    assert confidence_groups(172,8)[0] == 3 and confidence_groups(172,6)[0] == 7
    counts = []
    for b in (6,8):
        n,f,blocks = make_family(2,[(0,1)],b,117)
        truth = blocks[0]
        for seed in range(12):
            w,meta = randomized_upper_bound(slices(f,n),min_block=b,rng=Random(seed))
            assert len(Span(w+truth)) == len(w)
            counts.append(same_space(w,truth))
    print(f'Fixed-confidence schedule, 24 one-sided trials, {sum(counts)} exact recoveries.')
    print('All contraction-cover checks passed.')


if __name__ == '__main__':
    main()
