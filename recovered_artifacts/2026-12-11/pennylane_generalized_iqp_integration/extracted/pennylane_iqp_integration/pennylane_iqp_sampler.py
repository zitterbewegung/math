"""PennyLane terminal IQP sampling with verified private and active reduction."""

from collections import OrderedDict
from dataclasses import dataclass
from functools import lru_cache
from random import Random

import numpy as np
import pennylane as qml

from hybrid_sampler import (
    BoolPoly, emit_phase_program, gf2_matvec, gf2_inverse, gf2_transpose,
    identity_matrix, linear_polynomials, matrix_multiply, matrix_vector,
)
from pennylane_tensor_reconstruction import make_oracle, reconstruct, rref


def wires_in(mask):
    return tuple(i for i in range(mask.bit_length()) if (mask >> i) & 1)


def lift(rows, w):
    y = 0
    for i in wires_in(w):
        y ^= rows[i]
    return y


class PennyLaneIQP:
    """Execute the original ANF-to-gates compiler on a PennyLane device.

    Integer outcomes are little-endian: bit i corresponds to control wire i.
    The optional device factory takes (wire_count, seed).
    """

    def __init__(self, seed=11, *, device_factory=None, cache_size=128):
        if cache_size < 0:
            raise ValueError("cache_size must be nonnegative")
        self._seed_stream = Random(seed)
        self._device_factory = device_factory or (
            lambda n, s: qml.device("default.qubit", wires=n, seed=s)
        )
        cache = lru_cache(maxsize=cache_size)
        self._circuit = cache(self._build)
        self.shots = 0
        self.peak_sampling_wires = 0

    def _build(self, phase):
        program = emit_phase_program(phase)
        gates = {"h": qml.Hadamard, "z": qml.Z, "cz": qml.CZ, "ccx": qml.Toffoli}
        wires = tuple(range(program.controls))
        dev = self._device_factory(program.qubits, self._seed_stream.getrandbits(32))

        def prepare():
            for name, target in program.gates:
                gates[name](wires=target)

        @qml.qnode(dev)
        def sample():
            prepare()
            return qml.sample(wires=wires)

        @qml.qnode(dev)
        def probs():
            prepare()
            return qml.probs(wires=wires)

        return sample, probs, program.qubits

    def sample(self, phase):
        if not phase.nvars:
            return 0
        sample, _, width = self._circuit(phase)
        observed = qml.set_shots(sample, shots=1)().reshape(-1)
        self.shots += 1
        self.peak_sampling_wires = max(self.peak_sampling_wires, width)
        return sum(int(b) << i for i, b in enumerate(observed))

    def probabilities(self, phase):
        """Analytic probabilities in integer order. For small validation only."""
        if not phase.nvars:
            return np.array([1.0])
        _, probs, _ = self._circuit(phase)
        values = probs()
        n = phase.nvars
        perm = [sum(((w >> i) & 1) << (n - 1 - i) for i in range(n))
                for w in range(1 << n)]
        return np.asarray(values)[perm]


@dataclass(frozen=True)
class ActiveIQP:
    phase: BoolPoly
    rows: tuple[int, ...]
    shift: int
    method: str
    discovery_queries: int = 0
    discovery_wires: int = 0

    def output(self, w):
        return self.shift ^ lift(self.rows, w)

    def sample(self, runner):
        return self.output(runner.sample(self.phase))


def compile_active_iqp(source, *, delta=1e-4, seed=20261210,
                       contraction_factory=make_oracle):
    """Compile one Boolean phase with a verified active-coordinate proposal."""
    return ActiveIQPCompiler(delta=delta, seed=seed,
                             contraction_factory=contraction_factory)(source)


class ActiveIQPCompiler:
    """Cache coordinate proposals by cubic part, verify each full phase."""

    def __init__(self, *, delta=1e-4, seed=20261210,
                 contraction_factory=make_oracle, cache_size=128):
        if cache_size < 0:
            raise ValueError("cache_size must be nonnegative")
        self.delta, self.seed = delta, seed
        self.contraction_factory = contraction_factory
        self._rows = OrderedDict()
        self.cache_size = cache_size

    def __call__(self, source):
        return _compile_active(source, self)


def _compile_active(source, compiler):
    """Try the tensor learner, then verify the complete polynomial identity.

    No hidden basis or dimension is supplied. A failed certificate takes the
    uncompressed exact path. No truth table is used in the check.
    """
    n = source.nvars
    ident = tuple(1 << i for i in range(n))
    if source.degree > 3:
        return ActiveIQP(source, ident, 0, "fallback-higher-degree")
    triples = tuple(wires_in(mask) for mask in sorted(source.terms)
                    if mask.bit_count() == 3)
    queries = 0
    discovery_wires = 0
    if triples:
        key = (n, triples)
        if key in compiler._rows:
            rows = compiler._rows[key]
            compiler._rows.move_to_end(key)
        else:
            oracle = compiler.contraction_factory(n, triples)
            rows, _, discovery, core = reconstruct(n, oracle, delta=compiler.delta,
                                                    seed=compiler.seed)
            queries, discovery_wires = discovery + core, n
            if compiler.cache_size:
                compiler._rows[key] = rows
                if len(compiler._rows) > compiler.cache_size:
                    compiler._rows.popitem(last=False)
    else:
        rows = ()
    rows, pivots = rref(rows, n)
    k = len(rows)
    if k == n:
        return ActiveIQP(source, ident, 0, "full-active", queries, discovery_wires)
    pivot_map = {p: i for i, p in enumerate(pivots)}
    section = tuple(BoolPoly.variable(k, pivot_map[j]) if j in pivot_map else BoolPoly.zero(k)
                    for j in range(n))
    reduced = source.substitute(section, target_nvars=k)
    coordinate_polys = tuple(BoolPoly.from_masks(n, (1 << j for j in wires_in(row)))
                             for row in rows)
    difference = source + reduced.substitute(coordinate_polys, target_nvars=n)
    if difference.degree > 1:
        return ActiveIQP(source, ident, 0, "fallback-full-phase-check", queries,
                         discovery_wires)
    shift = sum(mask for mask in difference.terms if mask)
    return ActiveIQP(reduced, rows, shift, "verified-active", queries, discovery_wires)


