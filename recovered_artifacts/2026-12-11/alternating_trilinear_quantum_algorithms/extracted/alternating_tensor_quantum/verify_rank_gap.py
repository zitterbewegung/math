"""Reproducible, small, classical state-vector checks for rank-gap recovery.

Run:
    python verify_rank_gap.py

The runner writes rank_gap_results.json and rank_gap_results.log beside itself.
It validates explicit contraction ranks independently with dense binary arrays,
checks every direction of three tiny exact-gap fixtures, checks actual Grover
states and Walsh transforms, and executes measured adaptive recovery.  It also
demonstrates promise failure and the difference between maximal and maximum
isotropic spaces.  These checks are not a quantum hardware experiment, a
scaling benchmark, a proof of novelty, or an algorithm for the general maximum
isotropic-space problem.  Complete promise enumeration is validation only.
"""

from __future__ import annotations

from itertools import combinations, permutations
import json
import math
from pathlib import Path
import platform
import time

import numpy as np

from rank_gap_recovery import (
    ExplicitAlternatingTensor,
    RankPredicateSimulator,
    RecoveryBudgetExceeded,
    amplified_state,
    check_isotropy,
    exhaustive_gap_check,
    gf2_nullspace,
    grover_iterations,
    make_exact_gap_fixture,
    maximal_not_maximum_fixture,
    recover_rank_gap,
    same_subspace,
    span_vectors,
    uniform_subspace_state,
    walsh_hadamard,
)


def require(condition: bool, description: str) -> None:
    if not condition:
        raise AssertionError(description)


def dense_tensor(tensor: ExplicitAlternatingTensor) -> np.ndarray:
    """Independently expand all six permutations of each explicit coefficient."""
    answer = np.zeros((tensor.n, tensor.n, tensor.n), dtype=np.int64)
    for triple in tensor.nonzero_triples:
        for ordered in permutations(triple):
            answer[ordered] ^= 1
    return answer


def vector_bits(vector: int, n: int) -> np.ndarray:
    return np.array([(vector >> i) & 1 for i in range(n)], dtype=np.int64)


def dense_contraction(array: np.ndarray, vector: int) -> np.ndarray:
    return np.tensordot(vector_bits(vector, len(array)), array, axes=(0, 0)) % 2


def independent_binary_rank(matrix: np.ndarray) -> int:
    """Dense entry-wise elimination independent of the bit-mask implementation."""
    work = np.asarray(matrix, dtype=np.int64).copy() % 2
    row = 0
    for column in range(work.shape[1]):
        candidates = np.flatnonzero(work[row:, column])
        if len(candidates) == 0:
            continue
        pivot = row + int(candidates[0])
        work[[row, pivot]] = work[[pivot, row]]
        below = np.flatnonzero(work[row + 1:, column]) + row + 1
        work[below] ^= work[row]
        row += 1
        if row == work.shape[0]:
            break
    return row


def independent_isotropy(array: np.ndarray, basis: list[int] | tuple[int, ...]) -> bool:
    n = len(array)
    if len(basis) == 0:
        return True
    matrix = np.array([vector_bits(vector, n) for vector in basis], dtype=np.int64)
    if independent_binary_rank(matrix) != len(basis):
        return False
    for vector in basis:
        restriction = (matrix @ dense_contraction(array, vector) @ matrix.T) % 2
        if np.any(restriction):
            return False
    return True


def exact_expected_logical_queries(codimension: int) -> float:
    """Ideal expected oracle count for this specific schedule, not all algorithms."""
    answer = 0.0
    for remaining in range(1, codimension + 1):
        density = 2.0 ** (-remaining)
        iterations = grover_iterations(density)
        success = math.sin((2 * iterations + 1) * math.asin(math.sqrt(density))) ** 2
        new_equation = 1.0 - density
        answer += (iterations + 1) / (success * new_equation)
    return answer


