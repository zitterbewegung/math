#!/usr/bin/env python3
"""Certified terminal sampling reduction for a restricted Boolean phase family.

This is a proof-check prototype, not a blind certificate recognizer or a quantum
hardware benchmark.  A supplied certificate describes

    f(c, a, b) = h(c, b) + a^T (ell(c) + M(c) b),   M(c) = I + N(c),

over F_2, with r control variables and two m-variable private registers.  The
certificate supplies a strictly upper triangular affine matrix N and a checked
nilpotency index nu.  All polynomial operations use the Boolean quotient ring
(x_i^2 = x_i).  Symbolic matrix multiplication verifies N**nu = 0 and the inverse
M**-1 = I + N + ... + N**(nu-1), without enumerating the 2**r controls.

For uniformly drawn private Fourier labels u,v, symbolic compilation returns

    B(c) = M(c)**-1 (u + ell(c)),
    G(c) = h(c, B(c)) + v^T B(c).

The exact identity is W_f(w,u,v) = 2**m W_G(w).  Consequently a terminal sample
from H D_f H on |0> can be obtained by drawing u,v uniformly and executing the
r-control residual circuit H D_G H.  This is a statement about the terminal
output distribution, not operator equivalence or coherent state compression.

The emitter uses at most r + max(deg(G)-3, 0) qubits.  It decomposes every CCZ
as H/CCX/H, and reuses clean conjunction ancillas for higher-degree monomials.
An ANF constant changes only global phase and is explicitly omitted from QASM;
the exact signed polynomial and its constant remain in the compilation result.

NumPy is used only by the optional small statevector validation backend.  No
exponential truth table is used by certificate checking or residual compilation.
Symbolic intermediate/output sizes may themselves be exponential if no bound on
nilpotency index, residual degree, or ANF sparsity is imposed.  The experiment
suite uses nu=3.  Merely running this prototype on a classical computer does not
demonstrate a quantum speedup.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import random
from typing import Callable, Iterable, Sequence


@dataclass(frozen=True)
class BoolPoly:
    """Squarefree Boolean ANF; bit mask 0 denotes the constant monomial."""

    nvars: int
    terms: frozenset[int]

    def __post_init__(self) -> None:
        if self.nvars < 0:
            raise ValueError("The number of variables must be nonnegative")
        object.__setattr__(self, "terms", frozenset(self.terms))
        if any(mask < 0 or mask >= (1 << self.nvars) for mask in self.terms):
            raise ValueError("A monomial uses a variable outside this polynomial")

    @classmethod
    def zero(cls, nvars: int) -> "BoolPoly":
        return cls(nvars, frozenset())

    @classmethod
    def one(cls, nvars: int) -> "BoolPoly":
        return cls(nvars, frozenset({0}))

    @classmethod
    def variable(cls, nvars: int, index: int) -> "BoolPoly":
        if not 0 <= index < nvars:
            raise ValueError("Variable index out of range")
        return cls(nvars, frozenset({1 << index}))

    @classmethod
    def from_masks(cls, nvars: int, masks: Iterable[int]) -> "BoolPoly":
        terms: set[int] = set()
        for mask in masks:
            if mask in terms:
                terms.remove(mask)
            else:
                terms.add(mask)
        return cls(nvars, frozenset(terms))

    def __add__(self, other: "BoolPoly") -> "BoolPoly":
        if self.nvars != other.nvars:
            raise ValueError("Polynomial rings do not match")
        return BoolPoly(self.nvars, self.terms ^ other.terms)

    __xor__ = __add__

    def __mul__(self, other: "BoolPoly") -> "BoolPoly":
        if self.nvars != other.nvars:
            raise ValueError("Polynomial rings do not match")
        result: set[int] = set()
        for left in self.terms:
            for right in other.terms:
                mask = left | right
                if mask in result:
                    result.remove(mask)
                else:
                    result.add(mask)
        return BoolPoly(self.nvars, frozenset(result))

    @property
    def degree(self) -> int:
        # The degree of zero is represented as 0 for circuit allocation.
        return max((mask.bit_count() for mask in self.terms), default=0)

    def evaluate(self, value: int) -> int:
        if value < 0 or value >= (1 << self.nvars):
            raise ValueError("Assignment is out of range")
        return sum((value & mask) == mask for mask in self.terms) & 1

    def substitute(
        self, replacements: Sequence["BoolPoly"], target_nvars: int | None = None
    ) -> "BoolPoly":
        """Perform exact ANF substitution, including x_i**2=x_i cancellations."""
        if len(replacements) != self.nvars:
            raise ValueError("One replacement is required per source variable")
        if replacements:
            width = replacements[0].nvars
        elif target_nvars is not None:
            width = target_nvars
        else:
            width = 0
        if target_nvars is not None and target_nvars != width:
            raise ValueError("Target ring does not match replacements")
        if any(poly.nvars != width for poly in replacements):
            raise ValueError("Replacement rings do not match")
        result = BoolPoly.zero(width)
        for mask in self.terms:
            product = BoolPoly.one(width)
            remaining = mask
            while remaining:
                bit = remaining & -remaining
                product = product * replacements[bit.bit_length() - 1]
                remaining ^= bit
            result = result + product
        return result

    def as_dict(self) -> dict:
        return {
            "variables": self.nvars,
            "degree": self.degree,
            "monomial_masks": sorted(self.terms),
            "constant": int(0 in self.terms),
        }


PolyMatrix = tuple[tuple[BoolPoly, ...], ...]


def identity_matrix(size: int, nvars: int) -> PolyMatrix:
    return tuple(
        tuple(BoolPoly.one(nvars) if i == j else BoolPoly.zero(nvars)
              for j in range(size))
        for i in range(size)
    )


def zero_matrix(size: int, nvars: int) -> PolyMatrix:
    return tuple(tuple(BoolPoly.zero(nvars) for _ in range(size))
                 for _ in range(size))


def matrix_add(left: PolyMatrix, right: PolyMatrix) -> PolyMatrix:
    if len(left) != len(right) or any(len(a) != len(b)
                                    for a, b in zip(left, right)):
        raise ValueError("Matrix dimensions do not match")
    return tuple(tuple(a + b for a, b in zip(row_a, row_b))
                 for row_a, row_b in zip(left, right))


def matrix_multiply(left: PolyMatrix, right: PolyMatrix) -> PolyMatrix:
    if not left or not right or len(left[0]) != len(right):
        raise ValueError("Nonempty, compatible matrices are required")
    nvars = left[0][0].nvars
    width = len(right[0])
    output: list[tuple[BoolPoly, ...]] = []
    for row in left:
        result: list[BoolPoly] = []
        for j in range(width):
            entry = BoolPoly.zero(nvars)
            for k, value in enumerate(row):
                entry = entry + value * right[k][j]
            result.append(entry)
        output.append(tuple(result))
    return tuple(output)


def matrix_vector(matrix: PolyMatrix, vector: Sequence[BoolPoly]) -> tuple[BoolPoly, ...]:
    if not matrix or len(matrix[0]) != len(vector):
        raise ValueError("Matrix/vector dimensions do not match")
    output: list[BoolPoly] = []
    for row in matrix:
        value = BoolPoly.zero(row[0].nvars)
        for coefficient, operand in zip(row, vector):
            value = value + coefficient * operand
        output.append(value)
    return tuple(output)


def parity(value: int) -> int:
    return value.bit_count() & 1


def gf2_matvec(rows: Sequence[int], value: int) -> int:
    """Rows are masks, with least-significant bit representing coordinate zero."""
    return sum(parity(row & value) << i for i, row in enumerate(rows))


def gf2_transpose(rows: Sequence[int]) -> tuple[int, ...]:
    n = len(rows)
    if any(row < 0 or row >= (1 << n) for row in rows):
        raise ValueError("A binary matrix row is out of range")
    return tuple(sum(((rows[i] >> j) & 1) << i for i in range(n))
                 for j in range(n))


def gf2_inverse(rows: Sequence[int]) -> tuple[int, ...]:
    n = len(rows)
    if any(row < 0 or row >= (1 << n) for row in rows):
        raise ValueError("A binary matrix row is out of range")
    work = [row | (1 << (n + i)) for i, row in enumerate(rows)]
    for column in range(n):
        pivot = next((i for i in range(column, n)
                      if (work[i] >> column) & 1), None)
        if pivot is None:
            raise ValueError("Singular binary matrix")
        work[column], work[pivot] = work[pivot], work[column]
        for row in range(n):
            if row != column and ((work[row] >> column) & 1):
                work[row] ^= work[column]
    return tuple(row >> n for row in work)


def linear_polynomials(rows: Sequence[int]) -> tuple[BoolPoly, ...]:
    n = len(rows)
    if any(row < 0 or row >= (1 << n) for row in rows):
        raise ValueError("A binary matrix row is out of range")
    return tuple(BoolPoly(n, frozenset(1 << j for j in range(n)
                                      if (row >> j) & 1)) for row in rows)


@dataclass(frozen=True)
class NormalFormCertificate:
    """A supplied normal form; recognition from an arbitrary input is not included.

    `h` uses the variable order c[0:r], b[0:m].  `ell` and matrix entries use
    c[0:r].  The complete source order is c[0:r], a[0:m], b[0:m].
    """

    controls: int
    private: int
    h: BoolPoly
    ell: tuple[BoolPoly, ...]
    nilpotent: PolyMatrix
    nilpotency_index: int = 3

    @property
    def nvars(self) -> int:
        return self.controls + 2 * self.private

    def validate(self) -> "VerifiedCertificate":
        r, m = self.controls, self.private
        if r < 0 or m < 1:
            raise ValueError("Require r >= 0 and m >= 1")
        if self.h.nvars != r + m or self.h.degree > 3:
            raise ValueError("h must be a cubic-or-lower polynomial in (c,b)")
        if len(self.ell) != m or any(poly.nvars != r or poly.degree > 2
                                     for poly in self.ell):
            raise ValueError("ell must contain m quadratic-or-lower control polynomials")
        if len(self.nilpotent) != m or any(len(row) != m for row in self.nilpotent):
            raise ValueError("N must be an m by m matrix")
        for i, row in enumerate(self.nilpotent):
            for j, poly in enumerate(row):
                if poly.nvars != r or poly.degree > 1:
                    raise ValueError("N entries must be affine control polynomials")
                if j <= i and poly.terms:
                    raise ValueError("This certificate format requires strictly upper triangular N")
        if not isinstance(self.nilpotency_index, int) or self.nilpotency_index < 1:
            raise ValueError("Nilpotency index must be a positive integer")
        ident = identity_matrix(m, r)
        inverse = zero_matrix(m, r)
        power = ident
        for _ in range(self.nilpotency_index):
            inverse = matrix_add(inverse, power)
            power = matrix_multiply(power, self.nilpotent)
        if any(poly.terms for row in power for poly in row):
            raise ValueError("The supplied nilpotency index fails symbolic N**nu == 0")
        matrix = matrix_add(ident, self.nilpotent)
        if matrix_multiply(matrix, inverse) != ident or matrix_multiply(inverse, matrix) != ident:
            raise ValueError("Symbolic inverse verification failed")
        normal = self.normal_polynomial()
        if normal.degree > 3:
            raise ValueError("Reconstructed source exceeds degree three")
        return VerifiedCertificate(self, inverse, normal)

    def normal_polynomial(self) -> BoolPoly:
        r, m, n = self.controls, self.private, self.nvars
        variables = [BoolPoly.variable(n, i) for i in range(n)]
        controls = variables[:r]
        private_a = variables[r:r + m]
        private_b = variables[r + m:r + 2 * m]
        result = self.h.substitute(controls + private_b, target_nvars=n)
        for i in range(m):
            value = self.ell[i].substitute(controls, target_nvars=n) + private_b[i]
            for j in range(m):
                value = value + self.nilpotent[i][j].substitute(
                    controls, target_nvars=n) * private_b[j]
            result = result + private_a[i] * value
        return result


@dataclass(frozen=True)
class VerifiedCertificate:
    certificate: NormalFormCertificate
    inverse_matrix: PolyMatrix
    normal: BoolPoly

    def verify_public_source(self, source: BoolPoly, basis_rows: Sequence[int]) -> None:
        """Check source(M y) == normal(y), including every lower-degree term.

        `basis_rows` encodes x=M y.  A caller supplies this coordinate map;
        this method verifies it and does not discover it.
        """
        n = self.certificate.nvars
        if source.nvars != n or len(basis_rows) != n:
            raise ValueError("Public source and coordinate map have incorrect dimensions")
        gf2_inverse(basis_rows)
        transformed = source.substitute(linear_polynomials(basis_rows))
        if transformed != self.normal:
            raise ValueError("Supplied normal form does not reproduce the complete public source")

    def residual(self, u: int, v: int) -> "ResidualCompilation":
        r, m = self.certificate.controls, self.certificate.private
        if not (0 <= u < (1 << m) and 0 <= v < (1 << m)):
            raise ValueError("Private Fourier label is out of range")
        rhs = tuple(poly + (BoolPoly.one(r) if (u >> i) & 1 else BoolPoly.zero(r))
                    for i, poly in enumerate(self.certificate.ell))
        values = matrix_vector(self.inverse_matrix, rhs)
        controls = [BoolPoly.variable(r, i) for i in range(r)]
        residual = self.certificate.h.substitute(controls + list(values), target_nvars=r)
        for i, value in enumerate(values):
            if (v >> i) & 1:
                residual = residual + value
        return ResidualCompilation(u, v, values, residual, emit_phase_program(residual))

    def prepare_output_map(self, basis_rows: Sequence[int]) -> tuple[int, ...]:
        """Precompute M**-T once; application to each sample then costs O(n**2).

        Call verify_public_source first when this basis is for an external source.
        This method verifies only the matrix dimensions and invertibility.
        """
        if len(basis_rows) != self.certificate.nvars:
            raise ValueError("Coordinate map dimension mismatch")
        return gf2_transpose(gf2_inverse(basis_rows))


@dataclass(frozen=True)
class QuantumProgram:
    controls: int
    qubits: int
    gates: tuple[tuple[str, tuple[int, ...]], ...]
    omitted_global_sign: int

    @property
    def ancillas(self) -> int:
        return self.qubits - self.controls

    def qasm(self, measure: bool = True) -> str:
        lines = ["OPENQASM 2.0;", 'include "qelib1.inc";',
                 "// Exact residual output distribution for a supplied verified certificate.",
                 "// Ancillas start and finish in |0>. Only controls are measured."]
        if self.omitted_global_sign == -1:
            lines.append("// ANF constant 1 contributes global phase -1, omitted for terminal sampling.")
        if self.qubits:
            lines.append(f"qreg q[{self.qubits}];")
        if measure and self.controls:
            lines.append(f"creg out[{self.controls}];")
        for name, wires in self.gates:
            lines.append(f"{name} " + ",".join(f"q[{wire}]" for wire in wires) + ";")
        if measure:
            lines.extend(f"measure q[{i}] -> out[{i}];" for i in range(self.controls))
        if not self.controls:
            lines.append("// Empty quantum output; return w=0.")
        return "\n".join(lines) + "\n"

    def as_dict(self) -> dict:
        return {
            "controls": self.controls,
            "qubits": self.qubits,
            "clean_ancillas": self.ancillas,
            "gate_count": len(self.gates),
            "omitted_global_sign": self.omitted_global_sign,
        }


@dataclass(frozen=True)
class ResidualCompilation:
    u: int
    v: int
    private_b_values: tuple[BoolPoly, ...]
    polynomial: BoolPoly
    program: QuantumProgram


def emit_phase_program(polynomial: BoolPoly) -> QuantumProgram:
    """Emit H D_G H, with no truth-table synthesis or exponential gate lookup."""
    r = polynomial.nvars
    ancillary = max(polynomial.degree - 3, 0)
    gates: list[tuple[str, tuple[int, ...]]] = []

    def append(name: str, *wires: int) -> None:
        gates.append((name, tuple(wires)))

    def ccz(first: int, second: int, target: int) -> None:
        append("h", target)
        append("ccx", first, second, target)
        append("h", target)

    for wire in range(r):
        append("h", wire)
    for mask in sorted(polynomial.terms, key=lambda value: (value.bit_count(), value)):
        wires = [i for i in range(r) if (mask >> i) & 1]
        degree = len(wires)
        if degree == 0:
            continue
        if degree == 1:
            append("z", wires[0])
        elif degree == 2:
            append("cz", wires[0], wires[1])
        elif degree == 3:
            ccz(*wires)
        else:
            conjunctions = [(wires[0], wires[1], r)]
            for index in range(1, degree - 3):
                conjunctions.append((r + index - 1, wires[index + 1], r + index))
            for instruction in conjunctions:
                append("ccx", *instruction)
            ccz(r + degree - 4, wires[-2], wires[-1])
            for instruction in reversed(conjunctions):
                append("ccx", *instruction)
    for wire in range(r):
        append("h", wire)
    return QuantumProgram(r, r + ancillary, tuple(gates),
                          -1 if 0 in polynomial.terms else 1)


def fwht(values: Sequence[int]) -> list[int]:
    """Exact integer Walsh transform; exponential and used only for validation."""
    size = len(values)
    if size == 0 or size & (size - 1):
        raise ValueError("Walsh input length must be a positive power of two")
    output = list(values)
    stride = 1
    while stride < size:
        for start in range(0, size, 2 * stride):
            for j in range(start, start + stride):
                first, second = output[j], output[j + stride]
                output[j], output[j + stride] = first + second, first - second
        stride *= 2
    return output


def walsh_spectrum(polynomial: BoolPoly) -> list[int]:
    return fwht([1 - 2 * polynomial.evaluate(value)
                 for value in range(1 << polynomial.nvars)])


def simulate_program(program: QuantumProgram):
    """Small NumPy statevector reference, not the quantum algorithm's runtime."""
    import numpy as np

    state = np.zeros(1 << program.qubits, dtype=np.complex128)
    state[0] = 1
    for name, wires in program.gates:
        if name == "h":
            bit = 1 << wires[0]
            for index in range(state.size):
                if not index & bit:
                    first, second = state[index], state[index | bit]
                    state[index] = (first + second) / np.sqrt(2)
                    state[index | bit] = (first - second) / np.sqrt(2)
        elif name == "z":
            bit = 1 << wires[0]
            for index in range(state.size):
                if index & bit:
                    state[index] = -state[index]
        elif name == "cz":
            mask = (1 << wires[0]) | (1 << wires[1])
            for index in range(state.size):
                if index & mask == mask:
                    state[index] = -state[index]
        elif name == "ccx":
            control_mask = (1 << wires[0]) | (1 << wires[1])
            target = 1 << wires[2]
            for index in range(state.size):
                if index & control_mask == control_mask and not index & target:
                    state[index], state[index | target] = state[index | target], state[index]
        else:
            raise ValueError(f"Unsupported reference gate: {name}")
    return state


