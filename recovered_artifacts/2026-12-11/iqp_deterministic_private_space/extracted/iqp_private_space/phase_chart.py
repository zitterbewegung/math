"""Exact signed IQP phase compilation using a systematic private-space chart.

Given W, this checks the canonical geometry and recovers the detection blocks.
It accepts a plan only after checking block-orthogonality, each affine form's
nonsingularity (via quadratic_dual), and the final conditional control degree.
The public API operates solely on source-coordinate squarefree Boolean ANFs.
"""
from itertools import combinations
from pathlib import Path
import sys

from verify_extension import (
    _chart, _chart_control_slices, _check_modules, _combine, _cubic_slices,
    _indices, _split_groups,
)

base = Path(__file__).resolve().parent / 'baseline' / 'iqp_geometry'
sys.path.insert(0, str(base))
from geometry import inverse_matrix
from fibre import FullFibrePlan, local_full_dual


def _parity(x):
    return x.bit_count() & 1


def _quadratic_value(rows, linear, vector):
    """Evaluate the squarefree upper triangle plus the linear ANF."""
    value = _parity(linear & vector)
    tail = vector
    for i in _indices(vector):
        tail ^= 1 << i
        value ^= _parity(rows[i] & tail)
    return value


def _source_quadratic(n, anf):
    rows = [0] * n
    linear = 0
    for term in anf:
        if term.bit_count() == 2:
            i, j = _indices(term)
            rows[i] |= 1 << j
            rows[j] |= 1 << i
        elif term.bit_count() == 1:
            linear |= term
    return rows, linear


def _graph_quadratic(tensor, rows, linear, dirs):
    """Return the Boolean quadratic coefficients and graph-basis linear terms."""
    divided = []
    ordinary = []
    graph_linear = 0
    for i, v in enumerate(dirs):
        support = tuple(_indices(v))
        h = 0
        for j, k in combinations(support, 2):
            h ^= tensor[j][k]
        divided.append(h)
        ordinary.append(_combine(rows, v))
        if _quadratic_value(rows, linear, v) ^ _parity(v & h):
            graph_linear |= 1 << i
    graph = [0] * len(dirs)
    for i, v in enumerate(dirs):
        for j in range(i+1, len(dirs)):
            w = dirs[j]
            if _parity((ordinary[i] ^ divided[i]) & w) ^ _parity(v & divided[j]):
                graph[i] |= 1 << j
                graph[j] |= 1 << i
    return graph, graph_linear


def _pure_control(anf, controls, private_mask):
    remap = {p: j for j, p in enumerate(controls)}
    return {sum(1 << remap[i] for i in _indices(t)) for t in anf if not t & private_mask}


def _fibre_data(basis, controls, private_mask, graph, graph_linear, slices, owners):
    # q_a is the coefficient of c_a in the private quadratic phase.
    # Its linear part is the mixed Boolean second difference with e_a.
    matrices = [graph, *slices]
    linear = [graph_linear, *(graph[c] for c in controls)]
    vectors = [w & private_mask for w in basis]
    polars = [[0] * len(vectors) for _ in matrices]
    ell = []
    for i, v in enumerate(vectors):
        h = set()
        for a, (matrix, l) in enumerate(zip(matrices, linear)):
            if _quadratic_value(matrix, l, v):
                h.add(0 if a == 0 else 1 << (a-1))
            row = _combine(matrix, v)
            for j in range(i+1, len(vectors)):
                if _parity(row & vectors[j]):
                    if owners[i] != owners[j]:
                        raise ValueError("cross-block polar")
                    polars[a][i] |= 1 << j
                    polars[a][j] |= 1 << i
        for a in range(len(controls)):
            for b in range(a+1, len(controls)):
                if _parity(slices[a][controls[b]] & v):
                    h.add((1 << a) | (1 << b))
        ell.append(h)
    return polars, ell


def compile_chart(n, anf, private, *, tensor=None):
    """Return signed compiler data from n, the phase, and a candidate W.

    tensor is an optional already-computed polarization of this same ANF;
    supplying an inconsistent cache violates the contract. The default
    recomputes it. No prepared geometry or affine reference is needed.
    """
    anf = set(anf)
    if n <= 0 or any(t < 0 or t >> n or t.bit_count() > 3 for t in anf):
        raise ValueError("invalid cubic ANF input")
    private = tuple(private)
    if not 0 < len(private) < n:
        raise ValueError("expected a nontrivial proper private space")
    if tensor is None:
        tensor = _cubic_slices(n, anf)
    chart = _chart(n, private)
    private_mask, controls, dirs, _ = chart
    r = len(controls)
    slices = _chart_control_slices(n, tensor, chart)
    parts = _split_groups(chart, slices)
    if any(len(part) < 6 for part in parts):
        raise ValueError("a detection block needs dimension at least six")
    groups = [[_combine(dirs, v) for v in part] for part in parts]
    geometry = _check_modules(n, groups, chart, slices)
    basis = [v for group in groups for v in group]
    owners = [j for j, group in enumerate(groups) for _ in group]
    source, linear = _source_quadratic(n, anf)
    graph, graph_linear = _graph_quadratic(tensor, source, linear, dirs)
    polars, ell = _fibre_data(basis, controls, private_mask, graph, graph_linear, slices, owners)
    dual = _pure_control(anf, controls, private_mask)
    info = []
    pos = 0
    for group in groups:
        b = len(group)
        mask = (1 << b) - 1
        local = [tuple((a[i] >> pos) & mask for i in range(pos, pos+b)) for a in polars]
        # The prior Fourier implementation inspects every local affine form.
        piece, metadata = local_full_dual(local, ell[pos:pos+b], r+pos)
        info.append(metadata)
        dual.symmetric_difference_update(piece)
        pos += b
    cm = (1 << r)-1
    deg = max(((t & cm).bit_count() for t in dual), default=0)
    if deg > 2:
        raise ValueError("conditional dual exceeds quadratic control degree")
    cols = [1 << c for c in controls] + basis
    return cols, dual, r, dict(geometry=geometry, modules=info, conditional_degree=deg)


class SignedChartPlan(FullFibrePlan):
    def __init__(self, n, anf, private):
        self.n = n
        self.cols, self.G, self.r, self.metadata = compile_chart(n, anf, private)
        self.d = n-self.r
        self.cm = (1 << self.r)-1
        self.output_inverse = inverse_matrix(tuple(self.cols))