def validate_fixture(codimension: int, log: list[str]) -> dict:
    fixture = make_exact_gap_fixture(codimension, rotation_seed=20261210 + codimension)
    tensor = fixture["tensor"]
    n = tensor.n
    hidden = fixture["hidden_basis"]
    dual = fixture["dual_basis"]
    array = dense_tensor(tensor)
    require(independent_isotropy(array, hidden), "Hidden space fails independent isotropy")
    rank_histogram: dict[str, int] = {}
    for vector in range(1 << n):
        matrix = dense_contraction(array, vector)
        rows = tensor.contraction_rows(vector)
        expected_rows = tuple(sum(int(matrix[i, j]) << j for j in range(n)) for i in range(n))
        require(rows == expected_rows, f"Contraction mismatch at n={n}, v={vector}")
        rank = independent_binary_rank(matrix)
        require(rank == tensor.contraction_rank(vector), f"Rank mismatch at n={n}, v={vector}")
        require(rank % 2 == 0, "Alternating contraction has odd rank")
        require(np.all(np.diag(matrix) == 0) and np.array_equal(matrix, matrix.T),
                "Contraction is not alternating")
        rank_histogram[str(rank)] = rank_histogram.get(str(rank), 0) + 1
    gap = exhaustive_gap_check(tensor, hidden, codimension)
    require(gap["exact_gap"] and gap["dimension_matches_codimension"], "Exact rank gap failed")
    target_set = set(span_vectors(hidden))
    coordinate_axes_inside = sum((1 << i) in target_set for i in range(n))
    require(coordinate_axes_inside < len(hidden), "Fixture rotation left a coordinate space")

    oracle = RankPredicateSimulator(tensor, codimension)
    expected_hidden_state = uniform_subspace_state(hidden, n)
    expected_dual_state = uniform_subspace_state(dual, n)
    state_checks: list[dict] = []
    for k in range(codimension):
        ambient = gf2_nullspace(dual[:k], n)
        density = 2.0 ** (-(codimension - k))
        initial = uniform_subspace_state(ambient, n)
        initial_density = float(np.dot(initial[oracle.mask], initial[oracle.mask]))
        require(abs(initial_density - density) < 1e-12, "Adaptive density mismatch")
        state, iterations = amplified_state(oracle, ambient, density)
        norm_error = abs(float(np.dot(state, state)) - 1.0)
        good_probability = float(np.dot(state[oracle.mask], state[oracle.mask]))
        predicted_probability = math.sin((2 * iterations + 1) * math.asin(math.sqrt(density))) ** 2
        require(abs(good_probability - predicted_probability) < 1e-12,
                "Grover rotation does not match its analytic probability")
        require(good_probability >= 0.5 - 1e-12, "Amplification success below proved bound")
        conditional = np.where(oracle.mask, state, 0.0) / math.sqrt(good_probability)
        conditional_error = float(np.max(np.abs(conditional - expected_hidden_state)))
        transformed = walsh_hadamard(conditional)
        fourier_error = float(np.max(np.abs(transformed - expected_dual_state)))
        require(norm_error < 1e-12 and conditional_error < 1e-12 and fourier_error < 1e-12,
                "State-vector uniformity or Fourier identity failed")
        state_checks.append({"known_dual_dimension": k, "ambient_dimension": len(ambient),
                             "membership_density": initial_density, "grover_iterations": iterations,
                             "actual_acceptance_probability": good_probability,
                             "predicted_acceptance_probability": predicted_probability,
                             "state_norm_error": norm_error,
                             "conditional_uniform_W_max_amplitude_error": conditional_error,
                             "fourier_uniform_W_perp_max_amplitude_error": fourier_error})

    runs: list[dict] = []
    example_trace = None
    for seed in range(12):
        result = recover_rank_gap(tensor, codimension, seed=seed, oracle_budget=2000)
        require(same_subspace(result["basis"], hidden, n), "Recovered space differs from hidden space")
        require(independent_isotropy(array, result["basis"]), "Recovered certificate failed independent check")
        require(same_subspace(result["dual_basis"], dual, n), "Recovered dual space is incorrect")
        require(result["logical_oracle_calls"] == result["logical_phase_oracle_calls"] +
                result["logical_value_oracle_calls"], "Logical query accounting mismatch")
        require(result["logical_value_oracle_calls"] == len(result["trace"]),
                "Each attempt needs one membership measurement")
        require(result["logical_phase_oracle_calls"] ==
                sum(item["grover_iterations"] for item in result["trace"]),
                "Each Grover iteration needs one phase oracle")
        for item in result["trace"]:
            if item["predicate_accepted"]:
                sampled = item["fourier_sample"]
                require(all(((sampled & vector).bit_count() & 1) == 0 for vector in hidden),
                        "Fourier sample is outside the true annihilator")
        if seed == 0:
            example_trace = result
        runs.append({"seed": seed, "logical_oracle_calls": result["logical_oracle_calls"],
                     "phase_calls": result["logical_phase_oracle_calls"],
                     "value_calls": result["logical_value_oracle_calls"],
                     "attempts": result["attempts"],
                     "simulator_seconds": result["simulator_seconds"]})
    log.append(f"PASS n={n}, h={len(hidden)}, r={codimension}: all {1 << n} contractions independently checked; "
               f"exact gap; {codimension} full state-vector identities; 12/12 recovery runs.")
    return {"n": n, "h": len(hidden), "r": codimension,
            "construction": "finite-field alternating pencil, then invertible hidden-coordinate rotation",
            "is_random_planted_distribution_sample": False,
            "field_degree": fixture["field_degree"], "field_modulus_bitmask": fixture["field_modulus"],
            "rotation_seed": fixture["rotation_seed"],
            "rotation_columns": list(fixture["rotation_columns"]),
            "nonzero_coefficients": [list(triple) for triple in tensor.nonzero_triples],
            "hidden_basis": list(hidden), "hidden_dual_basis": list(dual),
            "coordinate_axes_inside_hidden_space": coordinate_axes_inside,
            "gap_check": gap, "contraction_rank_histogram": rank_histogram,
            "state_vector_checks": state_checks, "recovery_runs": runs,
            "ideal_expected_logical_query_count_for_this_schedule": exact_expected_logical_queries(codimension),
            "example_complete_recovery_trace": example_trace}


