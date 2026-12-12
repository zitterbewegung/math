"""Reproduce the geometric certificate checks and the supplied-witness timings."""
from itertools import combinations
from pathlib import Path
from random import Random
import sys
from time import perf_counter

from verify_extension import verify_rank_span, verify_rank_span_tensor, verify_private_basis_tensor

here = Path(__file__).resolve().parent
for candidate in [here / 'baseline' / 'iqp_geometry', here / 'iqp_geometry', here]:
    if (candidate / 'geometry.py').is_file():
        sys.path.insert(0, str(candidate))
        break
from geometry import Span, combine, contract, inverse_matrix, slices
from fast_basis import fast_transform
from fibre import B1, B2, random_basis


def pullback_basis(cols):
    inverse = list(inverse_matrix(tuple(cols)))
    assert all(combine(cols, v) == 1 << i for i, v in enumerate(inverse))
    return inverse


def six_forms():
    # Multiplication by x in F_2[x]/(x^3+x+1). Both M and M+I are units.
    first = {(i, i + 3) for i in range(3)}
    second = {(i, j+3) for i, row in enumerate((4, 5, 2))
              for j in range(3) if row >> j & 1}
    return (first, second)


def make_family(r, blocks, b, seed):
    if b == 6:
        first, second = six_forms()
    else:
        first, second = [
            {(i, j) for i, j in combinations(range(8), 2) if mat[i] >> j & 1}
            for mat in [B1, B2]]
    n = r + b * len(blocks)
    f = set()
    for t, edge in enumerate(blocks):
        for k, form in zip(edge, (first, second)):
            for i, j in form:
                f.add((1 << k) | (1 << (r + b*t + i)) | (1 << (r + b*t + j)))
    cols = random_basis(n, Random(seed))
    inverse = pullback_basis(cols)
    modules = [inverse[r + b*t:r+b*(t+1)] for t in range(len(blocks))]
    return n, fast_transform(f, cols), modules


def require_reject(n, f, groups):
    try:
        verify_rank_span(n, f, groups)
    except ValueError:
        return
    raise AssertionError("invalid witness passed")


def exhaustive():
    checked = 0
    for b in (6, 8):
        for seed in range(10):
            n, f, groups = make_family(2, [(0, 1)], b, seed)
            cert = verify_rank_span(n, f, groups)
            t = slices(f, n)
            assert cert == verify_rank_span_tensor(n,t,groups)
            assert cert == verify_private_basis_tensor(n, t, groups[0])[0]
            actual = Span(v for v in range(1 << n)
                          if len(Span(contract(t, v))) <= 4)
            assert len(actual) == b and not any(actual.add(v) for v in groups[0])
            require_reject(n, f, [groups[0][:-1]])
            require_reject(n, f, [groups[0][:-1] + groups[0][:1]])
            require_reject(n, set(), groups)
            checked += 1 << n
    # A cubic perturbation supported entirely within W must be rejected.
    forms = six_forms()
    f = {(1 << k) | (1 << (i + 2)) | (1 << (j + 2))
         for k, pairs in enumerate(forms) for i, j in pairs}
    groups = [[1 << i for i in range(2, 8)]]
    require_reject(8, f | {4 | 8 | 16}, groups)
    require_reject(9, f, groups)
    f_singular = set(f)
    # Remove all second-form edges meeting one private coordinate.
    f_singular = {term for term in f_singular if not (term & 2 and term & 4)}
    require_reject(8, f_singular, groups)
    print(f"Exhaustive comparisons covered {checked} contractions on 20 scrambled tensors.")
    print("All 63 malformed, rank-gap, and degeneracy checks rejected as required.")


def main():
    exhaustive()
    # Repeated equal control kernels merge in general supplier-scrambled W bases.
    n, f, g = make_family(3, [(0,1), (1,2), (0,1)], 6, 613)
    t = slices(f,n)
    raw = sum(g, [])
    mixed = [combine(raw, v) for v in random_basis(len(raw), Random(114))]
    cert, parts = verify_private_basis_tensor(n,t,mixed)
    assert sorted(map(len,parts)) == [6,12]
    assert cert == verify_rank_span_tensor(n,t,parts)
    print("Coincident-kernel six-dimensional blocks merged into dimensions 6 and 12.")
    print("n,r,blocks,b,seed,anf_terms,verify_anf_seconds,verify_tensor_seconds,W_only_tensor_seconds")
    for r in (3, 5, 10, 14, 20):
        n, f, groups = make_family(r, [(j,j+1) for j in range(r-1)], 8, 77)
        t = slices(f, n)
        start = perf_counter()
        a = verify_rank_span(n,f,groups)
        mid = perf_counter()
        b = verify_rank_span_tensor(n,t,groups)
        end = perf_counter()
        raw = sum(groups, [])
        mixed = [combine(raw, v) for v in random_basis(len(raw), Random(114))]
        start_w = perf_counter()
        c, parts = verify_private_basis_tensor(n, t, mixed)
        end_w = perf_counter()
        assert a == b == c and verify_rank_span_tensor(n,t,parts) == c
        print(f"{n},{r},{r-1},8,77,{len(f)},{mid-start:.6f},{end-mid:.6f},{end_w-start_w:.6f}",flush=True)


if __name__ == "__main__":
    main()
