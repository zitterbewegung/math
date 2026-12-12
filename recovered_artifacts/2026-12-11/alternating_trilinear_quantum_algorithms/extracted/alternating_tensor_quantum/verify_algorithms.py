#!/usr/bin/env python3
"""Reproduce exact small-instance checks for tensor_algorithms.py.

Run ``python verify_algorithms.py``. This is classical verification, not a
hardware experiment or runtime-speedup benchmark. Every simulated BV call
performs an actual Walsh transform. Logical quantum queries and ordinary
simulator evaluations are reported separately. Seeds and hidden invertible
transformations are included in verification_results.json.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
from itertools import combinations, product
import json
from math import exp
from pathlib import Path
import random
import sys
import time

from tensor_algorithms import (
    AlternatingTrilinearTensor, CoherentValueOracle, GF2RowSpace, OraclePromiseError,
    adaptive_worst_case_samples, apply_linear_map, cumulative_sampling_offset,
    fixed_sampling_budget, gf2_dot, gf2_nullspace, gf2_rank, gf2_rref,
    guaranteed_isotropic_dimension, greedy_isotropic_subspace, radical_then_isotropic,
    recover_active_core_adaptive, recover_active_core_known_dimension,
    recover_radical_fixed_budget,
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def span_elements(basis: tuple[int, ...]) -> set[int]:
    answer = {0}
    for vector in basis:
        answer |= {element ^ vector for element in tuple(answer)}
    return answer


def pair_count(dimension: int) -> int:
    return dimension * (dimension - 1) // 2


def extension_pair_count(dimension: int) -> int:
    return pair_count(dimension - 1) if dimension >= 2 else 0


def random_invertible_rows(n: int, rng: random.Random) -> tuple[int, ...]:
    rows = [1 << i for i in range(n)]
    if n >= 2:
        for _ in range(6 * n * n):
            i, j = rng.sample(range(n), 2)
            if rng.getrandbits(1):
                rows[i] ^= rows[j]
            else:
                rows[i], rows[j] = rows[j], rows[i]
    require(gf2_rank(rows, n) == n, "Generated change of basis was singular.")
    return tuple(rows)


def random_nondegenerate_core(k: int, rng: random.Random) -> AlternatingTrilinearTensor:
    for _ in range(10000):
        tensor = AlternatingTrilinearTensor.random(k, rng)
        if tensor.explicit_active_dimension() == k:
            return tensor
    raise AssertionError("Failed to find a nondegenerate core in the reproducible search.")


def verify_linear_algebra(rng: random.Random) -> dict:
    cases = 0
    for n in range(8):
        for _ in range(20):
            rows = tuple(rng.getrandbits(n) for _ in range(rng.randrange(n + 3)))
            reduced, pivots = gf2_rref(rows, n)
            nullspace = gf2_nullspace(rows, n)
            explicit_span = span_elements(rows)
            explicit_kernel = {x for x in range(1 << n)
                               if all(gf2_dot(row, x) == 0 for row in rows)}
            require(len(explicit_span) == 1 << len(reduced), "RREF rank disagreed with enumeration.")
            require(span_elements(nullspace) == explicit_kernel, "Kernel basis disagreed with enumeration.")
            require(len(nullspace) + len(reduced) == n, "Rank-nullity failed.")
            incremental = GF2RowSpace(n)
            previous = {0}
            for row in rows:
                independent = incremental.add(row)
                require(independent == (row not in previous), "Incremental independence test failed.")
                previous = span_elements(incremental.rows)
            require(incremental.rows == reduced, "Incremental and batch RREF disagreed.")
            for i, pivot in enumerate(pivots):
                require(apply_linear_map(reduced, 1 << pivot) == 1 << i,
                        "Pivot-coordinate right inverse failed.")
            cases += 1
    return {"random_matrix_cases": cases, "method": "Exhaustive span and kernel enumeration for n<=7"}


def verify_tensor_and_bv_primitives(rng: random.Random) -> dict:
    tensors_checked = value_comparisons = bv_calls = simulated_evaluations = 0
    for n in range(4):
        triples = tuple(combinations(range(n), 3))
        for mask in range(1 << len(triples)):
            tensor = AlternatingTrilinearTensor(n, tuple(triple for i, triple in enumerate(triples)
                                                         if (mask >> i) & 1))
            oracle = CoherentValueOracle(n, tensor.evaluate)
            for x, y, z in product(range(1 << n), repeat=3):
                direct = tensor.evaluate(x, y, z)
                require(direct == tensor.evaluate_by_determinants(x, y, z),
                        "Six-monomial and determinant evaluation disagreed.")
                require(tensor.evaluate(x, x, z) == 0, "Alternation failed.")
                value_comparisons += 1
            for x, y in product(range(1 << n), repeat=2):
                require(oracle.bv_contraction(x, y) == tensor.contraction(x, y),
                        "Walsh BV output was incorrect.")
            require(oracle.scalar_queries == 0, "Quantum routine used scalar queries.")
            require(oracle.simulator_evaluations == oracle.quantum_queries * (1 << n),
                    "Simulator evaluation accounting failed.")
            bv_calls += oracle.quantum_queries
            simulated_evaluations += oracle.simulator_evaluations
            tensors_checked += 1
    # All 16 alternating tensors in dimension four, including queries on
    # arbitrary non-coordinate domains; this is separate from core recovery.
    n = 4
    triples = tuple(combinations(range(n), 3))
    for mask in range(1 << len(triples)):
        tensor = AlternatingTrilinearTensor(n, tuple(triple for i, triple in enumerate(triples)
                                                     if (mask >> i) & 1))
        basis = random_invertible_rows(n, rng)[:3]
        oracle = CoherentValueOracle(n, tensor.evaluate)
        for _ in range(10):
            x, y, z = (rng.getrandbits(n) for _ in range(3))
            require(tensor.evaluate(x, y, z) == tensor.evaluate_by_determinants(x, y, z),
                    "Four-dimensional evaluation cross-check failed.")
            learned = oracle.bv_contraction(x, y, basis)
            expected = sum(tensor.evaluate(x, y, vector) << i for i, vector in enumerate(basis))
            require(learned == expected, "BV failed on a non-coordinate query subspace.")
            value_comparisons += 1
        bv_calls += oracle.quantum_queries
        simulated_evaluations += oracle.simulator_evaluations
        tensors_checked += 1
    nonlinear = CoherentValueOracle(2, lambda x, y, z: (z & 1) & ((z >> 1) & 1))
    try:
        nonlinear.bv_contraction(0, 0)
    except OraclePromiseError:
        pass
    else:
        raise AssertionError("Nonlinear BV slice was not rejected.")
    return {"tensors_checked": tensors_checked,
            "independent_value_comparisons": value_comparisons,
            "successful_actual_walsh_calls": bv_calls,
            "ordinary_simulator_evaluations": simulated_evaluations,
            "nonlinear_slice_rejection": "passed"}


def verify_contraction_gap() -> dict:
    tensor = AlternatingTrilinearTensor(3, ((0, 1, 2),))
    fractions = {}
    for v in range(1, 8):
        rows = tuple(sum(tensor.evaluate(v, 1 << i, 1 << j) << j for j in range(3))
                     for i in range(3))
        rank = gf2_rank(rows, 3)
        ones = sum(tensor.evaluate(v, x, y) for x, y in product(range(8), repeat=2))
        require(rank == 2 and ones == 24, "Sharp alternating-bilinear gap check failed.")
        require(ones / 64 == (1 - 2 ** (-rank)) / 2, "Rank/probability identity failed.")
        fractions[str(v)] = {"bilinear_rank": rank, "ones": ones, "total": 64}
    return {"sharp_probability": "3/8", "directions": fractions}


def make_cases(rng: random.Random) -> list:
    cases = []
    for n in (0, 1, 4, 7):
        cases.append((f"zero_n{n}", AlternatingTrilinearTensor(n), {"construction": "zero"}))
    volume = AlternatingTrilinearTensor(3, ((0, 1, 2),))
    core5 = AlternatingTrilinearTensor(5, ((0, 1, 2), (0, 3, 4)))
    core6 = AlternatingTrilinearTensor(6, ((0, 1, 2), (3, 4, 5)))
    for core in (volume, core5, core6):
        require(core.explicit_active_dimension() == core.n, "Named core was degenerate.")
        cases.append((f"nondegenerate_core_k{core.n}", core, {"construction": "named core"}))
    hidden_pairs = [(volume, 8), (core5, 8), (core6, 9),
                    (random_nondegenerate_core(7, rng), 9),
                    (random_nondegenerate_core(8, rng), 10)]
    for core, n in hidden_pairs:
        transform = random_invertible_rows(n, rng)
        padded = AlternatingTrilinearTensor(n, core.nonzero_triples)
        hidden = padded.pullback(transform, n)
        require(hidden.explicit_active_dimension() == core.n, "GL pullback changed active dimension.")
        cases.append((f"hidden_gl_n{n}_k{core.n}", hidden,
                      {"construction": "zero extension followed by hidden random GL(n,2)",
                       "original_core_terms": core.nonzero_triples,
                       "hidden_invertible_rows": transform}))
    for n in (5, 6, 7, 8):
        cases.append((f"unrestricted_random_n{n}", AlternatingTrilinearTensor.random(n, rng),
                      {"construction": "independent uniform alternating coefficients"}))
    return cases


def check_representation(tensor, recovered, rng: random.Random) -> int:
    require(recovered.status == "success" and recovered.core is not None, "Recovery failed in a correctness check.")
    k = tensor.explicit_active_dimension()
    require(recovered.core.n == k, "Recovered active dimension was incorrect.")
    require(recovered.core.explicit_active_dimension() == k, "Learned core retained a nonzero radical.")
    require(gf2_rref(recovered.radical.radical_basis or (), tensor.n)[0]
            == gf2_rref(tensor.explicit_radical_basis(), tensor.n)[0], "Radical basis was incorrect.")
    require(recovered.materialize() == tensor, "Learned representation did not reproduce every coefficient.")
    for i, column in enumerate(recovered.right_inverse_columns):
        require(apply_linear_map(recovered.coordinate_rows, column) == 1 << i, "C B = I failed.")
    checked = 0
    for i, j, ell in combinations(range(tensor.n), 3):
        require(recovered.evaluate(1 << i, 1 << j, 1 << ell) == tensor.coefficient(i, j, ell),
                "A reconstructed coefficient was incorrect.")
        checked += 1
    for _ in range(24):
        x, y, z = (rng.getrandbits(tensor.n) for _ in range(3))
        require(recovered.evaluate(x, y, z) == tensor.evaluate_by_determinants(x, y, z),
                "A reconstructed value failed independent determinant verification.")
    return checked


def check_isotropic(tensor, basis: tuple[int, ...]) -> None:
    require(gf2_rank(basis, tensor.n) == len(basis), "Isotropic output vectors were dependent.")
    for a, b, c in combinations(basis, 3):
        require(tensor.evaluate_by_determinants(a, b, c) == 0, "Output was not totally isotropic.")


def verify_case(name, tensor, metadata, seed: int, delta: float) -> dict:
    k = tensor.explicit_active_dimension()
    record = {"name": name, "n": tensor.n, "true_active_dimension": k,
              "radical_dimension": tensor.n - k, "coefficient_support_size": len(tensor.nonzero_triples),
              "metadata": metadata, "delta": delta, "algorithms": {}}
    for mode in ("exact_k_correct_or_fail", "unknown_k_cumulative"):
        oracle = CoherentValueOracle(tensor.n, tensor.evaluate)
        rng = random.Random(seed + (0 if mode.startswith("exact") else 100000))
        if mode.startswith("exact"):
            recovered = recover_active_core_known_dimension(oracle, k, rng, delta=delta)
            sample_bound = fixed_sampling_budget(k, delta)
        else:
            recovered = recover_active_core_adaptive(oracle, rng, delta=delta)
            sample_bound = adaptive_worst_case_samples(k, delta)
        checked = check_representation(tensor, recovered, random.Random(seed + 200000))
        require(recovered.radical.sampling_queries <= sample_bound, "Sampling budget exceeded.")
        require(recovered.core_queries == pair_count(k), "Core query count was incorrect.")
        expected_simulator = (recovered.radical.sampling_queries * (1 << tensor.n)
                              + recovered.core_queries * (1 << k))
        require(oracle.simulator_evaluations == expected_simulator, "Oracle/simulator accounting failed.")
        require(oracle.scalar_queries == 0, "Recovery used scalar oracle queries.")
        require(oracle.quantum_queries == recovered.total_quantum_queries, "Logical-query count was inconsistent.")
        record["algorithms"][mode] = {
            "status": "passed", "stopping_rule": recovered.radical.stopping_rule,
            "coordinate_rows": recovered.coordinate_rows,
            "pivot_right_inverse_columns": recovered.right_inverse_columns,
            "radical_basis": recovered.radical.radical_basis,
            "core_nonzero_triples": recovered.core.nonzero_triples,
            "all_ambient_coefficient_checks": checked,
            "sampling_queries": recovered.radical.sampling_queries,
            "sampling_budget_bound": sample_bound, "core_queries": recovered.core_queries,
            "counts": asdict(oracle.counts()),
        }
    standalone_oracle = CoherentValueOracle(tensor.n, tensor.evaluate)
    standalone = greedy_isotropic_subspace(standalone_oracle)
    check_isotropic(tensor, standalone.basis)
    require(len(standalone.basis) == guaranteed_isotropic_dimension(tensor.n), "Standalone dimension bound failed.")
    require(standalone.extension_queries == extension_pair_count(len(standalone.basis)), "Greedy query count failed.")
    record["standalone_isotropic"] = {"dimension": len(standalone.basis), "basis": standalone.basis,
                                      "counts": asdict(standalone_oracle.counts())}
    quotient_oracle = CoherentValueOracle(tensor.n, tensor.evaluate)
    lifted = radical_then_isotropic(quotient_oracle, random.Random(seed + 300000),
                                    delta=delta, exact_active_dimension=k)
    require(lifted.status == "success", "Promised radical stage timed out.")
    check_isotropic(tensor, lifted.basis)
    expected_dimension = tensor.n - k + guaranteed_isotropic_dimension(k)
    require(len(lifted.basis) == expected_dimension, "Radical-plus-quotient dimension bound failed.")
    require(lifted.extension_queries == extension_pair_count(guaranteed_isotropic_dimension(k)),
            "Quotient greedy query count failed.")
    record["radical_quotient_isotropic"] = {
        "dimension": len(lifted.basis), "guaranteed_dimension": expected_dimension,
        "basis": lifted.basis, "sampling_queries": lifted.sampling_queries,
        "extension_queries": lifted.extension_queries, "counts": asdict(quotient_oracle.counts())}
    return record


def verify_timeout_and_other_modes(seed: int, delta: float) -> dict:
    tensor = AlternatingTrilinearTensor(5, ((0, 1, 2), (0, 3, 4)))
    failures = []
    for budget in (0, 4):
        oracle = CoherentValueOracle(tensor.n, tensor.evaluate)
        result = recover_active_core_known_dimension(oracle, 5, random.Random(seed),
                                                     delta=delta, max_samples=budget)
        require(result.status == "failure" and result.core is None, "Impossible budget did not report failure.")
        require(result.radical.radical_basis is None and result.core_queries == 0,
                "Timeout incorrectly supplied a certified radical or core.")
        require(oracle.quantum_queries == budget, "Timeout accounting failed.")
        failures.append({"budget": budget, "status": result.status, "counts": asdict(oracle.counts())})
    fixed_oracle = CoherentValueOracle(tensor.n, tensor.evaluate)
    fixed = recover_radical_fixed_budget(fixed_oracle, random.Random(seed + 1), delta=delta)
    require(fixed.radical_basis == (), "Fixed-budget radical recovery was incorrect.")
    consecutive_oracle = CoherentValueOracle(5, tensor.evaluate)
    consecutive = recover_active_core_adaptive(consecutive_oracle, random.Random(seed + 2),
                                               delta=delta, stopping_rule="consecutive")
    check_representation(tensor, consecutive, random.Random(seed + 3))
    require(consecutive.radical.sampling_queries <= adaptive_worst_case_samples(5, delta, "consecutive"),
            "Consecutive stopping budget failed.")
    padded = AlternatingTrilinearTensor(8, ((0, 1, 2),))
    adaptive_oracle = CoherentValueOracle(8, padded.evaluate)
    adaptive = radical_then_isotropic(adaptive_oracle, random.Random(seed + 4), delta=delta)
    check_isotropic(padded, adaptive.basis)
    require(len(adaptive.basis) == 7, "Unknown-dimension quotient output was incorrect.")
    offset = cumulative_sampling_offset(delta)
    analytic_error_bound = exp(-2 * offset / 3) / (1 - exp(-2 / 3))
    require(analytic_error_bound < delta, "Cumulative stopping error constant failed.")
    return {"correct_or_fail_timeouts": failures,
            "fixed_budget_radical_counts": asdict(fixed_oracle.counts()),
            "optional_consecutive_rule_counts": asdict(consecutive_oracle.counts()),
            "unknown_dimension_isotropic_counts": asdict(adaptive_oracle.counts()),
            "unknown_dimension_isotropic_dimension": len(adaptive.basis),
            "cumulative_offset_L": offset, "analytic_cumulative_error_bound": analytic_error_bound}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20261210)
    parser.add_argument("--delta", type=float, default=1e-4)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    log_lines = []

    def report(message: str) -> None:
        print(message, flush=True)
        log_lines.append(message)

    results = {"status": "running", "seed": args.seed, "delta": args.delta,
               "python_version": sys.version.split()[0],
               "experiment_type": "Exact classical Walsh-state simulation and independent finite-field checks",
               "scope": "Correctness and logical oracle-query accounting; no quantum hardware or runtime-speedup claim",
               "cases": []}
    try:
        report("Verifying GF(2) algebra against exhaustive vector enumeration.")
        results["linear_algebra"] = verify_linear_algebra(random.Random(args.seed))
        report("Verifying tensor evaluation and actual Walsh BV contractions.")
        results["primitives"] = verify_tensor_and_bv_primitives(random.Random(args.seed + 1))
        results["alternating_contraction_gap"] = verify_contraction_gap()
        for index, (name, tensor, metadata) in enumerate(make_cases(random.Random(args.seed + 2))):
            report(f"Checking {name}: n={tensor.n}, active dimension={tensor.explicit_active_dimension()}.")
            record = verify_case(name, tensor, metadata, args.seed + 1000 * (index + 1), args.delta)
            results["cases"].append(record)
            counts = {mode: data["counts"]["quantum_queries"] for mode, data in record["algorithms"].items()}
            report(f"  Passed full coefficient, radical, and isotropic checks; logical queries={counts}.")
        results["timeouts_and_other_modes"] = verify_timeout_and_other_modes(args.seed + 900000, args.delta)
        results["status"] = "passed"
        results["summary"] = {
            "tensor_recovery_cases": len(results["cases"]),
            "complete_core_recoveries": 2 * len(results["cases"]),
            "standalone_isotropic_constructions": len(results["cases"]),
            "radical_quotient_isotropic_constructions": len(results["cases"]) + 1,
            "all_ambient_coefficient_checks": sum(item["all_ambient_coefficient_checks"]
                for case in results["cases"] for item in case["algorithms"].values()),
            "logical_queries_in_core_recovery_tests": sum(item["counts"]["quantum_queries"]
                for case in results["cases"] for item in case["algorithms"].values()),
            "ordinary_simulator_evaluations_in_core_recovery_tests": sum(item["counts"]["simulator_evaluations"]
                for case in results["cases"] for item in case["algorithms"].values())}
        report("All checks passed. Logical queries describe ideal coherent access; simulator work is counted separately.")
    except Exception as error:
        results["status"] = "failed"
        results["error"] = f"{type(error).__name__}: {error}"
        report(results["error"])
        raise
    finally:
        results["elapsed_classical_simulation_seconds"] = time.perf_counter() - started
        (args.output_dir / "verification_results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        (args.output_dir / "verification_results.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