@dataclass(frozen=True)
class GeneralIQP:
    """Verified normal form h(c,b)+a^T(ell(c)+M(c)b), with public x=P(c,a,b)."""
    source: BoolPoly
    r: int
    m: int
    h: BoolPoly
    ell: tuple
    inverse: tuple
    output_rows: tuple[int, ...]

    @classmethod
    def compile(cls, source, *, r, m, h, ell, matrix, inverse, basis_rows=None):
        if type(r) is not int or type(m) is not int or r < 0 or m < 1:
            raise ValueError("Require nonnegative controls r and positive private size m")
        n = r + 2 * m
        if source.nvars != n or h.nvars != r + m:
            raise ValueError("Incorrect source or h dimension")
        ell = tuple(ell)
        matrix, inverse = (tuple(tuple(row) for row in mat) for mat in (matrix, inverse))
        if len(ell) != m or any(p.nvars != r for p in ell):
            raise ValueError("ell must have m entries in the control ring")
        if any(len(mat) != m or any(len(row) != m or any(p.nvars != r for p in row)
                                    for row in mat) for mat in (matrix, inverse)):
            raise ValueError("Incorrect M or inverse shape or control ring")
        identity = identity_matrix(m, r)
        if matrix_multiply(matrix, inverse) != identity or matrix_multiply(inverse, matrix) != identity:
            raise ValueError("M and supplied inverse fail the symbolic product check")
        P = tuple(1 << i for i in range(n)) if basis_rows is None else tuple(basis_rows)
        if len(P) != n:
            raise ValueError("Incorrect basis shape")
        output_rows = gf2_transpose(gf2_inverse(P))
        x = tuple(BoolPoly.variable(n, i) for i in range(n))
        c, a, b = x[:r], x[r:r + m], x[r + m:]
        normal = h.substitute(c + b, target_nvars=n)
        for i in range(m):
            offset = ell[i].substitute(c, target_nvars=n)
            for j in range(m):
                offset += matrix[i][j].substitute(c, target_nvars=n) * b[j]
            normal += a[i] * offset
        if source.substitute(linear_polynomials(P), target_nvars=n) != normal:
            raise ValueError("Full public ANF does not match the supplied normal form")
        return cls(source, r, m, h, ell, inverse, output_rows)

    def residual(self, u, v):
        if not 0 <= u < (1 << self.m) or not 0 <= v < (1 << self.m):
            raise ValueError("Private labels out of range")
        rhs = tuple(p + BoolPoly.from_masks(self.r, [0] if (u >> i) & 1 else [])
                    for i, p in enumerate(self.ell))
        b = matrix_vector(self.inverse, rhs)
        c = tuple(BoolPoly.variable(self.r, i) for i in range(self.r))
        phase = self.h.substitute(c + b, target_nvars=self.r)
        for i in wires_in(v):
            phase += b[i]
        return phase

    def output(self, w, u, v):
        return gf2_matvec(self.output_rows, w | (u << self.r) | (v << (self.r + self.m)))


class HybridIQPSampler:
    """Draw uniform private labels, execute a residual shot, and lift the result."""

    def __init__(self, plan, *, runner=None, seed=123, reduce_active=False,
                 cache_size=128, active_compiler=None):
        if cache_size < 0:
            raise ValueError("cache_size must be nonnegative")
        self.plan = plan
        self.runner = PennyLaneIQP(seed) if runner is None else runner
        self.rng = Random(seed)
        self.reduce_active = reduce_active
        self.active_compiler = (ActiveIQPCompiler(cache_size=cache_size)
                                if active_compiler is None else active_compiler)
        self.cache_size = cache_size
        self._cache = OrderedDict()
        self.discovery_queries = 0
        self.peak_discovery_wires = 0

    def prepare(self, u, v):
        residual = self.plan.residual(u, v)
        if not self.reduce_active:
            return ActiveIQP(residual, tuple(1 << i for i in range(residual.nvars)),
                             0, "private-only")
        if residual not in self._cache:
            active = self.active_compiler(residual)
            self.discovery_queries += active.discovery_queries
            self.peak_discovery_wires = max(self.peak_discovery_wires, active.discovery_wires)
            self._cache[residual] = active
            if len(self._cache) > self.cache_size:
                self._cache.popitem(last=False)
            return active
        self._cache.move_to_end(residual)
        return self._cache[residual]

    def draw(self):
        u, v = self.rng.getrandbits(self.plan.m), self.rng.getrandbits(self.plan.m)
        active = self.prepare(u, v)
        return self.plan.output(active.sample(self.runner), u, v)

    def sample(self, shots):
        if type(shots) is not int or shots < 0:
            raise ValueError("shots must be a nonnegative integer")
        return [self.draw() for _ in range(shots)]
