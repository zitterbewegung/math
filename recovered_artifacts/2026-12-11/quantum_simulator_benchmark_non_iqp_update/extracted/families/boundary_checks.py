"""Small deterministic coverage and refusal examples for the family analysis."""
import itertools
import json
import math
import random
from pathlib import Path
from family_bench import qaoa_edge


def simon_period_by_queries(n, evaluate):
    """A query set whose pairwise XORs cover the whole vector space."""
    split = n//2
    left = range(1 << split)
    right = (i << split for i in range(1, 1 << (n-split)))
    seen = {}
    for count,x in enumerate(itertools.chain(left,right),1):
        val = evaluate(x)
        if val in seen:
            return seen[val] ^ x,count
        seen[val] = x
    raise ValueError('no collision under the promised nonzero period')


def random_pair_oracle(n, h, rng):
    # Generate public black-box input. The solver sees only the lookup function.
    pairs=sorted({min(x,x^h) for x in range(1<<n)})
    values=list(range(1<<n))
    rng.shuffle(values)
    labels=dict(zip(pairs,values))
    return lambda x: labels[min(x,x ^ h)]


def main():
    rng = random.Random(11095)
    count=0
    max_queries=0
    for n in range(2,9):
        for h in range(1,1 << n):
            oracle = random_pair_oracle(n,h,rng)
            actual,k = simon_period_by_queries(n,oracle)
            assert actual == h and k <= (1 << (n//2))+(1 << (n-n//2))-1
            max_queries=max(max_queries,k)
            count+=1

    n=9
    complete=[(i,j,1+((3*i+j)%7)/10) for i,j in itertools.combinations(range(n),2)]
    edge, width = qaoa_edge(n,complete,[.21],[.43],(0,1),True)
    ref,_ = qaoa_edge(n,complete,[.21],[.43],(0,1),False)
    assert width == n and abs(edge-ref)<1e-12
    # QFT|0> is uniform. A premature measurement followed by inverse QFT
    # returns zero with probability 1/2^n instead of one.
    measured_qft_return = 1/(1<<n)
    assert measured_qft_return < 1
    # One X changes Hamming weight, so a transverse drive leaks from weight zero.
    theta=math.pi/4
    leakage=math.sin(theta)**2
    assert abs(leakage-.5)<1e-12
    results=dict(simon_nonlinear_oracle_periods=count,maximum_queries=max_queries,
                 max_problem_size_n=8,
                 dense_qaoa_vertices=n,depth=1,active_light_cone=width,
                 qft_inverse_return_after_dephasing=measured_qft_return,
                 coherent_qft_inverse_return=1,
                 transverse_term_weight_zero_leakage=leakage,
                 half_filling_dimension_100=math.comb(100,50),
                 conclusion='passing examples check discovery; refusal examples only concern this certificate')
    print(json.dumps(results,indent=2))


if __name__=='__main__':
    main()
