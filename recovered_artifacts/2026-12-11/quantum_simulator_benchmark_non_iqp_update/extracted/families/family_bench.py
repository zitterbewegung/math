"""Seven structured quantum algorithms, each compared with a matching dense reference.

Run: OPENBLAS_NUM_THREADS=1 python family_bench.py --out results.json
Floating-point timings include the structural discovery applicable to each public
descriptor. NumPy/SciPy imports, fixtures and cross-checks are outside the timers.
"""
import argparse
import json
import math
import platform
import statistics
import time
from functools import partial
from itertools import combinations
from pathlib import Path
import numpy as np
import scipy
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import expm_multiply


def measure(fn, repeats):
    elapsed = []
    for _ in range(repeats):
        start = time.perf_counter()
        result = fn()
        elapsed.append(time.perf_counter() - start)
    return result, statistics.median(elapsed)


def grover_dense(n, mark, rounds, y):
    psi = np.full(1 << n, 2.0 ** (-n / 2))
    for _ in range(rounds):
        psi[mark] *= -1
        psi = 2 * psi.mean() - psi
    return float(psi[y] ** 2)


def grover_singleton(n, mark, rounds, y):
    """Public equality oracle implies M=1. One equality test labels query y."""
    theta = math.asin(2.0 ** (-n / 2))
    angle = (2 * rounds + 1) * theta
    return math.sin(angle)**2 if y == mark else math.cos(angle)**2 / ((1 << n) - 1)


def simon_linear(n, rows, y):
    """Fourier measurement of a reversible evaluation of a public linear map."""
    pivots = {}
    for row in rows:
        while row:
            pivot = row.bit_length() - 1
            if pivot not in pivots:
                pivots[pivot] = row
                break
            row ^= pivots[pivot]
    z = y
    for j in sorted(pivots, reverse=True):
        if (z >> j) & 1:
            z ^= pivots[j]
    return 0.0 if z else 2.0 ** (-len(pivots))


def simon_dense(n, rows, y):
    count = 1 << n
    psi = np.zeros((count, count), dtype=float)
    for x in range(count):
        value = sum(((x & row).bit_count() % 2) << j for j, row in enumerate(rows))
        psi[x, value] = 1 / math.sqrt(count)
    # Walsh transform of input register; the target remains coherent.
    for j in range(n):
        stride = 1 << j
        cube = psi.reshape(-1, 2, stride, count)
        a, b = cube[:, 0].copy(), cube[:, 1].copy()
        cube[:, 0] = (a + b) / math.sqrt(2)
        cube[:, 1] = (a - b) / math.sqrt(2)
    return float(psi[y] @ psi[y])


def qft_product(factors, y):
    n = len(factors)
    amp = 1 + 0j
    for j, (a, b) in enumerate(factors):
        phase = 2 * math.pi * (((1 << j)*y) % (1 << n)) / (1 << n)
        amp *= (a + b*np.exp(1j*phase)) / math.sqrt(2)
    return float(abs(amp)**2)


def qft_dense(factors, y):
    state = np.array([1.0 + 0j])
    for factor in reversed(factors):
        state = np.kron(state, factor)
    return float(abs(np.fft.ifft(state, norm='ortho')[y])**2)


def normalized_geom_square(length, numerator, denominator, norm):
    """|(sum_{j<length} exp(2 pi i j numerator/denominator))/norm|²."""
    residue = numerator % denominator
    if residue == 0:
        return (length / norm)**2
    # Reduce numerator first, avoiding catastrophic cancellation at a resonance.
    small = min(residue, denominator - residue)
    high = (length * residue) % denominator
    high = min(high, denominator - high)
    return (math.sin(math.pi * high / denominator) /
            (norm * math.sin(math.pi * small / denominator)))**2