def statevector_runner(rng: random.Random) -> Callable[[QuantumProgram], int]:
    """Return a floating-point emulator for the hardware callback interface."""
    def run(program: QuantumProgram) -> int:
        state = simulate_program(program)
        if program.ancillas and float(sum(abs(state[1 << program.controls:]) ** 2)) > 1e-10:
            raise ValueError("An ancilla was not returned to zero")
        probabilities = abs(state[:1 << program.controls]) ** 2
        total = float(sum(probabilities))
        ticket = rng.random() * total
        cumulative = 0.0
        for value, probability in enumerate(probabilities):
            cumulative += float(probability)
            if ticket < cumulative:
                return value
        return len(probabilities) - 1
    return run


def hybrid_sample(
    verified: VerifiedCertificate,
    quantum_runner: Callable[[QuantumProgram], int],
    rng: random.Random,
    basis_rows: Sequence[int] | None = None,
    *,
    output_map_rows: Sequence[int] | None = None,
) -> int:
    """One terminal sample; the callback must execute the emitted Born law.

    For an external source, first call verify_public_source.  To amortize mapping
    preparation, call verified.prepare_output_map(basis_rows) once and pass its
    result as output_map_rows.  That path applies M**-T in O(n**2) per sample.
    The basis_rows convenience path computes an O(n**3) inverse on each call.
    These arguments are mutually exclusive; neither discovers a coordinate map.
    """
    r, m = verified.certificate.controls, verified.certificate.private
    if basis_rows is not None and output_map_rows is not None:
        raise ValueError("Pass either basis_rows or a cached output_map_rows, not both")
    if basis_rows is not None:
        output_map_rows = verified.prepare_output_map(basis_rows)
    if output_map_rows is not None:
        n = verified.certificate.nvars
        if len(output_map_rows) != n or any(row < 0 or row >= (1 << n)
                                             for row in output_map_rows):
            raise ValueError("Cached output map has incorrect dimensions")
    u, v = rng.getrandbits(m), rng.getrandbits(m)
    compilation = verified.residual(u, v)
    w = quantum_runner(compilation.program)
    if not isinstance(w, int) or not 0 <= w < (1 << r):
        raise ValueError("Quantum callback returned an invalid control sample")
    output = w | (u << r) | (v << (r + m))
    if output_map_rows is not None:
        output = gf2_matvec(output_map_rows, output)
    return output