def validate_promise_failure(log: list[str]) -> dict:
    tensor = ExplicitAlternatingTensor(4, ((0, 1, 2),))
    hidden = (1 << 0, 1 << 1, 1 << 3)
    gap = exhaustive_gap_check(tensor, hidden, 1)
    require(gap["isotropy"]["valid"] and not gap["exact_gap"], "Bad promise fixture is unsuitable")
    require(gap["accepted_vectors"] == 1 << tensor.n, "Expected universal rank predicate")
    try:
        recover_rank_gap(tensor, 1, seed=0, oracle_budget=32)
    except RecoveryBudgetExceeded as failure:
        require(failure.logical_calls == 32 and len(failure.partial_dual_basis) == 0,
                "Promise-failure example did not stall as predicted")
        require(all(item["predicate_accepted"] and item["fourier_sample"] == 0
                    for item in failure.trace), "Universal predicate Fourier-samples should be zero")
        result = {"n": 4, "h": 3, "r": 1,
                  "nonzero_coefficients": [[0, 1, 2]], "isotropic_basis": list(hidden),
                  "gap_check": gap, "observed_outcome": "query budget exhausted",
                  "logical_oracle_calls": failure.logical_calls,
                  "recovered_dual_dimension": len(failure.partial_dual_basis),
                  "all_32_fourier_samples_zero": True,
                  "reason": "All contraction ranks are at most 2, so the predicate reveals no hidden space."}
    else:
        raise AssertionError("Recovery unexpectedly succeeded on universal-predicate counterexample")
    log.append("PASS promise necessity: n=4,r=1 has an isotropic 3-space but universal rank predicate; "
               "32 zero Fourier samples exhaust the recovery budget.")
    return result