def qpe_diagonal(m, terms, input_bits, y, denominator):
    """Public U has phases exp(2pi i sum a_S Z_S / denominator)."""
    exponent = sum(coeff * (-1)**((mask & input_bits).bit_count() % 2)
                   for mask, coeff in terms)
    Q = 1 << m
    return normalized_geom_square(Q, exponent*Q-y*denominator, Q*denominator, Q)


def qpe_dense(n, m, terms, input_bits, y, denominator):
    Q = 1 << m
    eigs = np.array([sum(c * (-1)**((mask & x).bit_count() % 2)
                         for mask, c in terms) for x in range(1 << n)])
    psi = np.zeros((Q, 1 << n), dtype=complex)
    psi[:, input_bits] = 1 / math.sqrt(Q)
    indices = np.arange(Q)
    for j in range(m):
        gated = ((indices >> j) & 1).astype(bool)
        residues = ((1 << j) * eigs) % denominator
        psi[gated] *= np.exp(2j * math.pi * residues / denominator)
    return float(np.sum(abs(np.fft.fft(psi, axis=0, norm='ortho')[y])**2))


def order_bsgs(base, modulus):
    if modulus < 2 or math.gcd(base, modulus) != 1:
        raise ValueError('modular order requires a unit and modulus >= 2')
    block = 1 + math.isqrt(modulus - 1)
    baby = {}
    cur = 1
    for i in range(block):
        if cur in baby:
            return i - baby[cur]
        baby[cur] = i
        cur = cur * base % modulus
    step = cur
    for j in range(1, block + 1):
        if cur in baby:
            return j * block - baby[cur]
        cur = cur * step % modulus
    raise AssertionError('order bound violated')


def shor_bin(modulus, base, m, y):
    r = order_bsgs(base, modulus)
    Q = 1 << m
    short, extra = divmod(Q, r)
    return ((r-extra)*normalized_geom_square(short, y*r, Q, Q)
            + extra*normalized_geom_square(short+1, y*r, Q, Q))


def shor_dense(modulus, base, m, y):
    """Explicit ideal modular-function state, followed by counting-register iQFT."""
    Q = 1 << m
    target_states = 1 << (modulus-1).bit_length()
    psi = np.zeros((Q, target_states), dtype=complex)
    value = 1
    for x in range(Q):
        psi[x, value] = 1 / math.sqrt(Q)
        value = value * base % modulus
    return float(np.sum(abs(np.fft.fft(psi, axis=0, norm='ortho')[y])**2))


def qaoa_edge(n, edges, betas, gammas, edge, prune):
    """Compile safe backwards cones from public commuting cost/mixer layers."""
    active = set(edge) if prune else set(range(n))
    reverse_layers = []
    for beta, gamma in reversed(list(zip(betas, gammas))):
        mixers = sorted(active)
        relevant = [(u,v,w) for u,v,w in edges if u in active or v in active]
        active.update(node for u,v,_ in relevant for node in (u,v))
        reverse_layers.append((mixers, relevant, beta, gamma))
    wires = {wire: i for i, wire in enumerate(sorted(active))}
    axis = np.arange(1 << len(wires), dtype=np.int64)
    state = np.full(len(axis), 1/math.sqrt(len(axis)), dtype=complex)
    for mixers, relevant, beta, gamma in reversed(reverse_layers):
        cost = np.zeros(len(axis))
        for u,v,w in relevant:
            cost += w * (((axis >> wires[u]) ^ (axis >> wires[v])) & 1)
        state *= np.exp(-1j*gamma*cost)
        for u in mixers:
            bit = 1 << wires[u]
            blocks = state.reshape(-1, 2, bit)
            a, b = blocks[:, 0].copy(), blocks[:, 1].copy()
            blocks[:, 0] = math.cos(beta)*a - 1j*math.sin(beta)*b
            blocks[:, 1] = math.cos(beta)*b - 1j*math.sin(beta)*a
    u,v = edge
    cuts = ((axis >> wires[u]) ^ (axis >> wires[v])) & 1
    return float(np.sum(abs(state)**2*cuts)), len(wires)