def cubic_demo_certificate() -> NormalFormCertificate:
    """Nine-variable cubic source with a genuine three-control cubic residual."""
    r, m = 3, 3
    variables = [BoolPoly.variable(r, i) for i in range(r)]
    zero = BoolPoly.zero(r)
    nilpotent = (
        (zero, variables[0], zero),
        (zero, zero, variables[1]),
        (zero, zero, zero),
    )
    return NormalFormCertificate(r, m, BoolPoly.zero(r + m),
                                 (zero, zero, variables[2]), nilpotent, 3)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qasm", action="store_true", help="Print the demo residual OpenQASM 2")
    parser.add_argument("--shots", type=int, default=0,
                        help="Classically emulate this many small demo samples")
    parser.add_argument("--seed", type=int, default=20261210)
    args = parser.parse_args()
    if args.shots < 0:
        parser.error("--shots must be nonnegative")
    verified = cubic_demo_certificate().validate()
    compilation = verified.residual(u=0, v=1)
    if args.qasm:
        print(compilation.program.qasm(), end="")
    else:
        output = {
            "scope": "supplied-certificate terminal sampling; no hardware benchmark",
            "original_variables": verified.certificate.nvars,
            "residual": compilation.polynomial.as_dict(),
            "program": compilation.program.as_dict(),
        }
        if args.shots:
            rng = random.Random(args.seed)
            runner = statevector_runner(rng)
            output["floating_point_emulated_samples"] = [
                hybrid_sample(verified, runner, rng) for _ in range(args.shots)]
        print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