def validate_maximal_counterexample(log: list[str]) -> dict:
    fixture = maximal_not_maximum_fixture()
    tensor = fixture["tensor"]
    small = fixture["maximal_basis"]
    large = fixture["maximum_basis"]
    extension = fixture["extension_basis"]
    array = dense_tensor(tensor)
    require(independent_isotropy(array, small) and independent_isotropy(array, large),
            "Counterexample spaces are not isotropic")
    require(same_subspace(small, extension, tensor.n), "Small space is extendible")
    for vector in range(1 << tensor.n):
        if vector not in set(span_vectors(small)):
            require(not check_isotropy(tensor, small + (vector,))["valid"],
                    "An outside direction extends the allegedly maximal space")
    require(np.any(array), "Nonzero tensor needed to rule out dimension five")
    log.append("PASS maximal-versus-maximum counterexample: a nonextendible isotropic 3-space and "
               "an isotropic 4-space for the same nonzero alternating tensor on F_2^5.")
    return {"n": tensor.n, "nonzero_coefficients": [list(t) for t in tensor.nonzero_triples],
            "maximal_isotropic_basis": list(small), "maximal_dimension": len(small),
            "extension_space_basis": list(extension),
            "maximum_isotropic_basis": list(large), "maximum_dimension": len(large),
            "maximum_dimension_proof": "A 4-space is exhibited; the only 5-space is the ambient space, on which T is nonzero.",
            "all_outside_extensions_checked": (1 << tensor.n) - (1 << len(small))}


def main() -> None:
    started = time.perf_counter()
    log = ["Rank-gap recovery validation", "All computation below is a classical state-vector simulation."]
    fixtures = [validate_fixture(r, log) for r in (1, 2, 3)]
    failure = validate_promise_failure(log)
    maximal = validate_maximal_counterexample(log)
    zero = ExplicitAlternatingTensor(3, ())
    zero_result = recover_rank_gap(zero, 0)
    require(zero_result["logical_oracle_calls"] == 0 and len(zero_result["basis"]) == 3,
            "Codimension-zero boundary case failed")
    log.append("PASS codimension-zero boundary case: zero tensor, ambient isotropic space, no oracle calls.")
    results = {"status": "PASS", "validation_type": "classical state-vector simulation and exhaustive tiny-instance checks",
               "python_version": platform.python_version(), "numpy_version": np.__version__,
               "fixtures": fixtures, "promise_failure_example": failure,
               "maximal_not_maximum_example": maximal, "zero_codimension_case": zero_result,
               "total_seconds": time.perf_counter() - started,
               "limitations": [
                   "No quantum processor was used; dense state vectors take exponential classical memory.",
                   "The simulator enumerates all predicate values; this is reported separately from modeled logical quantum queries.",
                   "Rank-gap recovery assumes an exact global promise and a supplied codimension.",
                   "Output isotropy verification does not establish the global rank-gap promise or maximum dimension.",
                   "The structured fixtures are not random planted samples and do not empirically test the distributional failure bound.",
                   "Finite tests establish implementation checks only, not asymptotic speedup, optimality for explicit tensors, or novelty.",
                   "Logical oracle counts omit reversible gate synthesis, fault-tolerance overhead, and physical resource estimates."
               ]}
    destination = Path(__file__).resolve().parent
    (destination / "rank_gap_results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    log.append(f"PASS all validations in {results['total_seconds']:.3f} seconds.")
    (destination / "rank_gap_results.log").write_text("\n".join(log) + "\n", encoding="utf-8")
    print("\n".join(log))


if __name__ == "__main__":
    main()
