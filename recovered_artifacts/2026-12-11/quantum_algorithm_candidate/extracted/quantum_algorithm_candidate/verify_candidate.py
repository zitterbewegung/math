#!/usr/bin/env python3
"""Reproducible small exact checks for the supplied-certificate hybrid sampler.

Run: python verify_candidate.py

The production symbolic compiler is exercised without a control truth table.
Exponential enumeration and NumPy statevectors occur only in this verification
script and its reference helpers.  Passing checks is evidence about these finite
cases, not machine-checked proof, hardware execution, or a performance claim.
"""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import platform
import random
import re

import numpy as np

from hybrid_sampler import (
    BoolPoly,
    NormalFormCertificate,
    QuantumProgram,
    cubic_demo_certificate,
    emit_phase_program,
    gf2_inverse,
    gf2_matvec,
    gf2_transpose,
    hybrid_sample,
    linear_polynomials,
    simulate_program,
    statevector_runner,
    walsh_spectrum,
)


SEED = 20261210


def random_polynomial(nvars: int, degree: int, rng: random.Random,
                      density: float) -> BoolPoly:
    masks = []
    for size in range(min(degree, nvars) + 1):
        for support in combinations(range(nvars), size):
            if rng.random() < density:
                masks.append(sum(1 << i for i in support))
    return BoolPoly.from_masks(nvars, masks)


