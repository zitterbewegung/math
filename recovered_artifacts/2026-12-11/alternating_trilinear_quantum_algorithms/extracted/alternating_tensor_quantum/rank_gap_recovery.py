"""Quantum recovery of a rank-detectable isotropic space, with a small simulator.

THEOREM IMPLEMENTED
===================
Let T be an explicit alternating trilinear form on F_2^n.  Given a known
codimension r, assume that

    {v : rank(T(v, ., .)) <= 2*r}

is exactly an (n-r)-dimensional linear subspace W, and T vanishes on W^3.
Amplitude amplification, Fourier sampling, and adaptive restriction recover
W using O(2^(r/2)) expected membership-oracle calls and polynomial quantum
space.  The oracle is a reversible rank computation from the explicit tensor.

This module SIMULATES that algorithm with NumPy state vectors.  It really
performs the Grover sign changes, reflections, conditional measurements, and
Walsh-Hadamard transforms; it does not replace them with uniform sampling from
the answer.  A simulator precomputes all 2^n predicate values, and uses O(2^n)
classical memory.  These exponential simulation costs are recorded separately
from logical quantum-oracle counts.  No quantum runtime advantage is measured.

The global rank-gap promise is an assumption of recovery.  The final isotropy
check certifies the returned space, but does not certify that promise, identify
a planted space without the promise, or establish maximum dimension.  Exhaustive
promise checks in verify_rank_gap.py are validation only, not algorithm steps.

Integer bit i is coordinate i.  A nonzero coefficient (i,j,k), i<j<k,
represents the alternating wedge e_i^* ^ e_j^* ^ e_k^*.  In characteristic two
its six distinct-index permutations all have coefficient one.

The tensor-specific rank threshold is from Blaser, Gullans, Hangleiter, Liu,
and Qiao, arXiv:2609.39918, Theorem 67 and its proof.  The quantum organization
implemented here is a construction using standard amplitude amplification and
Fourier sampling; this code does not establish bibliographic novelty.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
import math
import random
import time
from typing import Iterable, Sequence

import numpy as np


def gf2_dot(x: int, y: int) -> int:
    """The standard binary inner product of bit-mask vectors."""
    return (x & y).bit_count() & 1


def gf2_basis(vectors: Iterable[int], n: int) -> tuple[int, ...]:
    """Return an echelon basis; each pivot is the highest set bit of its row."""
    pivots: dict[int, int] = {}
    for original in vectors:
        value = int(original)
        if not 0 <= value < (1 << n):
            raise ValueError("Vector outside F_2^n")
        while value:
            pivot = value.bit_length() - 1
            if pivot in pivots:
                value ^= pivots[pivot]
            else:
                pivots[pivot] = value
                break
    return tuple(pivots[p] for p in sorted(pivots, reverse=True))


def gf2_rank(rows: Iterable[int], n: int) -> int:
    return len(gf2_basis(rows, n))


def gf2_nullspace(rows: Iterable[int], n: int) -> tuple[int, ...]:
    """A basis for the common nullspace of binary row vectors."""
    basis = gf2_basis(rows, n)
    by_pivot = {row.bit_length() - 1: row for row in basis}
    output: list[int] = []
    for free in range(n):
        if free in by_pivot:
            continue
        vector = 1 << free
        for pivot in sorted(by_pivot):
            if gf2_dot(by_pivot[pivot], vector):
                vector ^= 1 << pivot
        output.append(vector)
    return tuple(output)


def span_vectors(basis: Sequence[int]) -> tuple[int, ...]:
    """Enumerate a span, for simulator state preparation and tiny validation."""
    values = [0]
    for vector in basis:
        values += [old ^ int(vector) for old in values]
    if len(set(values)) != len(values):
        raise ValueError("Expected an independent basis")
    return tuple(values)


def same_subspace(left: Sequence[int], right: Sequence[int], n: int) -> bool:
    left_rank = gf2_rank(left, n)
    right_rank = gf2_rank(right, n)
    return left_rank == right_rank == gf2_rank(tuple(left) + tuple(right), n)


def apply_columns(columns: Sequence[int], vector: int) -> int:
    answer = 0
    for index, column in enumerate(columns):
        if (vector >> index) & 1:
            answer ^= int(column)
    return answer


@dataclass(frozen=True)
class ExplicitAlternatingTensor:
    """An explicit binary alternating tensor, independent of other project code."""

    n: int
    nonzero_triples: tuple[tuple[int, int, int], ...]

    def __post_init__(self) -> None:
        if self.n < 0:
            raise ValueError("n must be nonnegative")
        parity: set[tuple[int, int, int]] = set()
        for raw in self.nonzero_triples:
            if len(raw) != 3:
                raise ValueError("A coefficient needs three indices")
            triple = tuple(sorted(int(index) for index in raw))
            if len(set(triple)) != 3 or not 0 <= triple[0] < triple[-1] < self.n:
                raise ValueError("Coefficients need three distinct valid indices")
            if triple in parity:
                parity.remove(triple)
            else:
                parity.add(triple)
        object.__setattr__(self, "nonzero_triples", tuple(sorted(parity)))

    def evaluate(self, x: int, y: int, z: int) -> int:
        """Evaluate the explicit six-permutation alternating expansion."""
        if any(not 0 <= v < (1 << self.n) for v in (x, y, z)):
            raise ValueError("Argument outside F_2^n")
        value = 0
        for i, j, k in self.nonzero_triples:
            xi, xj, xk = (x >> i) & 1, (x >> j) & 1, (x >> k) & 1
            yi, yj, yk = (y >> i) & 1, (y >> j) & 1, (y >> k) & 1
            zi, zj, zk = (z >> i) & 1, (z >> j) & 1, (z >> k) & 1
            value ^= (xi & yj & zk) ^ (xi & yk & zj)
            value ^= (xj & yi & zk) ^ (xj & yk & zi)
            value ^= (xk & yi & zj) ^ (xk & yj & zi)
        return value

    def contraction_rows(self, vector: int) -> tuple[int, ...]:
        """Rows of T(vector,.,.), formed directly from scalar coefficients."""
        if not 0 <= vector < (1 << self.n):
            raise ValueError("Argument outside F_2^n")
        rows = [0] * self.n
        for i, j, k in self.nonzero_triples:
            for a, b, coefficient_index in ((i, j, k), (i, k, j), (j, k, i)):
                if (vector >> coefficient_index) & 1:
                    rows[a] ^= 1 << b
                    rows[b] ^= 1 << a
        return tuple(rows)

    def contraction_rank(self, vector: int) -> int:
        return gf2_rank(self.contraction_rows(vector), self.n)

    def pullback_columns(self, columns: Sequence[int]) -> "ExplicitAlternatingTensor":
        """Return (x,y,z) -> T(Cx,Cy,Cz), for an invertible binary C."""
        if len(columns) != self.n or gf2_rank(columns, self.n) != self.n:
            raise ValueError("Coordinate change must be invertible and square")
        coefficients = tuple(
            (i, j, k)
            for i, j, k in combinations(range(self.n), 3)
            if self.evaluate(columns[i], columns[j], columns[k])
        )
        return ExplicitAlternatingTensor(self.n, coefficients)


def check_isotropy(tensor: ExplicitAlternatingTensor, basis: Sequence[int]) -> dict:
    """Classically verify the basis and every distinct basis-triple evaluation."""
    rank = gf2_rank(basis, tensor.n)
    if rank != len(basis):
        return {"valid": False, "dimension": rank, "checked_basis_triples": 0,
                "reason": "dependent basis"}
    checked = 0
    for i, j, k in combinations(range(len(basis)), 3):
        checked += 1
        if tensor.evaluate(basis[i], basis[j], basis[k]):
            return {"valid": False, "dimension": rank,
                    "checked_basis_triples": checked, "first_nonzero_triple": [i, j, k]}
    return {"valid": True, "dimension": rank, "checked_basis_triples": checked}


def uniform_subspace_state(basis: Sequence[int], n: int) -> np.ndarray:
    """Exponential classical implementation of efficient quantum preparation."""
    if gf2_rank(basis, n) != len(basis):
        raise ValueError("Expected an independent basis")
    state = np.zeros(1 << n, dtype=np.float64)
    vectors = span_vectors(basis)
    state[list(vectors)] = 1.0 / math.sqrt(len(vectors))
    return state


def walsh_hadamard(state: np.ndarray) -> np.ndarray:
    """The actual normalized Walsh-Hadamard transform of a real state vector."""
    answer = np.asarray(state, dtype=np.float64).copy()
    size = len(answer)
    if size == 0 or size & (size - 1):
        raise ValueError("State-vector length must be a power of two")
    half = 1
    while half < size:
        blocks = answer.reshape(-1, 2 * half)
        left = blocks[:, :half].copy()
        right = blocks[:, half:].copy()
        blocks[:, :half] = left + right
        blocks[:, half:] = left - right
        half *= 2
    return answer / math.sqrt(size)


def grover_iterations(density: float) -> int:
    if not 0.0 < density <= 1.0:
        raise ValueError("A positive density at most one is required")
    theta = math.asin(math.sqrt(density))
    return max(0, int(math.floor(math.pi / (4.0 * theta))))


@dataclass
class RankPredicateSimulator:
    """State-vector implementation of a clean rank-membership oracle.

    Precomputation enumerates every input and is a CLASSICAL SIMULATION cost.
    The logical quantum implementation instead contracts and eliminates
    reversibly on each superposed input, with polynomial time and workspace.
    A clean phase or value invocation is one reported logical oracle call;
    gates needed for computation/uncomputation are not estimated here.
    """

    tensor: ExplicitAlternatingTensor
    codimension: int
    ranks: tuple[int, ...] = field(init=False)
    mask: np.ndarray = field(init=False, repr=False)
    phase_calls: int = field(default=0, init=False)
    value_calls: int = field(default=0, init=False)
    precomputation_seconds: float = field(init=False)

    def __post_init__(self) -> None:
        if not 0 <= self.codimension <= self.tensor.n:
            raise ValueError("Invalid codimension")
        started = time.perf_counter()
        self.ranks = tuple(self.tensor.contraction_rank(v) for v in range(1 << self.tensor.n))
        self.mask = np.array([rank <= 2 * self.codimension for rank in self.ranks], dtype=bool)
        self.precomputation_seconds = time.perf_counter() - started

    @property
    def logical_calls(self) -> int:
        return self.phase_calls + self.value_calls

    def apply_phase(self, state: np.ndarray) -> None:
        self.phase_calls += 1
        state[self.mask] *= -1.0

    def measure_value(self, state: np.ndarray, rng: np.random.Generator) -> tuple[bool, float, np.ndarray | None]:
        """Compute/measure a predicate bit, retaining the accepted input state."""
        self.value_calls += 1
        probability = float(np.dot(state[self.mask], state[self.mask]))
        probability = min(1.0, max(0.0, probability))
        if rng.random() >= probability or probability == 0.0:
            return False, probability, None
        accepted = np.where(self.mask, state, 0.0) / math.sqrt(probability)
        return True, probability, accepted


def amplified_state(oracle: RankPredicateSimulator, ambient_basis: Sequence[int],
                    assumed_density: float) -> tuple[np.ndarray, int]:
    """Perform the actual Grover phase flips and reflections before measurement."""
    initial = uniform_subspace_state(ambient_basis, oracle.tensor.n)
    state = initial.copy()
    iterations = grover_iterations(assumed_density)
    for _ in range(iterations):
        oracle.apply_phase(state)
        state = 2.0 * float(np.dot(initial, state)) * initial - state
    return state, iterations


class RecoveryBudgetExceeded(RuntimeError):
    def __init__(self, logical_calls: int, partial_dual_basis: Sequence[int], trace: list[dict]):
        super().__init__(f"Recovery exhausted its budget after {logical_calls} logical oracle calls")
        self.logical_calls = logical_calls
        self.partial_dual_basis = tuple(partial_dual_basis)
        self.trace = trace


class CertificateVerificationError(RuntimeError):
    """The algorithm reached the requested dimension but its certificate failed."""


def recover_rank_gap(tensor: ExplicitAlternatingTensor, codimension: int, *,
                     seed: int = 0, oracle_budget: int = 10_000) -> dict:
    """Recover W under the stated exact rank-gap promise, returning a full trace.

    The only tensor-dependent information used during quantum recovery is the
    genuine contraction-rank predicate.  No hidden basis is accepted by this
    function.  The known codimension determines each amplification schedule.
    Budget exhaustion is reported, not interpreted as proof of no solution.

    The returned elapsed time and dense-oracle construction costs describe
    this classical simulator.  Logical query counts describe the modeled
    quantum algorithm.  They must not be conflated.
    """
    if not 0 <= codimension <= tensor.n:
        raise ValueError("Invalid codimension")
    if oracle_budget < 0:
        raise ValueError("Budget cannot be negative")
    started = time.perf_counter()
    if codimension == 0:
        basis = tuple(1 << i for i in range(tensor.n))
        certificate = check_isotropy(tensor, basis)
        if not certificate["valid"]:
            raise CertificateVerificationError("The codimension-zero promise requires T=0")
        return {"n": tensor.n, "codimension": 0, "basis": list(basis), "dual_basis": [],
                "logical_phase_oracle_calls": 0, "logical_value_oracle_calls": 0,
                "logical_oracle_calls": 0, "classical_predicate_precomputations": 0,
                "simulator_state_entries": 1 << tensor.n, "attempts": 0, "trace": [],
                "certificate": certificate, "simulator_seconds": time.perf_counter() - started}
    oracle = RankPredicateSimulator(tensor, codimension)
    rng = np.random.default_rng(seed)
    dual_basis: tuple[int, ...] = ()
    trace: list[dict] = []
    while len(dual_basis) < codimension:
        k = len(dual_basis)
        ambient = gf2_nullspace(dual_basis, tensor.n)
        assumed_density = 2.0 ** (-(codimension - k))
        iterations = grover_iterations(assumed_density)
        if oracle.logical_calls + iterations + 1 > oracle_budget:
            raise RecoveryBudgetExceeded(oracle.logical_calls, dual_basis, trace)
        state, performed_iterations = amplified_state(oracle, ambient, assumed_density)
        accepted, probability, conditional = oracle.measure_value(state, rng)
        item = {"stage_dual_dimension": k, "ambient_dimension": len(ambient),
                "assumed_membership_density": assumed_density,
                "grover_iterations": performed_iterations,
                "predicate_acceptance_probability": probability,
                "predicate_accepted": accepted}
        if accepted:
            assert conditional is not None
            transformed = walsh_hadamard(conditional)
            probabilities = transformed * transformed
            probabilities /= float(np.sum(probabilities))
            sampled = int(rng.choice(len(probabilities), p=probabilities))
            enlarged = gf2_basis(dual_basis + (sampled,), tensor.n)
            independent = len(enlarged) > k
            item.update({"fourier_sample": sampled, "sample_independent": independent})
            if independent:
                dual_basis = enlarged
        item["cumulative_logical_oracle_calls"] = oracle.logical_calls
        trace.append(item)
    basis = gf2_nullspace(dual_basis, tensor.n)
    certificate = check_isotropy(tensor, basis)
    if not certificate["valid"]:
        raise CertificateVerificationError(f"Recovered space is not isotropic: {certificate}")
    return {"n": tensor.n, "codimension": codimension, "basis": list(basis),
            "dual_basis": list(dual_basis), "logical_phase_oracle_calls": oracle.phase_calls,
            "logical_value_oracle_calls": oracle.value_calls,
            "logical_oracle_calls": oracle.logical_calls,
            "classical_predicate_precomputations": 1 << tensor.n,
            "classical_predicate_precomputation_seconds": oracle.precomputation_seconds,
            "simulator_state_entries": 1 << tensor.n,
            "simulator_seconds": time.perf_counter() - started,
            "attempts": len(trace), "trace": trace, "certificate": certificate}


def exhaustive_gap_check(tensor: ExplicitAlternatingTensor, hidden_basis: Sequence[int],
                         codimension: int) -> dict:
    """Exponential validation using the known fixture answer, never recovery."""
    target = set(span_vectors(hidden_basis))
    ranks = [tensor.contraction_rank(v) for v in range(1 << tensor.n)]
    accepted = {v for v, rank in enumerate(ranks) if rank <= 2 * codimension}
    inside = [ranks[v] for v in target]
    outside = [rank for v, rank in enumerate(ranks) if v not in target]
    return {"exact_gap": accepted == target,
            "hidden_dimension": gf2_rank(hidden_basis, tensor.n),
            "dimension_matches_codimension": len(hidden_basis) == tensor.n - codimension,
            "isotropy": check_isotropy(tensor, hidden_basis),
            "threshold": 2 * codimension, "accepted_vectors": len(accepted),
            "hidden_vectors": len(target), "false_positives": len(accepted - target),
            "false_negatives": len(target - accepted),
            "maximum_inside_rank": max(inside, default=0),
            "minimum_outside_rank": min(outside) if outside else None,
            "directions_exhaustively_checked": 1 << tensor.n}


def _finite_field_multiply(a: int, b: int, degree: int, modulus: int) -> int:
    answer = 0
    while b:
        if b & 1:
            answer ^= a
        b >>= 1
        a <<= 1
        if a & (1 << degree):
            a ^= modulus
    return answer


def make_exact_gap_fixture(codimension: int = 2, *, rotation_seed: int = 20261210) -> dict:
    """A structured, rotated exact-gap instance for r=1,2,3; not a random plant.

    Let m=r+1, W=A+B with dim A=dim B=m, and let controls have dimension r.
    The i-th alternating form on W has off-diagonal matrix multiplication by
    alpha^i in F_(2^m).  Every nonzero control combination is multiplication
    by a nonzero field element, hence invertible.  Its alternating rank is
    2m>2r.  Thus every outside contraction has rank>2r, while inside ones
    have rank<=2r.  An invertible coordinate change then hides W.
    """
    moduli = {2: 0b111, 3: 0b1011, 4: 0b10011}
    if codimension not in (1, 2, 3):
        raise ValueError("The validated small fixture supports r=1,2,3")
    degree = codimension + 1
    h = 2 * degree
    n = h + codimension
    modulus = moduli[degree]
    triples: list[tuple[int, int, int]] = []
    for control in range(codimension):
        for column in range(degree):
            image = _finite_field_multiply(1 << control, 1 << column, degree, modulus)
            for row in range(degree):
                if (image >> row) & 1:
                    triples.append((row, degree + column, h + control))
    unrotated = ExplicitAlternatingTensor(n, tuple(triples))
    columns = [1 << i for i in range(n)]
    rng = random.Random(rotation_seed)
    for _ in range(8 * n * n):
        source, target = rng.sample(range(n), 2)
        if rng.randrange(4) == 0:
            columns[source], columns[target] = columns[target], columns[source]
        else:
            columns[target] ^= columns[source]
    tensor = unrotated.pullback_columns(columns)
    dual_basis = tuple(sum(((columns[i] >> control) & 1) << i for i in range(n))
                       for control in range(h, n))
    hidden_basis = gf2_nullspace(dual_basis, n)
    return {"tensor": tensor, "unrotated_tensor": unrotated,
            "hidden_basis": hidden_basis, "dual_basis": dual_basis,
            "rotation_columns": tuple(columns), "codimension": codimension,
            "field_degree": degree, "field_modulus": modulus,
            "rotation_seed": rotation_seed}


def maximal_not_maximum_fixture() -> dict:
    """T=z^(x1^y1+x2^y2): a maximal 3-space and a maximum 4-space in F_2^5."""
    tensor = ExplicitAlternatingTensor(5, ((0, 2, 4), (1, 3, 4)))
    smaller = (1 << 4, 1 << 0, 1 << 1)
    larger = (1 << 0, 1 << 1, 1 << 2, 1 << 3)
    extension_rows = tuple(
        sum(tensor.evaluate(1 << coordinate, smaller[i], smaller[j]) << coordinate
            for coordinate in range(tensor.n))
        for i, j in combinations(range(len(smaller)), 2)
    )
    extension_basis = gf2_nullspace(extension_rows, tensor.n)
    return {"tensor": tensor, "maximal_basis": smaller, "maximum_basis": larger,
            "extension_basis": extension_basis}


if __name__ == "__main__":
    import json

    example = make_exact_gap_fixture(2)
    print(json.dumps(recover_rank_gap(example["tensor"], 2, seed=7), indent=2))