def chain_hamiltonian(n):
    fields = [((i*5+3) % 13 - 6)/17 for i in range(n)]
    hop = [((i*7+2) % 11 + 3)/15 for i in range(n-1)]
    dens = [((i*3+1) % 9 - 4)/8 for i in range(n-1)]
    return fields, hop, dens


def sector_hamiltonian(n, fields, hop, dens, k=None):
    """Exact basis restriction from the explicitly local, weight-conserving terms."""
    if k is None:
        states = np.arange(1 << n, dtype=np.int64)
    else:
        states = np.array(sorted(sum(1 << i for i in subset)
                                 for subset in combinations(range(n), k)), dtype=np.int64)
    diagonal = np.zeros(len(states))
    indices = np.arange(len(states))
    row, col, data = [], [], []
    for i, h in enumerate(fields):
        diagonal += h*((states >> i) & 1)
    for i, J in enumerate(hop):
        a = (states >> i) & 1
        b = (states >> (i+1)) & 1
        diagonal += dens[i]*(a & b)
        active = a != b
        neighbours = states[active] ^ (3 << i)
        where = neighbours if k is None else np.searchsorted(states, neighbours)
        row.append(indices[active]); col.append(where)
        data.append(np.full(len(where), J))
    return states, csr_matrix((np.concatenate(data+[diagonal]),
                               (np.concatenate(row+[indices]), np.concatenate(col+[indices]))),
                              shape=(len(states),len(states)))


def evolve(n, fields, hop, dens, x, y, t, eps, full):
    k = x.bit_count()
    if y.bit_count() != k:
        return 0j
    states, matrix = sector_hamiltonian(n, fields, hop, dens, None if full else k)
    state = np.zeros(len(states), dtype=complex)
    state[np.searchsorted(states, x)] = 1
    if full:
        result = expm_multiply(-1j*t*matrix, state)
    else:
        z = abs(t)*(sum(map(abs,fields)) + sum(map(abs,hop)) + sum(map(abs,dens)))
        degree = 0
        while z and (z+(degree+1)*math.log(z)-math.lgamma(degree+2) > math.log(eps)):
            degree += 1
        result = state.copy()
        term = state
        for j in range(1,degree+1):
            term = (-1j*t/j)*(matrix @ term)
            result += term
    return complex(result[np.searchsorted(states,y)])