def random_certificate(r: int, m: int, rng: random.Random) -> NormalFormCertificate:
    # Edges move through three ordered levels, so all length-three products vanish.
    # Strict upper triangularity also supplies a direct invertibility certificate.
    levels = [min(2, (3 * i) // max(m, 1)) for i in range(m)]
    matrix = tuple(tuple(
        random_polynomial(r, 1, rng, 0.35) if levels[i] < levels[j]
        else BoolPoly.zero(r) for j in range(m)) for i in range(m))
    h = random_polynomial(r + m, 3, rng, 0.19)
    ell = tuple(random_polynomial(r, 2, rng, 0.28) for _ in range(m))
    return NormalFormCertificate(r, m, h, ell, matrix, 3)


def random_invertible(n: int, rng: random.Random) -> tuple[int, ...]:
    rows = [1 << i for i in range(n)]
    if n > 1:
        for _ in range(12 * n):
            i, j = rng.sample(range(n), 2)
            if rng.random() < 0.2:
                rows[i], rows[j] = rows[j], rows[i]
            else:
                rows[i] ^= rows[j]
    inverse = gf2_inverse(rows)
    for i in range(n):
        assert gf2_matvec(rows, gf2_matvec(inverse, 1 << i)) == (1 << i)
    return tuple(rows)


def parse_emitted_qasm(text: str) -> tuple[int, tuple[tuple[str, tuple[int, ...]], ...]]:
    """A narrow output-format check, not an independent OpenQASM implementation."""
    width = 0
    gates = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("//") or line in (
            "OPENQASM 2.0;", 'include "qelib1.inc";'):
            continue
        match = re.fullmatch(r"qreg q\[(\d+)\];", line)
        if match:
            width = int(match.group(1))
            continue
        if re.fullmatch(r"creg out\[\d+\];", line):
            continue
        if re.fullmatch(r"measure q\[\d+\] -> out\[\d+\];", line):
            continue
        match = re.fullmatch(r"(h|z|cz|ccx) (q\[\d+\](?:,q\[\d+\]){0,2});", line)
        if not match:
            raise AssertionError(f"Unexpected emitted QASM line: {line}")
        name = match.group(1)
        wires = tuple(int(value) for value in re.findall(r"q\[(\d+)\]", match.group(2)))
        assert len(wires) == {"h": 1, "z": 1, "cz": 2, "ccx": 3}[name]
        assert all(0 <= wire < width for wire in wires)
        assert len(set(wires)) == len(wires)
        gates.append((name, wires))
    return width, tuple(gates)


def verify_program(poly: BoolPoly, program: QuantumProgram) -> dict:
    expected_width = poly.nvars + max(poly.degree - 3, 0)
    assert program.qubits == expected_width
    parsed_width, parsed_gates = parse_emitted_qasm(program.qasm())
    assert parsed_width == program.qubits
    assert parsed_gates == program.gates
    # Run the parsed gate list so a serialization omission cannot be hidden.
    parsed = replace(program, qubits=parsed_width, gates=parsed_gates)
    actual = simulate_program(parsed)
    expected = np.array(walsh_spectrum(poly), dtype=np.float64) / (1 << poly.nvars)
    phase_corrected = actual[:1 << poly.nvars] * program.omitted_global_sign
    error = float(np.max(np.abs(phase_corrected - expected)))
    leakage = float(np.sum(np.abs(actual[1 << poly.nvars:]) ** 2))
    assert error < 3e-12, (error, poly.as_dict(), program.as_dict())
    assert leakage < 1e-20, leakage
    assert abs(float(np.vdot(actual, actual).real) - 1.0) < 1e-11
    return {"amplitude_error": error, "ancilla_leakage": leakage}


def verify_case(name: str, certificate: NormalFormCertificate,
                rng: random.Random) -> dict:
    verified = certificate.validate()
    r, m, n = certificate.controls, certificate.private, certificate.nvars
    basis = random_invertible(n, rng)
    inverse = gf2_inverse(basis)
    public = verified.normal.substitute(linear_polynomials(inverse))
    verified.verify_public_source(public, basis)
    public_walsh = walsh_spectrum(public)
    residual_spectra = {}
    degrees = []
    largest_terms = 0
    for u in range(1 << m):
        for v in range(1 << m):
            compilation = verified.residual(u, v)
            spectrum = walsh_spectrum(compilation.polynomial)
            residual_spectra[(u, v)] = spectrum
            degrees.append(compilation.polynomial.degree)
            largest_terms = max(largest_terms, len(compilation.polynomial.terms))
            # Check the solved b equations pointwise independently of inverse code.
            for c in range(1 << r):
                b = sum(poly.evaluate(c) << i
                        for i, poly in enumerate(compilation.private_b_values))
                output = 0
                for i in range(m):
                    bit = ((b >> i) & 1) ^ certificate.ell[i].evaluate(c)
                    for j in range(m):
                        bit ^= certificate.nilpotent[i][j].evaluate(c) * ((b >> j) & 1)
                    output |= bit << i
                assert output == u
    transpose = gf2_transpose(basis)
    total_mass = 0
    for public_output, actual in enumerate(public_walsh):
        canonical_output = gf2_matvec(transpose, public_output)
        w = canonical_output & ((1 << r) - 1)
        u = (canonical_output >> r) & ((1 << m) - 1)
        v = (canonical_output >> (r + m)) & ((1 << m) - 1)
        expected = (1 << m) * residual_spectra[(u, v)][w]
        assert actual == expected, (name, public_output, actual, expected)
        total_mass += actual * actual
        # Equivalent probability identity with a common exact integer denominator.
        assert actual * actual == (1 << (2 * m)) * residual_spectra[(u, v)][w] ** 2
    assert total_mass == (1 << (2 * n))

    program_results = []
    labels = {(0, 0), (rng.randrange(1 << m), rng.randrange(1 << m))}
    if name.startswith("directed"):
        labels.add((0, 1))
    for u, v in sorted(labels):
        compilation = verified.residual(u, v)
        program_results.append(verify_program(compilation.polynomial, compilation.program))
    # Exercise the public callback and inverse-transpose remapping interface.
    cached_output_map = verified.prepare_output_map(basis)
    samples = [hybrid_sample(verified, statevector_runner(rng), rng,
                             output_map_rows=cached_output_map)
               for _ in range(2)]
    assert all(0 <= value < (1 << n) and public_walsh[value] != 0 for value in samples)
    # A stale/mismatched source must be rejected, including a single constant.
    try:
        verified.verify_public_source(public + BoolPoly.one(n), basis)
    except ValueError:
        mismatch_rejected = True
    else:
        raise AssertionError("Mismatched public source was admitted")

    return {
        "name": name,
        "controls": r,
        "private_per_register": m,
        "original_variables": n,
        "public_source_monomials": len(public.terms),
        "private_labels_checked": 1 << (2 * m),
        "full_output_signed_amplitudes_checked": 1 << n,
        "maximum_residual_degree": max(degrees),
        "maximum_residual_monomials": largest_terms,
        "statevector_programs_checked": len(program_results),
        "maximum_statevector_error": max(x["amplitude_error"] for x in program_results),
        "maximum_ancilla_leakage": max(x["ancilla_leakage"] for x in program_results),
        "complete_source_mismatch_rejected": mismatch_rejected,
        "random_hidden_invertible_remapping_checked": True,
        "output_remapping_uses_cached_inverse_transpose": True,
    }


def verify_rejections() -> dict:
    # M(c) = [1+c] is singular for c=1; N=[c] is outside the certified format.
    c = BoolPoly.variable(1, 0)
    singular = NormalFormCertificate(1, 1, BoolPoly.zero(2),
                                     (BoolPoly.zero(1),), ((c,),), 3)
    singular_at_one = ((1 ^ c.evaluate(1)),)
    try:
        gf2_inverse(singular_at_one)
    except ValueError:
        pass
    else:
        raise AssertionError("Singular example was not singular")
    try:
        singular.validate()
    except ValueError as exc:
        singular_reason = str(exc)
    else:
        raise AssertionError("Singular certificate was admitted")

    # A strict upper triangular length-three path is invertible but fails nu=3.
    zero, one = BoolPoly.zero(1), BoolPoly.one(1)
    chain = tuple(tuple(one if j == i + 1 else zero for j in range(4))
                  for i in range(4))
    wrong_index = NormalFormCertificate(1, 4, BoolPoly.zero(5),
                                       (zero,) * 4, chain, 3)
    try:
        wrong_index.validate()
    except ValueError as exc:
        index_reason = str(exc)
    else:
        raise AssertionError("Incorrect nilpotency index was admitted")
    corrected = replace(wrong_index, nilpotency_index=4).validate()
    assert corrected.certificate.nilpotency_index == 4
    return {
        "singular_example_invalid_certificate_rejected": True,
        "arbitrary_matrix_invertibility_recognition_implemented": False,
        "singular_rejection_reason": singular_reason,
        "incorrect_nilpotency_index_rejected": True,
        "nilpotency_rejection_reason": index_reason,
        "corrected_nilpotency_index_accepted": True,
    }


def verify_dephasing_counterexample() -> dict:
    # Variable order a,x,y.  f=a*x*y has two individually Clifford leaf branches.
    phase = BoolPoly(3, frozenset({7}))
    spectrum = walsh_spectrum(phase)
    coherent = Fraction(sum(value * value for index, value in enumerate(spectrum)
                            if not index & 1), 1 << 6)
    # Removing off-diagonal a coherences gives control |+>,|-> probabilities 1/2.
    state = np.array([1 - 2 * phase.evaluate(x) for x in range(8)], dtype=float) / np.sqrt(8)
    density = np.outer(state, state)
    for i in range(8):
        for j in range(8):
            if (i ^ j) & 1:
                density[i, j] = 0
    h_control = np.zeros((8, 8))
    for i in range(8):
        for bit in (0, 1):
            j = (i & ~1) | bit
            h_control[j, i] = (-1 if ((i & 1) and bit) else 1) / np.sqrt(2)
    dephased = h_control @ density @ h_control.T
    mixed_probability = float(sum(dephased[i, i] for i in range(0, 8, 2)))
    assert coherent == Fraction(3, 4)
    assert abs(mixed_probability - 0.5) < 1e-12
    return {"phase": "a*x*y", "coherent_control_P0": "3/4",
            "dephased_control_P0": "1/2", "checked": True}


def main() -> None:
    rng = random.Random(SEED)
    cases = [("directed_cubic", cubic_demo_certificate())]
    cubic = cubic_demo_certificate()
    r, m = 4, 3
    variables = [BoolPoly.variable(r, i) for i in range(r)]
    zero = BoolPoly.zero(r)
    quartic_matrix = ((zero, variables[0], zero),
                     (zero, zero, variables[1]), (zero, zero, zero))
    quartic = NormalFormCertificate(r, m, BoolPoly.zero(r + m),
                                    (zero, zero, variables[2] * variables[3]),
                                    quartic_matrix, 3)
    cases.append(("directed_quartic", quartic))
    configurations = [(1, 1), (2, 1), (3, 1), (4, 1), (1, 2), (2, 2), (3, 2),
                      (4, 2), (1, 3), (2, 3), (3, 3), (4, 3), (1, 4), (2, 4)]
    for index in range(30):
        r, m = configurations[index % len(configurations)]
        cases.append((f"random_{index:02d}", random_certificate(r, m, rng)))
    case_results = []
    for name, certificate in cases:
        result = verify_case(name, certificate, rng)
        case_results.append(result)
        print(f"PASS {name}: n={result['original_variables']}, "
              f"r={result['controls']}, residual degree <= {result['maximum_residual_degree']}")

    # Ensure directed examples really exercise non-Clifford residual gates.
    cubic_residual = cubic.validate().residual(0, 1)
    assert cubic_residual.polynomial == BoolPoly(3, frozenset({7}))
    quartic_residual = quartic.validate().residual(0, 1)
    assert quartic_residual.polynomial == BoolPoly(4, frozenset({15}))

    higher_degree_results = []
    for degree in range(9):
        r = max(1, degree)
        masks = {(1 << degree) - 1}
        if degree >= 4:
            masks.add((1 << (degree - 1)) - 1)
            masks.add(1 << (degree - 1))
        if degree & 1:
            masks.add(0)
        polynomial = BoolPoly(r, frozenset(masks))
        program = emit_phase_program(polynomial)
        numerical = verify_program(polynomial, program)
        higher_degree_results.append({"degree": degree, **program.as_dict(), **numerical})
        print(f"PASS standalone phase emitter: degree={degree}, qubits={program.qubits}")

    rejections = verify_rejections()
    dephasing = verify_dephasing_counterexample()
    summary = {
        "all_checks_passed": True,
        "seed": SEED,
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "scope": "supplied verified normal-form certificate; terminal output sampling only",
        "blind_certificate_recognition_implemented": False,
        "hardware_execution": False,
        "performance_or_quantum_advantage_claim": False,
        "symbolic_compiler_uses_truth_table": False,
        "validation_uses_exhaustive_small_reference": True,
        "case_count": len(case_results),
        "random_hidden_basis_cases": len(case_results),
        "signed_amplitudes_checked": sum(x["full_output_signed_amplitudes_checked"]
                                         for x in case_results),
        "private_label_compilations_checked": sum(x["private_labels_checked"]
                                                 for x in case_results),
        "residual_statevector_programs_checked": sum(x["statevector_programs_checked"]
                                                    for x in case_results),
        "additional_emitter_cases": len(higher_degree_results),
        "cases_with_cubic_or_higher_residual": sum(x["maximum_residual_degree"] >= 3
                                                 for x in case_results),
        "maximum_original_variables": max(x["original_variables"] for x in case_results),
        "cases": case_results,
        "standalone_emitter_checks": higher_degree_results,
        "rejections": rejections,
        "dephasing_counterexample": dephasing,
        "directed_cubic_example": {
            "source_variables": 9,
            "residual_control_qubits": 3,
            "private_u": 0,
            "private_v": 1,
            "residual_monomial": "c0*c1*c2",
            "ancillas": 0,
        },
        "directed_quartic_example": {
            "source_variables": 10,
            "residual_control_qubits": 4,
            "private_u": 0,
            "private_v": 1,
            "residual_monomial": "c0*c1*c2*c3",
            "ancillas": 1,
        },
        "limitations": [
            "Finite checks do not constitute a formal proof or validate blind discovery.",
            "Quantum circuits were checked using a floating-point NumPy statevector.",
            "OpenQASM serialization received a narrow round-trip check, not a third-party compiler test.",
            "The symbolic compiler may grow with residual ANF size; no unrestricted polynomial bound is claimed.",
            "An ANF constant is retained symbolically but its global phase is omitted in terminal-sampling QASM.",
        ],
    }
    destination = Path(__file__).resolve().parent / "results.json"
    destination.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("PASS singular-source rejection and false-nilpotency rejection")
    print("PASS dephasing counterexample: control P0 is 3/4 coherently, 1/2 after dephasing")
    print(f"ALL CHECKS PASSED: {len(case_results)} source cases, "
          f"{summary['signed_amplitudes_checked']} exact signed amplitudes, "
          f"{summary['residual_statevector_programs_checked'] + len(higher_degree_results)} emitted programs")


if __name__ == "__main__":
    main()
