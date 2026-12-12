"""Exact fair-bit sampling of the ideal measured order-finding control register.

The input is a modular multiplier descriptor, not a concealed gate list. Random
choices use Python's reproducible getrandbits; independent fair bits give the
law in the accompanying proof. All branching comparisons use rational bounds.
"""
import argparse
import json
import math
import random
import time
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
from family_bench import normalized_geom_square, order_bsgs, shor_dense, shor_bin


def atan_reciprocal_bounds(q, bits):
    term = F(1,q)
    total = term
    j = 0
    while True:
        previous = total
        j += 1
        term = -term * F(2*j-1,(2*j+1)*q*q)
        total += term
        if abs(term) <= F(1, 1 << bits):
            return min(total,previous), max(total,previous)


@lru_cache(maxsize=64)
def pi_bounds(bits):
    a,b = atan_reciprocal_bounds(5,bits+5)
    c,d = atan_reciprocal_bounds(239,bits+5)
    return 16*a - 4*d, 16*b - 4*c


@lru_cache(maxsize=32768)
def probability_bounds(phase, bits):
    """Enclose (1+cos(2 pi phase))/2 with polynomial-size rational arithmetic."""
    h = phase % 1
    h = min(h,1-h)
    if h == 0:
        return F(1), F(1)
    if h == F(1,2):
        return F(0), F(0)
    if h == F(1,4):
        return F(1,2), F(1,2)
    precision = bits + 4
    lower,upper = pi_bounds(precision)
    low_x,high_x = 2*h*lower,2*h*upper
    scale = 1 << precision
    x = F(low_x*scale//1,scale)
    # |cos(a)-cos(b)|<=|a-b|. At known rational x use the real Taylor bound.
    term=F(1)
    total=term
    j=0
    while True:
        j+=1
        term=-term*x*x/((2*j)*(2*j-1))
        if abs(term) <= F(1,scale):
            break
        total+=term
    err=(abs(term)+high_x-x)/2
    p=(1+total)/2
    return max(F(0),p-err),min(F(1),p+err)


def sample_zero(phase, rng):
    bits = 8
    prefix = rng.getrandbits(bits)
    while True:
        lower,upper = probability_bounds(phase,bits)
        denom=1<<bits
        if F(prefix+1,denom) <= lower:
            return True
        if F(prefix,denom) >= upper:
            return False
        prefix=(prefix << bits) | rng.getrandbits(bits)
        bits *= 2


def phase_bits(m, j, r, low, k):
    return F(((1 << (m-k))*j) % r, r)-F(low, 1 << k)


def sample_known_order(m, r, rng):
    j=rng.randrange(r)
    low=0
    for k in range(1,m+1):
        if not sample_zero(phase_bits(m,j,r,low,k),rng):
            low |= 1 << (k-1)
    return low


def reference_check(m, r):
    Q=1 << m
    maxerr=0
    for j in range(r):
        total=0
        for y in range(Q):
            prob=1
            for k in range(1,m+1):
                low=y% (1 << (k-1))
                lo,hi=probability_bounds(phase_bits(m,j,r,low,k),40)
                assert hi-lo < F(1,1<<40)
                p = float((lo+hi)/2)
                prob *= 1-p if y & (1 << (k-1)) else p
            target=normalized_geom_square(Q,j*Q-y*r,r*Q,Q)
            maxerr=max(maxerr,abs(prob-target))
            total+=prob
        assert abs(total-1)<1e-10
    return maxerr


def main(out):
    # Many varied orders check the first-collision certificate without factoring.
    count=0
    for N in range(2,101):
        for a in range(1,N):
            if math.gcd(a,N)!=1:
                continue
            p=a%N
            r=1
            while p!=1:
                p=p*a%N
                r+=1
            assert order_bsgs(a,N)==r
            count+=1
    eps=max(reference_check(5,r) for r in (1,3,4,6,7))
    # Summing over all r eigenphase kernels equals the two-length orbit formula.
    for N,a,m in ((15,2,5),(21,2,5),(35,2,5)):
        Q=1<<m
        r=order_bsgs(a,N)
        for y in range(Q):
            mixture=sum(normalized_geom_square(Q,j*Q-y*r,Q*r,Q) for j in range(r))/r
            assert abs(mixture-shor_bin(N,a,m,y))<1e-13
            assert abs(mixture-shor_dense(N,a,m,y))<1e-13
    assert eps < 1e-10
    pi_bounds.cache_clear()
    probability_bounds.cache_clear()
    N,a=21,2
    m=2*(N-1).bit_length()
    rng=random.Random(73321)
    start=time.perf_counter()
    r=order_bsgs(a,N)
    first=sample_known_order(m,r,rng)
    cold=time.perf_counter()-start
    start=time.perf_counter()
    hist=Counter(sample_known_order(m,r,rng) for _ in range(1000))
    warm=time.perf_counter()-start
    report=dict(order_tests=count,probability_factorization_eigenphase_bin_checks=32*(1+3+4+6+7),
                max_conventional_float_check_error=eps,mixture_vs_dense_bins=96,
                modulus=N,base=a,discovered_order=r,counting_qubits=m,seed=73321,
                cold_order_plus_first_sample_s=cold,first_sample=first,
                warm_1000_exact_draws_s=warm,distinct_observed=len(hist),
                total_draws=sum(hist.values()),most_common=hist.most_common(8),
                uniform_bits='seeded getrandbits; mathematical sampler assumes fair bits',
                times='one run with conditional-bound cache; excludes imports')
    Path(out).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',default='order_sampling.json')
    main(ap.parse_args().out)
