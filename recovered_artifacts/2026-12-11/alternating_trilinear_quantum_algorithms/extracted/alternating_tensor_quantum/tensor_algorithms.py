"""Quantum-query algorithms for binary alternating trilinear forms.

This module is a classical, exact simulator of the relevant quantum primitive.
``CoherentValueOracle.bv_contraction`` constructs the phase vector and applies
an actual integer Walsh-Hadamard transform.  One such operation represents one
ideal coherent value-oracle query.  Constructing that state in this classical
simulator uses 2**d ordinary function evaluations, recorded separately.

The algorithms see only the oracle interface, never the tensor coefficients.
All vector coordinates and matrix rows use integer bit masks: bit i is
coordinate i.  No third-party packages are required.

The mathematical promise is an exact alternating trilinear oracle over F_2.
The unknown-dimension algorithms have explicitly bounded failure probability.
The known-dimension algorithm is correct-or-fail under an EXACT dimension
promise; an upper bound cannot replace that promise for its stopping rule.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from math import ceil, isqrt, log
import random
from typing import Callable, Iterable, Mapping, Optional, Sequence


def _validate_vector(vector: int, dimension: int) -> None:
    if dimension < 0 or not isinstance(vector, int) or not 0 <= vector < (1 << dimension):
        raise ValueError("A vector must be an integer in [0, 2**dimension).")


def gf2_dot(left: int, right: int) -> int:
    """Standard F_2 dot product of two bit-mask vectors."""
    return (left & right).bit_count() & 1


def gf2_rref(rows: Iterable[int], n: int) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """Return nonzero reduced row-echelon rows and ascending pivot columns."""
    if n < 0:
        raise ValueError("The dimension must be nonnegative.")
    matrix = list(rows)
    for row in matrix:
        _validate_vector(row, n)
    pivot_row = 0
    pivots: list[int] = []
    for column in range(n):
        found = next((i for i in range(pivot_row, len(matrix))
                      if (matrix[i] >> column) & 1), None)
        if found is None:
            continue
        matrix[pivot_row], matrix[found] = matrix[found], matrix[pivot_row]
        for i in range(len(matrix)):
            if i != pivot_row and ((matrix[i] >> column) & 1):
                matrix[i] ^= matrix[pivot_row]
        pivots.append(column)
        pivot_row += 1
        if pivot_row == len(matrix):
            break
    return tuple(matrix[:pivot_row]), tuple(pivots)


def gf2_rank(rows: Iterable[int], n: int) -> int:
    return len(gf2_rref(rows, n)[0])


def gf2_nullspace(rows: Iterable[int], n: int) -> tuple[int, ...]:
    """A classical basis of the common kernel of the supplied row vectors."""
    reduced, pivots = gf2_rref(rows, n)
    pivot_set = set(pivots)
    answer: list[int] = []
    for free in range(n):
        if free in pivot_set:
            continue
        vector = 1 << free
        for row, pivot in zip(reduced, pivots):
            if (row >> free) & 1:
                vector |= 1 << pivot
        answer.append(vector)
    return tuple(answer)


def apply_linear_map(rows: Sequence[int], vector: int) -> int:
    """Apply a matrix given by its rows to a column vector."""
    return sum(gf2_dot(row, vector) << i for i, row in enumerate(rows))


def embed_columns(columns: Sequence[int], vector: int) -> int:
    """Form the F_2 linear combination of the supplied column vectors."""
    if not 0 <= vector < (1 << len(columns)):
        raise ValueError("The coordinate vector does not fit the column count.")
    result = 0
    while vector:
        bit = vector & -vector
        result ^= columns[bit.bit_length() - 1]
        vector ^= bit
    return result


class GF2RowSpace:
    """Incremental RREF, with exact dependence tests."""

    def __init__(self, n: int, rows: Iterable[int] = ()) -> None:
        if n < 0:
            raise ValueError("The dimension must be nonnegative.")
        self.n = n
        self._rows: dict[int, int] = {}
        for row in rows:
            self.add(row)

    @property
    def rows(self) -> tuple[int, ...]:
        return tuple(self._rows[pivot] for pivot in sorted(self._rows))

    @property
    def pivots(self) -> tuple[int, ...]:
        return tuple(sorted(self._rows))

    @property
    def rank(self) -> int:
        return len(self._rows)

    def _reduce(self, vector: int) -> int:
        for pivot in sorted(self._rows):
            if (vector >> pivot) & 1:
                vector ^= self._rows[pivot]
        return vector

    def contains(self, vector: int) -> bool:
        _validate_vector(vector, self.n)
        return self._reduce(vector) == 0

    def add(self, vector: int) -> bool:
        _validate_vector(vector, self.n)
        vector = self._reduce(vector)
        if vector == 0:
            return False
        pivot = (vector & -vector).bit_length() - 1
        for old_pivot in tuple(self._rows):
            if (self._rows[old_pivot] >> pivot) & 1:
                self._rows[old_pivot] ^= vector
        self._rows[pivot] = vector
        return True


@dataclass(frozen=True)
class AlternatingTrilinearTensor:
    """A binary 3-form, specified by coefficients for i < j < k.

    In characteristic two an alternating form is symmetric under permutation
    of its arguments, but still vanishes whenever two arguments are equal.
    Each stored triple contributes the six distinct coordinate monomials.
    """

    n: int
    nonzero_triples: tuple[tuple[int, int, int], ...] = ()
    _support: frozenset[tuple[int, int, int]] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.n < 0:
            raise ValueError("The dimension must be nonnegative.")
        triples = tuple(tuple(triple) for triple in self.nonzero_triples)
        for triple in triples:
            if len(triple) != 3 or not (0 <= triple[0] < triple[1] < triple[2] < self.n):
                raise ValueError("Each coefficient index must satisfy 0 <= i < j < k < n.")
        if len(set(triples)) != len(triples):
            raise ValueError("Repeated coefficient triples are ambiguous; combine them over F_2 first.")
        object.__setattr__(self, "nonzero_triples", tuple(sorted(triples)))
        object.__setattr__(self, "_support", frozenset(triples))

    @classmethod
    def from_coefficients(cls, n: int, coefficients: Mapping[tuple[int, int, int], int]) -> "AlternatingTrilinearTensor":
        if any(value not in (0, 1) for value in coefficients.values()):
            raise ValueError("Coefficients must belong to F_2.")
        for triple in coefficients:
            if len(triple) != 3 or not (0 <= triple[0] < triple[1] < triple[2] < n):
                raise ValueError("Coefficient indices must be increasing and in range.")
        return cls(n, tuple(triple for triple, value in coefficients.items() if value))

    @classmethod
    def random(cls, n: int, rng: random.Random) -> "AlternatingTrilinearTensor":
        return cls(n, tuple(triple for triple in combinations(range(n), 3) if rng.getrandbits(1)))

    def coefficient(self, i: int, j: int, k: int) -> int:
        if not all(0 <= index < self.n for index in (i, j, k)):
            raise ValueError("Coefficient index out of range.")
        if len({i, j, k}) != 3:
            return 0
        return int(tuple(sorted((i, j, k))) in self._support)

    def evaluate(self, x: int, y: int, z: int) -> int:
        """Direct evaluation using six coordinate monomials per coefficient."""
        for vector in (x, y, z):
            _validate_vector(vector, self.n)
        value = 0
        for i, j, k in self.nonzero_triples:
            xi, xj, xk = (x >> i) & 1, (x >> j) & 1, (x >> k) & 1
            yi, yj, yk = (y >> i) & 1, (y >> j) & 1, (y >> k) & 1
            zi, zj, zk = (z >> i) & 1, (z >> j) & 1, (z >> k) & 1
            value ^= (xi & yj & zk) ^ (xi & yk & zj)
            value ^= (xj & yi & zk) ^ (xj & yk & zi)
            value ^= (xk & yi & zj) ^ (xk & yj & zi)
        return value

    def evaluate_by_determinants(self, x: int, y: int, z: int) -> int:
        """Independent reference: sum 3-by-3 determinants via GF(2) elimination."""
        for vector in (x, y, z):
            _validate_vector(vector, self.n)
        value = 0
        for triple in self.nonzero_triples:
            small_rows = tuple(sum(((vector >> coordinate) & 1) << j
                                   for j, coordinate in enumerate(triple))
                               for vector in (x, y, z))
            value ^= int(gf2_rank(small_rows, 3) == 3)
        return value

    def contraction(self, x: int, y: int) -> int:
        """Explicit reference contraction; not used inside the quantum algorithms."""
        return sum(self.evaluate(x, y, 1 << i) << i for i in range(self.n))

    def explicit_radical_basis(self) -> tuple[int, ...]:
        """Reference answer from all coefficient contractions, for verification."""
        rows = (sum(self.coefficient(i, j, k) << k for k in range(self.n))
                for i, j in combinations(range(self.n), 2))
        return gf2_nullspace(rows, self.n)

    def explicit_active_dimension(self) -> int:
        return self.n - len(self.explicit_radical_basis())

    def pullback(self, linear_map_rows: Sequence[int], input_dimension: int) -> "AlternatingTrilinearTensor":
        """Return (x,y,z) -> self(Cx,Cy,Cz), where C is given by its rows."""
        if len(linear_map_rows) != self.n:
            raise ValueError("The map must have one row per original tensor coordinate.")
        for row in linear_map_rows:
            _validate_vector(row, input_dimension)
        images = tuple(apply_linear_map(linear_map_rows, 1 << i)
                       for i in range(input_dimension))
        terms = tuple((i, j, k) for i, j, k in combinations(range(input_dimension), 3)
                      if self.evaluate(images[i], images[j], images[k]))
        return AlternatingTrilinearTensor(input_dimension, terms)


class OraclePromiseError(ValueError):
    """A simulated slice violated its required linearity promise."""


@dataclass(frozen=True)
class QueryCounts:
    quantum_queries: int
    scalar_queries: int
    simulator_evaluations: int


class CoherentValueOracle:
    """A value-oracle interface with a transparent exact BV simulator.

    ``quantum_queries`` counts ideal calls to |x,y,z,b> ->
    |x,y,z,b+T(x,y,z)>. ``simulator_evaluations`` counts the ordinary evaluations
    used to emulate those calls classically; those are not free computations.
    ``scalar_queries`` separately counts calls made through ``scalar_value``.
    """

    def __init__(self, n: int, evaluator: Callable[[int, int, int], int],
                 *, max_walsh_dimension: int = 16) -> None:
        if n < 0 or max_walsh_dimension < 0:
            raise ValueError("Dimensions must be nonnegative.")
        self.n = n
        self._evaluator = evaluator
        self.max_walsh_dimension = max_walsh_dimension
        self.quantum_queries = 0
        self.scalar_queries = 0
        self.simulator_evaluations = 0

    def counts(self) -> QueryCounts:
        return QueryCounts(self.quantum_queries, self.scalar_queries, self.simulator_evaluations)

    def _evaluate(self, x: int, y: int, z: int) -> int:
        value = self._evaluator(x, y, z)
        if value not in (0, 1):
            raise OraclePromiseError("The value oracle returned an element outside F_2.")
        return int(value)

    def scalar_value(self, x: int, y: int, z: int) -> int:
        for vector in (x, y, z):
            _validate_vector(vector, self.n)
        self.scalar_queries += 1
        return self._evaluate(x, y, z)

    def bv_contraction(self, x: int, y: int,
                       domain_basis: Optional[Sequence[int]] = None) -> int:
        """Recover all coefficients of c -> T(x,y,Bc) in one quantum query.

        This actually performs a Walsh transform on the simulated phase state.
        The answer is deterministic under the promised linearity, so no Born
        sampling is needed after verifying its unique nonzero amplitude.
        """
        _validate_vector(x, self.n)
        _validate_vector(y, self.n)
        basis = None if domain_basis is None else tuple(domain_basis)
        d = self.n if basis is None else len(basis)
        if d > self.max_walsh_dimension:
            raise ValueError("Exact state simulation exceeds max_walsh_dimension; "
                             "this is a simulator limit, not an oracle-query bound.")
        if basis is not None:
            for vector in basis:
                _validate_vector(vector, self.n)
        phases: list[int] = []
        for coordinate in range(1 << d):
            z = coordinate if basis is None else embed_columns(basis, coordinate)
            phases.append(1 - 2 * self._evaluate(x, y, z))
        self.quantum_queries += 1
        self.simulator_evaluations += 1 << d
        stride = 1
        while stride < len(phases):
            for start in range(0, len(phases), 2 * stride):
                for offset in range(stride):
                    left, right = start + offset, start + offset + stride
                    a, b = phases[left], phases[right]
                    phases[left], phases[right] = a + b, a - b
            stride *= 2
        support = [i for i, amplitude in enumerate(phases) if amplitude]
        if len(support) != 1 or phases[support[0]] != (1 << d):
            raise OraclePromiseError("A BV slice was not a homogeneous linear function.")
        return support[0]


def _validate_delta(delta: float) -> None:
    if not 0.0 < delta < 1.0:
        raise ValueError("delta must satisfy 0 < delta < 1.")


def fixed_sampling_budget(active_dimension_bound: int, delta: float) -> int:
    """Budget giving failure at most (2**k - 1)*(5/8)**m <= delta."""
    _validate_delta(delta)
    if active_dimension_bound < 0:
        raise ValueError("The dimension bound must be nonnegative.")
    if active_dimension_bound == 0:
        return 0
    return ceil((active_dimension_bound * log(2) + log(1 / delta)) / log(8 / 5))


def adaptive_stage_threshold(rank: int, delta: float) -> int:
    """Allocate failure probability delta/2**(rank+1) to the current stage."""
    _validate_delta(delta)
    if rank < 0:
        raise ValueError("The rank must be nonnegative.")
    return ceil(((rank + 1) * log(2) + log(1 / delta)) / log(8 / 5))


def cumulative_sampling_offset(delta: float) -> int:
    """Offset L for the cumulative stopping rule m >= 8*(rank+L)."""
    _validate_delta(delta)
    return ceil(1.5 * log(3 / delta))


def adaptive_worst_case_samples(active_dimension: int, delta: float,
                               stopping_rule: str = "cumulative") -> int:
    """A valid per-instance bound without supplying the dimension to recovery."""
    if active_dimension < 0:
        raise ValueError("The active dimension must be nonnegative.")
    if stopping_rule == "cumulative":
        return 8 * (active_dimension + cumulative_sampling_offset(delta))
    if stopping_rule == "consecutive":
        return sum(adaptive_stage_threshold(j, delta) for j in range(active_dimension + 1))
    raise ValueError("stopping_rule must be 'cumulative' or 'consecutive'.")


@dataclass(frozen=True)
class RadicalRecovery:
    status: str
    n: int
    coordinate_rows: tuple[int, ...]
    pivots: tuple[int, ...]
    radical_basis: Optional[tuple[int, ...]]
    sampling_queries: int
    guarantee: str
    delta: float
    stopping_rule: str = "not_applicable"

    @property
    def recovered_active_dimension(self) -> int:
        return len(self.coordinate_rows)


def recover_radical_known_dimension(oracle: CoherentValueOracle, active_dimension: int,
                                   rng: random.Random, *, delta: float = 1 / 3,
                                   max_samples: Optional[int] = None) -> RadicalRecovery:
    """Correct-or-fail radical recovery under an EXACT active-dimension promise.

    If max_samples is omitted, the default budget succeeds with probability at
    least 1-delta. A smaller explicit budget is permitted, but its success
    probability is then not promised. Every successful answer remains exact
    under the supplied dimension promise. No query is needed when k=0.
    """
    _validate_delta(delta)
    if not 0 <= active_dimension <= oracle.n:
        raise ValueError("The active dimension must lie between zero and n.")
    budget = fixed_sampling_budget(active_dimension, delta) if max_samples is None else max_samples
    if budget < 0:
        raise ValueError("The sample budget must be nonnegative.")
    space = GF2RowSpace(oracle.n)
    start = oracle.quantum_queries
    for _ in range(budget):
        if space.rank == active_dimension:
            break
        x, y = rng.getrandbits(oracle.n), rng.getrandbits(oracle.n)
        space.add(oracle.bv_contraction(x, y))
    succeeded = space.rank == active_dimension
    return RadicalRecovery(
        "success" if succeeded else "failure", oracle.n, space.rows, space.pivots,
        gf2_nullspace(space.rows, oracle.n) if succeeded else None,
        oracle.quantum_queries - start, "exact_under_supplied_exact_dimension", delta,
        "exact_dimension")


def recover_radical_fixed_budget(oracle: CoherentValueOracle, rng: random.Random, *,
                                delta: float = 1 / 3,
                                active_dimension_upper_bound: Optional[int] = None) -> RadicalRecovery:
    """Bounded-error radical recovery using a known upper bound, default n."""
    bound = oracle.n if active_dimension_upper_bound is None else active_dimension_upper_bound
    if not 0 <= bound <= oracle.n:
        raise ValueError("The dimension upper bound must lie between zero and n.")
    budget = fixed_sampling_budget(bound, delta)
    space = GF2RowSpace(oracle.n)
    start = oracle.quantum_queries
    for _ in range(budget):
        x, y = rng.getrandbits(oracle.n), rng.getrandbits(oracle.n)
        space.add(oracle.bv_contraction(x, y))
    return RadicalRecovery("success", oracle.n, space.rows, space.pivots,
                           gf2_nullspace(space.rows, oracle.n),
                           oracle.quantum_queries - start, "bounded_error", delta, "fixed_budget")


def recover_radical_adaptive(oracle: CoherentValueOracle, rng: random.Random, *,
                            delta: float = 1 / 3,
                            stopping_rule: str = "cumulative") -> RadicalRecovery:
    """Bounded-error recovery without knowing the active dimension k.

    By default let L=ceil(1.5*ln(3/delta)) and stop when the total sample count m
    reaches 8*(j+L), where j is current row rank. Before full rank, each sample
    increases rank with probability at least 3/8. A capped-binomial comparison
    and Chernoff bound give premature-stop probability at most
    exp(-2*L/3)/(1-exp(-2/3)) < delta. For actual active dimension k, at most
    8*(k+L) samples are used. No dimension is supplied to the procedure.

    The optional 'consecutive' rule instead stops after
    t_j=ceil(((j+1)ln2+ln(1/delta))/ln(8/5)) consecutive dependent samples.
    It also has error at most delta; expected samples <= 8k/3+t_k, but its
    worst-case sample bound is sum_{j=0}^k t_j. Rank n certifies completeness.
    """
    _validate_delta(delta)
    space = GF2RowSpace(oracle.n)
    start = oracle.quantum_queries
    dependent = 0
    if stopping_rule not in ("cumulative", "consecutive"):
        raise ValueError("stopping_rule must be 'cumulative' or 'consecutive'.")
    offset = cumulative_sampling_offset(delta)
    while space.rank < oracle.n:
        if stopping_rule == "cumulative":
            if oracle.quantum_queries - start >= 8 * (space.rank + offset):
                break
        else:
            threshold = adaptive_stage_threshold(space.rank, delta)
            if dependent >= threshold:
                break
        x, y = rng.getrandbits(oracle.n), rng.getrandbits(oracle.n)
        if space.add(oracle.bv_contraction(x, y)):
            dependent = 0
        else:
            dependent += 1
    return RadicalRecovery("success", oracle.n, space.rows, space.pivots,
                           gf2_nullspace(space.rows, oracle.n),
                           oracle.quantum_queries - start, "bounded_error", delta, stopping_rule)


def _learn_core_on_pivots(oracle: CoherentValueOracle,
                         pivots: Sequence[int]) -> AlternatingTrilinearTensor:
    """Learn the quotient core with one BV query per coordinate pair."""
    basis = tuple(1 << pivot for pivot in pivots)
    k = len(basis)
    terms: list[tuple[int, int, int]] = []
    for i, j in combinations(range(k), 2):
        contraction = oracle.bv_contraction(basis[i], basis[j], basis)
        terms.extend((i, j, ell) for ell in range(j + 1, k)
                     if (contraction >> ell) & 1)
    return AlternatingTrilinearTensor(k, tuple(terms))


@dataclass(frozen=True)
class ActiveCoreRecovery:
    radical: RadicalRecovery
    core: Optional[AlternatingTrilinearTensor]
    core_queries: int

    @property
    def status(self) -> str:
        return self.radical.status

    @property
    def coordinate_rows(self) -> tuple[int, ...]:
        return self.radical.coordinate_rows

    @property
    def right_inverse_columns(self) -> tuple[int, ...]:
        return tuple(1 << pivot for pivot in self.radical.pivots)

    @property
    def total_quantum_queries(self) -> int:
        return self.radical.sampling_queries + self.core_queries

    def evaluate(self, x: int, y: int, z: int) -> int:
        if self.status != "success" or self.core is None:
            raise ValueError("The recovery failed; no exact representation is available.")
        for vector in (x, y, z):
            _validate_vector(vector, self.radical.n)
        return self.core.evaluate(*(apply_linear_map(self.coordinate_rows, vector)
                                    for vector in (x, y, z)))

    def materialize(self) -> AlternatingTrilinearTensor:
        """Expand the learned representation; not required for the algorithm."""
        if self.core is None:
            raise ValueError("Cannot materialize a failed recovery.")
        return self.core.pullback(self.coordinate_rows, self.radical.n)


def recover_active_core_known_dimension(oracle: CoherentValueOracle, active_dimension: int,
                                       rng: random.Random, *, delta: float = 1 / 3,
                                       max_samples: Optional[int] = None) -> ActiveCoreRecovery:
    """Learn minimum active coordinates and all core coefficients, or fail.

    With exact k, the standard budget is O(k**2+log(1/delta)) queries.
    A successful output is exact under the mathematical input promises.
    """
    radical = recover_radical_known_dimension(oracle, active_dimension, rng,
                                              delta=delta, max_samples=max_samples)
    if radical.status == "failure":
        return ActiveCoreRecovery(radical, None, 0)
    start = oracle.quantum_queries
    core = _learn_core_on_pivots(oracle, radical.pivots)
    return ActiveCoreRecovery(radical, core, oracle.quantum_queries - start)


def recover_active_core_adaptive(oracle: CoherentValueOracle, rng: random.Random, *,
                                delta: float = 1 / 3,
                                stopping_rule: str = "cumulative") -> ActiveCoreRecovery:
    """Learn T(x,y,z)=core(Cx,Cy,Cz) without a supplied dimension/certificate.

    The complete classical representation is exact with probability >=1-delta.
    For actual k=n-dim(rad T), the default cumulative rule has worst-case
    query cost O(k**2+log(1/delta)). The optional consecutive rule instead has
    worst-case O(k**2+(k+1)*log(1/delta)) and expected O(k**2+log(1/delta)).
    These are logical oracle-query bounds, not classical simulator runtimes.
    """
    radical = recover_radical_adaptive(oracle, rng, delta=delta, stopping_rule=stopping_rule)
    start = oracle.quantum_queries
    core = _learn_core_on_pivots(oracle, radical.pivots)
    return ActiveCoreRecovery(radical, core, oracle.quantum_queries - start)


def guaranteed_isotropic_dimension(dimension: int) -> int:
    """ceil((sqrt(8*d+1)-1)/2), evaluated with exact integer arithmetic."""
    if dimension < 0:
        raise ValueError("The dimension must be nonnegative.")
    answer = (isqrt(8 * dimension + 1) - 1) // 2
    return answer + int(answer * (answer + 1) < 2 * dimension)


@dataclass(frozen=True)
class IsotropicRecovery:
    status: str
    basis: tuple[int, ...]
    guaranteed_dimension: int
    sampling_queries: int
    extension_queries: int
    guarantee: str
    delta: float

    @property
    def total_quantum_queries(self) -> int:
        return self.sampling_queries + self.extension_queries


def greedy_isotropic_subspace(oracle: CoherentValueOracle,
                              working_basis: Optional[Sequence[int]] = None) -> IsotropicRecovery:
    """Construct an exact totally isotropic subspace of a supplied subspace.

    With d independent working_basis vectors, returns s=ceil((sqrt(8d+1)-1)/2)
    independent vectors. Each new vector solves T(u_i,u_j,x)=0 for every pair
    in the existing basis. It uses at most C(s-1,2) one-query contractions.
    No radical promise is needed for this standalone algorithm.
    """
    basis = tuple(1 << i for i in range(oracle.n)) if working_basis is None else tuple(working_basis)
    for vector in basis:
        _validate_vector(vector, oracle.n)
    if gf2_rank(basis, oracle.n) != len(basis):
        raise ValueError("working_basis must be linearly independent.")
    d = len(basis)
    target = guaranteed_isotropic_dimension(d)
    constraints = GF2RowSpace(d)
    chosen_span = GF2RowSpace(d)
    chosen_coordinates: list[int] = []
    start = oracle.quantum_queries
    while len(chosen_coordinates) < target:
        candidate = next((vector for vector in gf2_nullspace(constraints.rows, d)
                          if not chosen_span.contains(vector)), None)
        if candidate is None:
            raise AssertionError("The dimension guarantee failed; check the oracle promise.")
        chosen_coordinates.append(candidate)
        chosen_span.add(candidate)
        if len(chosen_coordinates) == target:
            break
        new_vector = embed_columns(basis, candidate)
        for old in chosen_coordinates[:-1]:
            old_vector = embed_columns(basis, old)
            constraints.add(oracle.bv_contraction(old_vector, new_vector, basis))
    return IsotropicRecovery("success", tuple(embed_columns(basis, v) for v in chosen_coordinates),
                             target, 0, oracle.quantum_queries - start, "exact", 0.0)


def radical_then_isotropic(oracle: CoherentValueOracle, rng: random.Random, *,
                          delta: float = 1 / 3,
                          exact_active_dimension: Optional[int] = None,
                          max_samples: Optional[int] = None) -> IsotropicRecovery:
    """Recover the radical, construct an isotropic quotient, and lift it.

    On successful radical recovery, the output dimension is
    dim(rad T)+ceil((sqrt(8*k+1)-1)/2). If k is not supplied, the result has
    error probability at most delta. If exact k is supplied, a successful
    answer is exact under that promise; a timeout produces explicit failure.
    """
    if exact_active_dimension is None:
        if max_samples is not None:
            raise ValueError("max_samples is available only with an exact dimension promise.")
        radical = recover_radical_adaptive(oracle, rng, delta=delta)
    else:
        radical = recover_radical_known_dimension(oracle, exact_active_dimension, rng,
                                                  delta=delta, max_samples=max_samples)
    if radical.status == "failure":
        return IsotropicRecovery("failure", (), 0, radical.sampling_queries, 0,
                                 radical.guarantee, delta)
    quotient_basis = tuple(1 << pivot for pivot in radical.pivots)
    quotient = greedy_isotropic_subspace(oracle, quotient_basis)
    assert radical.radical_basis is not None
    lifted = radical.radical_basis + quotient.basis
    return IsotropicRecovery("success", lifted, len(lifted), radical.sampling_queries,
                             quotient.extension_queries, radical.guarantee, delta)


__all__ = [
    "ActiveCoreRecovery", "AlternatingTrilinearTensor", "CoherentValueOracle",
    "GF2RowSpace", "IsotropicRecovery", "OraclePromiseError", "QueryCounts",
    "RadicalRecovery", "adaptive_stage_threshold", "adaptive_worst_case_samples",
    "apply_linear_map", "cumulative_sampling_offset", "embed_columns", "fixed_sampling_budget", "gf2_dot",
    "gf2_nullspace", "gf2_rank", "gf2_rref", "guaranteed_isotropic_dimension",
    "greedy_isotropic_subspace", "radical_then_isotropic", "recover_active_core_adaptive",
    "recover_active_core_known_dimension", "recover_radical_adaptive",
    "recover_radical_fixed_budget", "recover_radical_known_dimension",
]
