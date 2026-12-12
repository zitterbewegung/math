"""Exact hidden IQP compilation with a radical-based private decomposition.

Input: n and an explicit Boolean cubic ANF (set of bitmask monomials).
The recognizer receives no control count, private space or change of basis.
Failed recognition is not evidence of hardness. EnhancedAutoIQP retains the
complete preceding portfolio, including its exponential-budget fallbacks.
"""
import bootstrap
from fractions import Fraction
from random import Random
from time import perf_counter
from algebra import (bits, combine, complement, degree, gap, multiply,
                     parity, xor_items)
from hidden import transform
from shared import recover_private
from instruments import discover_inverse
from iqp import IQPPlan
from overlap import polar_slices
from backend import inverse_matrix, matrix_vector, transpose_columns
from lagrangian import invariant_lagrangian


def verify_private_algebra(n, f, W):
    d = len(W)
    r = n - d
    if d < 2 or d % 2 or r < 1:
        raise ValueError("invalid private dimension")
    cm = (1 << r) - 1
    C = complement(W, n)
    g = transform(f, C + W)
    mats = polar_slices(g, r, d)
    t0 = perf_counter()
    U, levels = invariant_lagrangian(mats)
    algebra_seconds = perf_counter() - t0
    V = complement(U, d)
    m = d // 2
    P = C + [combine(W, v) for v in U + V]
    g = transform(f, P)
    am = (1 << m) - 1
    h = set()
    ell = [set() for _ in range(m)]
    M = [[0] * m for _ in range(r + 1)]
    for t in g:
        c, a, b = t & cm, (t >> r) & am, t >> (r + m)
        if not a:
            h.add(t)
            continue
        if a.bit_count() != 1:
            raise ValueError("not affine in recovered Lagrangian")
        i = next(bits(a))
        if not b:
            ell[i].add(c)
        elif b.bit_count() != 1 or c.bit_count() > 1:
            raise ValueError("not an affine matrix pencil")
        else:
            M[c.bit_length()][i] ^= b
    t0 = perf_counter()
    B, method = discover_inverse(M)
    inverse_seconds = perf_counter() - t0
    # The inverse recognizer proves M(c)B(c)=I as a Boolean polynomial.
    rhs = [p | {1 << (r + i)} for i, p in enumerate(ell)]
    subs = [set() for _ in range(m)]
    for t, A in B.items():
        for j, row in enumerate(A):
            p = xor_items(x for i in bits(row) for x in rhs[i])
            subs[j].symmetric_difference_update(multiply({t}, p))
    t0 = perf_counter()
    G = set()
    for t in h:
        p = {t & cm}
        for j in bits(t >> (r + m)):
            p = multiply(p, subs[j])
        G.symmetric_difference_update(p)
    for j, p in enumerate(subs):
        G.symmetric_difference_update(multiply({1 << (r + m + j)}, p))
    dual_seconds = perf_counter() - t0
    if any((t & cm).bit_count() > 2 for t in G):
        raise ValueError("verified Fourier dual is not quadratic in controls")
    return P, G, r, {
        "relative_polar_levels": levels, "inverse_method": method,
        "inverse_anf_terms": len(B), "dual_anf_terms": len(G),
        "algebra_seconds": algebra_seconds, "inverse_seconds": inverse_seconds,
        "dual_seconds": dual_seconds, "conditional_degree": max(
            ((t & cm).bit_count() for t in G), default=0),
    }


class AlgebraIQPPlan:
    """Sound polynomial recognizer; complete on the documented coupled family.

    Recognition of every hidden matrix-inverse circuit is NOT claimed.
    This implementation also requires an inverse of control degree <=2 and
    explicitly verifies the final conditional degree <=2.
    """
    def __init__(self, n, f):
        f = set(f)
        if n < 1 or any(t < 0 or t >> n for t in f) or degree(f) > 3:
            raise ValueError("invalid cubic ANF")
        self.n = n
        started = perf_counter()
        failed = []
        for W, tested, rows in recover_private(n, f):
            candidate_start = perf_counter()
            try:
                P, G, r, meta = verify_private_algebra(n, f, W)
            except ValueError as exc:
                failed.append({"controls": n - len(W), "reason": str(exc),
                               "seconds": perf_counter() - candidate_start})
                continue
            self.cols, self.G, self.r = P, G, r
            self.d, self.cm = n - r, (1 << r) - 1
            self.output_inverse = inverse_matrix(tuple(P))  # P^T rows
            self.metadata = meta | {
                "pfaffians_tested": tested, "pfaffian_row_rank": rows,
                "failed_candidates": failed, "private_dimension": self.d,
                "controls": r, "preparation_seconds": perf_counter() - started,
                "successful_verification_seconds": perf_counter() - candidate_start,
                "control_discovery_supplied": False,
            }
            self.method = meta["inverse_method"]
            return
        reason = failed[-1]["reason"] if failed else "no Pfaffian candidate"
        raise ValueError("no verified algebraic IQP certificate: " + reason)

    def condition(self, label):
        if label < 0 or label >> self.d:
            raise ValueError("invalid private Fourier label")
        return xor_items(t & self.cm for t in self.G
                         if (t >> self.r) & label == t >> self.r)

    def amplitude(self, y):
        """Return (a,e) representing the exact real amplitude a/2**e."""
        if y < 0 or y >> self.n:
            raise ValueError("invalid output")
        z = sum(parity(y & c) << i for i, c in enumerate(self.cols))
        q = self.condition(z >> self.r) ^ {1 << i for i in bits(z & self.cm)}
        return gap(q, self.r), self.r + self.d // 2

    def probability(self, y):
        a, e = self.amplitude(y)
        return Fraction(a * a, 1 << (2 * e))

    def sample(self, rng=None):
        rng = rng or Random()
        label = rng.getrandbits(self.d)
        control = IQPPlan(self.r, self.condition(label)).sample(rng)
        return matrix_vector(self.output_inverse, control | (label << self.r))


class EnhancedAutoIQP:
    """Add this recognizer while preserving all prior certified backends."""
    def __init__(self, n, f, **legacy_options):
        try:
            self.plan = AlgebraIQPPlan(n, f)
            self.backend = "radical-algebra-pfaffian"
        except ValueError:
            from portfolio import AutoIQP
            self.plan = AutoIQP(n, f, **legacy_options)
            self.backend = self.plan.backend

    def amplitude(self, y):
        return self.plan.amplitude(y)

    def probability(self, y):
        return self.plan.probability(y)

    def sample(self, rng=None):
        return self.plan.sample(rng)


def compile_coherent(n, gates, beam=4, search_max_vars=150, limit=65536,
                     recognize=True):
    """Coherent operator lowering, with the retained width-limited evaluator.

    The late import avoids a cycle: the window recognizer calls this module's
    AlgebraIQPPlan. Window wires may have arbitrary prior or later use.
    Polynomial local compilation does not bound the residual contraction width.
    """
    from algebra_coherent import compile_coherent as compile_windows
    return compile_windows(n, gates, beam=beam, search_max_vars=search_max_vars,
                           limit=limit, recognize=recognize)
