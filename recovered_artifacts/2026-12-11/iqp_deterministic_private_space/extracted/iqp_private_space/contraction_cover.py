"""Deterministic upper bounds for the span of binary contraction ranks <= 4.

Dependencies are in the unchanged baseline/iqp_geometry directory of the bundle.
The promise-mode API additionally uses exact private-cube vanishing as a stop
condition. It takes an ANF and dimension only. The complete cover has a high
worst-case constant and is lazy.
"""
from itertools import combinations
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent / "baseline" / "iqp_geometry"
sys.path.insert(0, str(BASE))
from geometry import Span, bits, combine, contract, intersection
from verify_extension import _chart, _cubic_slices
from itertools import chain


def _remainder(a, b):
    while a.bit_length() >= b.bit_length():
        a ^= b << (a.bit_length() - b.bit_length())
    return a


def _gcd(a, b):
    while b:
        a, b = b, _remainder(a, b)
    return a


def _mul(a, b, modulus):
    out = 0
    while b:
        if b & 1:
            out ^= a
        b >>= 1
        a <<= 1
        if a.bit_length() == modulus.bit_length():
            a ^= modulus
    return out


def _modulus(degree):
    # Rabin irreducibility via gcd at every degree through floor(m/2).
    for p in range((1 << degree) | 1, 1 << (degree+1), 2):
        x = 2
        for _ in range(degree // 2):
            x = _mul(x, x, p)
            if _gcd(x ^ 2, p) != 1:
                break
        else:
            return p
    raise ArithmeticError("could not construct the binary extension field")


def universal_seven_spaces(n):
    """For every rank-seven binary quotient, one output maps onto it."""
    m = (127 * (n-1)).bit_length()
    p = _modulus(m)
    for a in range(1 << m):
        columns = [0] * m
        power = 1
        for i in range(n):
            for j in bits(power):
                columns[j] |= 1 << i
            power = _mul(power, a, p)
        for seven in combinations(columns, 7):
            if len(Span(seven)) == 7:
                yield seven


def _five_planes():
    # Split by the five pivot columns in a reduced row-echelon basis.
    for pivots in combinations(range(7), 5):
        cells = [(i, j) for i, p in enumerate(pivots)
                 for j in range(p+1,7) if j not in pivots]
        for assignment in range(1 << len(cells)):
            rows = [1 << p for p in pivots]
            for k in bits(assignment):
                i, j = cells[k]
                rows[i] |= 1 << j
            yield tuple(sorted(combine(rows,k) for k in range(1,32)))


FIVE = tuple(_five_planes())


def _front_spaces(n, count):
    # Fixed dense probes for the fast path; the proof uses the universal tail.
    from hashlib import shake_256
    for idx in range(count):
        space = Span()
        j = 0
        while len(space) < 7 and j < 32:
            key = f"iqp-cover-v1/{n}/{idx}/{j}".encode("ascii")
            v = int.from_bytes(shake_256(key).digest((n+7)//8), "little")
            space.add(v & ((1 << n)-1))
            j += 1
        for i in range(n):
            if len(space) == 7:
                break
            space.add(1 << i)
        yield space.rows()


def _cube_vanishes(n, tensor, upper):
    """Systematic chart checks the private cubic restriction without an ANF rebase."""
    private_mask, _, directions, corrections = _chart(n, upper)
    private = list(bits(private_mask))
    supports = [list(bits(v)) for v in directions]
    for ii, i in enumerate(private):
        a = contract(tensor, directions[i])
        for j in private[ii+1:]:
            row = 0
            for k in supports[j]:
                row ^= a[k]
            new = row
            for c, correction in corrections:
                if (row >> c) & 1:
                    new ^= correction
            if new & private_mask:
                return False
    return True


def cover_steps(tensor, seven, upper):
    """Compute bounds after each five-plane that strictly improves the upper space."""
    n = len(tensor)
    points = [combine(seven, i) for i in range(128)]
    kernels = {}
    partial = {(): {}}

    def extend(pivots, indices):
        line_sum = Span()
        line_sum.piv = pivots.copy()
        for j in indices:
            if j not in kernels:
                kernels[j] = Span(contract(tensor, points[j])).null(n)
            line_sum.extend(kernels[j])
            if len(line_sum) == n:
                return None
        return line_sum.piv

    for number, plane in enumerate(FIVE, 1):
        pivots = partial[()]
        start = 0
        # Sorted points share their first 1, 3, 7 or 15 entries with
        # other five-planes. A full prefix discharges all its extensions.
        for end in (1, 3, 7, 15):
            key = plane[:end]
            if key not in partial:
                partial[key] = extend(pivots, plane[start:end])
            pivots = partial[key]
            if pivots is None:
                break
            start = end
        if pivots is None:
            continue
        pivots = extend(pivots, plane[start:])
        if pivots is None:
            continue
        smaller = intersection(upper, pivots.values(), n)
        if len(smaller) < len(upper):
            upper = smaller
            yield upper, number, len(kernels)


def recover_contraction_span(n, anf, front_count=2, planes=None):
    """Run the promised discovery algorithm on a squarefree Boolean ANF."""
    if n < 8:
        raise ValueError("expected a rank-gap hidden-pencil instance")
    return recover_from_tensor(_cubic_slices(n, anf), front_count=front_count, planes=planes)


def recover_from_tensor(T, front_count=2, planes=None):
    """Exact on the stated hidden-pencil promise; no independent class validation.

    With planes=None the explicit universal cover follows the fast path.
    Supplying a finite stream raises ValueError if cube vanishing is never met.
    Outside the promise, return values describe only an upper bound with zero
    cubic restriction. Use the independent block certificate for acceptance.
    """
    n = len(T)
    if n < 8 or not any(any(matrix) for matrix in T):
        raise ValueError("expected a nonzero rank-gap hidden-pencil tensor")
    upper = [1 << i for i in range(n)]
    schedules = chain(_front_spaces(n, front_count), universal_seven_spaces(n)) if planes is None else planes
    history = []
    for group, seven in enumerate(schedules,1):
        if len(seven)!=7 or len(Span(seven))!=7 or any(v<1 or v>>n for v in seven):
            raise ValueError("invalid seven-plane")
        for upper, flat, count in cover_steps(T, seven, upper):
            history.append((group,flat,len(upper)))
            # Cap expensive cubic tests independently of the number of drops.
            if len(history) <= 32 and _cube_vanishes(n, T, upper):
                return upper, {"seven_planes": group, "last_flat": flat,
                               "last_group_kernels": count, "dimension_history": history}
        if len(history) > 32 and group & (group - 1) == 0 and _cube_vanishes(n, T, upper):
            return upper, {"seven_planes": group, "last_flat": len(FIVE),
                           "dimension_history": history}
    if history and _cube_vanishes(n, T, upper):
        return upper, {"seven_planes": group, "last_flat": len(FIVE),
                       "dimension_history": history}
    raise ValueError("supplied cover exhausted before cube vanishing")


def certified_private_space(n, anf, front_count=2, planes=None):
    """Discover W, then independently certify R4(T)=W; return split groups."""
    from verify_extension import verify_private_basis_tensor
    T = _cubic_slices(n, anf)
    W, meta = recover_from_tensor(T, front_count, planes)
    certificate, groups = verify_private_basis_tensor(n, T, W)
    return W, groups, dict(meta, certificate=certificate)


def deterministic_plan(n, anf, *, front_count=2, planes=None):
    """Construct an exact signed full-fibre IQP plan from n and the ANF alone.

    The complete default is deterministic. For a bounded run on an unpromised
    input, supply a finite iterator of independent seven-vector tuples.
    """
    from time import perf_counter
    from phase_chart import compile_chart
    from geometry import FullFibrePlan, inverse_matrix

    started = perf_counter()
    anf = set(anf)
    tensor = _cubic_slices(n, anf)
    loaded = perf_counter()
    W, meta = recover_from_tensor(tensor, front_count=front_count, planes=planes)
    found = perf_counter()
    cols, phase, r, cert = compile_chart(n, anf, W, tensor=tensor)
    plan = FullFibrePlan.__new__(FullFibrePlan)
    plan.n, plan.cols, plan.G, plan.r = n, cols, phase, r
    plan.d, plan.cm = n-r, (1 << r)-1
    plan.failed = []
    plan.output_inverse = inverse_matrix(tuple(cols))
    finished = perf_counter()
    plan.metadata = dict(meta, **cert, input_seconds=loaded-started,
                         tensor_discovery_seconds=found-loaded,
                         verification_and_phase_seconds=finished-found,
                         preparation_seconds=finished-started)
    return plan


def confidence_groups(n, min_block=6, delta=None):
    """Sufficient number of fresh groups for failure probability at most delta."""
    from fractions import Fraction
    from math import prod
    if delta is None:
        delta = Fraction(1, 10)
    delta = Fraction(delta)
    if not (6 <= min_block <= n and 0 < delta < 1):
        raise ValueError("invalid block bound or failure probability")
    d = 1 << min_block
    p = prod(Fraction(d-(1 << i), d) for i in range(5))
    failure = Fraction(n // min_block)
    groups = 0
    while failure > delta:
        failure *= 1-p
        groups += 1
    return groups, p


def randomized_upper_bound(tensor, *, min_block=6, delta=None, rng=None):
    """One-sided Monte Carlo recovery from the dense tensor.

    The result always contains R4(T). Under the promise and independent
    uniform draws the whole-space error probability is at most delta.
    The schedule deliberately avoids intermediate private-cube checks.
    """
    from random import SystemRandom
    n = len(tensor)
    if n < 8:
        raise ValueError("expected an ambient dimension of at least eight")
    groups, p = confidence_groups(n, min_block, delta)
    if rng is None:
        rng = SystemRandom()
    upper = [1 << i for i in range(n)]
    for _ in range(groups):
        space = Span(rng.getrandbits(n) for _ in range(7))
        for i in range(n):
            if len(space) == 7:
                break
            space.add(1 << i)
        for upper, _, _ in cover_steps(tensor, space.rows(), upper):
            pass
    return upper, {"groups": groups, "block_success_lower_bound": p}