def execute(out, repeats):
    rows=[]
    def test(label, wires, query, new, dense, detail):
        val, ct = measure(new, repeats)
        ref, dt = measure(dense, repeats)
        err = float(abs(val-ref))
        if err >= 1e-10:
            raise ValueError((label, val, ref, err))
        rows.append(dict(family=label, logical_wires=wires, query=query,
                         specialized_s=ct, dense_reference_s=dt,
                         value_real=float(np.real(val)),value_imag=float(np.imag(val)),
                         absolute_error=err, structural_detail=detail))
        print(label,wires,f'{ct:.6g}',f'{dt:.6g}',f'{err:.3g}',flush=True)

    for n in (10,16):
        mark = (1 << (n-1)) + 7
        iterations = round(math.pi*math.sqrt(1 << n)/4 - .5)
        args = (n,mark,iterations,mark)
        test('Grover',n,'one output probability',partial(grover_singleton,*args),
             partial(grover_dense,*args),f'explicit singleton predicate; iterations={iterations}')
    for n in (6,8):
        # Map x_i XOR x_(n-1), i<n-1, with an inert zero output line.
        rows_gf = [(1 << j) | (1 << (n-1)) for j in range(n-1)] + [0]
        y = 3
        args = (n,rows_gf,y)
        test('Simon',2*n,'one input-register output probability',partial(simon_linear,*args),
             partial(simon_dense,*args),'public GF(2) evaluation rows; rank found, period absent')
    for n in (10,16):
        y=(1 << (n-2))+3
        factors=[]
        for j in range(n):
            angle=2*math.pi*((y*(1<<j)) % (1 << n)) / (1 << n)
            beta=.64+.01*((13*j)%9)
            factors.append((math.cos(beta),math.sin(beta)*np.exp(-1j*(angle+.06))))
        test('QFT',n,'one output probability',partial(qft_product,factors,y),
             partial(qft_dense,factors,y),'public independent product inputs; positive-sign QFT')
    for n,m in ((4,7),(6,10)):
        terms=[(1 << i,3*i+1) for i in range(n)]+[(3 << j,5+j) for j in range(n-1)]
        x=5
        e=sum(c*(-1)**((x & mask).bit_count()%2) for mask,c in terms)
        denominator=157
        y=round((1 << m)*((e%denominator)/denominator)) % (1 << m)
        test('Phase estimation',n+m,'one control-register probability',
             partial(qpe_diagonal,m,terms,x,y,denominator),
             partial(qpe_dense,n,m,terms,x,y,denominator),
             f'public local diagonal terms, basis input, eigenphase derived; m={m}')
    for N,base in ((21,2),(55,2)):
        m=2*(N-1).bit_length()
        y=(1 << m)//3
        test('Shor order finding',m+(N-1).bit_length(),'one control-register probability',
             partial(shor_bin,N,base,m,y),partial(shor_dense,N,base,m,y),
             f'N={N}, a={base}; r discovered by BSGS, m={m}; ideal arithmetic oracle semantics')
    for n,p in ((12,2),(18,3)):
        edges=[(j,(j+1)%n, .7 + ((7*j) % 9)/10) for j in range(n)]
        betas=[.22/(j+1)+.07 for j in range(p)]
        gammas=[.33*(j+1)+.06 for j in range(p)]
        args=(n,edges,betas,gammas,(0,1))
        test('QAOA',n,'mean cut indicator of edge (0,1)',
             lambda: qaoa_edge(*args,True)[0],lambda: qaoa_edge(*args,False)[0],
             f'weighted cycle from explicit edges; depth={p}, causal width={2*p+2}')
    # A range-two ring also has p-neighbourhoods confined to an interval.
    # Triangles and inhomogeneous edge weights extend the nearest-neighbour example.
    for n,p in ((16,2),(18,3)):
        edges = [(j,(j+step)%n,.5+((7*j+step) % 11)/10)
                 for step in (1,2) for j in range(n)]
        betas = [.23/(j+1)+.05 for j in range(p)]
        gammas = [.29*(j+1)+.08 for j in range(p)]
        args = (n, edges, betas, gammas, (0,1))
        test('QAOA range-two',n,'mean cut indicator of edge (0,1)',
             lambda: qaoa_edge(*args,True)[0],lambda: qaoa_edge(*args,False)[0],
             f'weighted range-two ring; depth={p}, causal width={min(n,4*p+2)}')
    for n,k in ((11,2),(16,3)):
        fields,hop,dens=chain_hamiltonian(n)
        x=(1 << k)-1
        y=(x ^ (1 << (k-1))) | (1 << k)
        args=(n,fields,hop,dens,x,y,.7,1e-13)
        test('Hamiltonian dynamics',n,'signed complex transition amplitude',
             partial(evolve,*args,False),partial(evolve,*args,True),
             f'inhomogeneous interacting XXZ-type chain; k={k}, dimension={math.comb(n,k)}, Taylor tail <=1e-13')
    report=dict(repeats=repeats, statistic='median fresh computation, seconds, imports excluded',
                python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                platform=platform.platform(), rows=rows)
    Path(out).write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', default='results.json')
    parser.add_argument('--repeats',type=int,default=3)
    args=parser.parse_args()
    if args.repeats<1:
        parser.error('positive repeats required')
    execute(args.out,args.repeats)
