"""PennyLane measurement boundary for the exact unified simulator.

``measure_tape(sim, tape, wire_order, rng)`` evaluates one QuantumScript.
The simulator's wire ``q`` corresponds to ``wire_order[q]``.  PennyLane's
first requested wire is the most significant output bit, unlike the exact
core's integer outcome convention.  This module performs that conversion.

Analytic expectations and variances remain in Q(sqrt(2)) until conversion
to NumPy.  Finite shots draw only public outcomes, using exact conditional
probabilities.  Measurements compatible in a common product-Pauli basis
share those draws, including computational-basis samples/counts/probabilities
and Z expectations.  Noncommuting product-basis groups receive separate draws.

X/Y readout rotations extend a copy of the compiled path-sum IR; they reuse
the original contraction engine, rules, cache and cumulative budgets.  No
circuit recompilation or second simulation backend is used.

Supported observables are Identity, Pauli X/Y/Z, their products on disjoint
wires, and computational-basis Projector.  Observable ``probs``, statevector
projectors, sums/scaled observables, density matrices, mid-circuit measurement
values and other unsupported measurements raise explicitly.  State output is
analytic only.  This boundary does not provide derivatives.
"""

from __future__ import annotations

from collections import Counter
from copy import copy
from dataclasses import dataclass
from fractions import Fraction
from random import Random

import numpy as np
import pennylane as qml
from pennylane.measurements import (
    CountsMP, ExpectationMP, ProbabilityMP, SampleMP, StateMP, VarianceMP,
)

from unified_qsim.contraction import BudgetExceeded, boolean_phase
from unified_qsim.ir import Affine, PathSum, add_to
from unified_qsim.values import ExactReal, exact_bernoulli


@dataclass(frozen=True)
class _Request:
    measurement: object
    kind: str
    wires: tuple[int, ...]
    word: tuple[tuple[int, str], ...] = ()
    projector: tuple[tuple[int, int], ...] | None = None

    @property
    def has_observable(self):
        return self.measurement.obs is not None

    def basis(self):
        if self.projector is not None:
            return {wire: "Z" for wire, _ in self.projector}
        if self.has_observable:
            return dict(self.word)
        return {wire: "Z" for wire in self.wires}


_MEASUREMENTS = {
    ProbabilityMP: "probs", StateMP: "state", ExpectationMP: "expval",
    VarianceMP: "var", SampleMP: "sample", CountsMP: "counts",
}


def _wire_indices(wires, mapping):
    try:
        result = tuple(mapping[w] for w in wires)
    except (KeyError, TypeError) as exc:
        raise ValueError("measurement uses a wire outside the device wire order") from exc
    if len(set(result)) != len(result):
        raise ValueError("measurement wires must be distinct")
    return result


def _observable(observable, mapping):
    """Validate the declared small observable family without dense matrices."""
    if type(observable) is qml.ops.qubit.BasisStateProjector:
        wires = _wire_indices(observable.wires, mapping)
        bits = np.asarray(observable.data[0])
        if bits.ndim != 1 or len(bits) != len(wires) or not np.all((bits == 0) | (bits == 1)):
            raise ValueError("Projector must specify one computational-basis bit per wire")
        return (), tuple((wire, int(bit)) for wire, bit in zip(wires, bits))

    axes, seen = {}, set()

    def visit(op):
        if type(op) is qml.ops.op_math.Prod:
            for operand in op.operands:
                visit(operand)
            return
        if type(op) not in (qml.Identity, qml.PauliX, qml.PauliY, qml.PauliZ):
            raise NotImplementedError(
                "supported observables are Identity, Pauli X/Y/Z, disjoint Pauli products, "
                "and computational-basis Projector"
            )
        wires = _wire_indices(op.wires, mapping)
        if seen.intersection(wires):
            raise NotImplementedError("Pauli product factors must use disjoint wires")
        seen.update(wires)
        if type(op) is qml.Identity:
            return
        if len(wires) != 1:
            raise ValueError("a Pauli factor must have one wire")
        axis = "X" if type(op) is qml.PauliX else "Y" if type(op) is qml.PauliY else "Z"
        axes[wires[0]] = axis

    visit(observable)
    return tuple(sorted(axes.items())), None


def _request(measurement, mapping, all_wires, analytic):
    kind = _MEASUREMENTS.get(type(measurement))
    if kind is None:
        raise NotImplementedError(f"unsupported measurement {type(measurement).__name__}")
    if getattr(measurement, "mv", None) is not None:
        raise NotImplementedError("mid-circuit measurement values are not supported")
    if getattr(measurement, "_eigvals", None) is not None:
        raise NotImplementedError("custom measurement eigenvalue arrays are not supported")
    if kind == "state":
        if not analytic:
            raise ValueError("state() requires analytic shots=None")
        if measurement.wires and tuple(measurement.wires) != tuple(mapping):
            raise NotImplementedError("state() returns the full state in device wire order")
        return _Request(measurement, kind, all_wires)
    if analytic and kind in ("sample", "counts"):
        raise ValueError(f"{kind}() requires finite shots")
    if kind == "probs" and measurement.obs is not None:
        raise NotImplementedError("probs(op=...) is not supported; use computational-basis wires")
    if measurement.obs is None:
        if kind in ("expval", "var"):
            raise NotImplementedError("expectation and variance require a supported observable")
        wires = (_wire_indices(measurement.wires, mapping)
                 if measurement.wires else all_wires)
        return _Request(measurement, kind, wires)
    wires = _wire_indices(measurement.obs.wires, mapping)
    word, projector = _observable(measurement.obs, mapping)
    return _Request(measurement, kind, wires, word, projector)


def _output_bound(sim, wires):
    entries = 1 << len(wires)
    if entries > sim.config.max_output_entries:
        raise BudgetExceeded("requested PennyLane output exceeds max_output_entries")
    return entries


def _internal_outcome(index, wires):
    count = len(wires)
    return sum(((index >> (count - 1 - j)) & 1) << wire for j, wire in enumerate(wires))


def _basis_simulator(sim, basis, cache):
    """Append exact readout rotations while sharing the common contractor."""
    key = tuple(sorted((wire, axis) for wire, axis in basis.items() if axis != "Z"))
    if not key:
        return sim
    if key in cache:
        return cache[key]
    rotated = copy(sim)
    # The added readout rotation changes both IQP preparation certificates.
    rotated.weight_iqp = None
    rotated.colour_iqp = None
    rotated.colour_events = None
    old = sim.ir
    rotated.ir = PathSum(old.n, old.variables, dict(old.phase), list(old.wires),
                         old.sqrt2_exponent, dict(old.metadata))
    gates = list(sim.gates)
    for wire, axis in key:
        form = rotated.ir.wires[wire]
        if axis == "Y":
            add_to(rotated.ir.phase,
                   boolean_phase(form.mask, form.bit, -2, max_terms=sim.config.max_terms),
                   max_terms=sim.config.max_terms)
            gates.append(("SDG", wire))
        elif axis != "X":
            raise ValueError("unsupported measurement basis")
        if rotated.ir.variables >= sim.config.max_path_variables:
            raise BudgetExceeded("measurement rotation exceeds path-variable budget")
        mask = 1 << rotated.ir.variables
        rotated.ir.variables += 1
        add_to(rotated.ir.phase, {term | mask: 4 for term in form.anf()},
               max_terms=sim.config.max_terms)
        rotated.ir.wires[wire] = Affine(mask)
        rotated.ir.sqrt2_exponent += 1
        gates.append(("H", wire))
    rotated.gates = tuple(gates)
    rotated._amplitudes = {}
    rotated._events = {(): ExactReal(1)}
    # copy(sim) intentionally retains its engine, structural rules, algebra
    # recognizer and query-statistics dictionary. Only outcome caches differ.
    rotated.ir.metadata["measurement_basis"] = list(key)
    sim._query_stats["measurement_basis_variants"] = sim._query_stats.get("measurement_basis_variants", 0) + 1
    cache[key] = rotated
    return rotated


def _analytic(sim, request, basis_cache):
    kind = request.kind
    if kind == "state":
        entries = _output_bound(sim, request.wires)
        return np.asarray([complex(sim.amplitude(_internal_outcome(i, request.wires)))
                           for i in range(entries)], dtype=np.complex128)
    if kind == "probs":
        entries = _output_bound(sim, request.wires)
        count = len(request.wires)
        return np.asarray([
            float(sim.event_probability({wire: (i >> (count - 1 - j)) & 1
                                         for j, wire in enumerate(request.wires)}))
            for i in range(entries)
        ], dtype=np.float64)
    if request.projector is not None:
        mean = sim.event_probability(dict(request.projector))
        second = mean
    else:
        rotated = _basis_simulator(sim, request.basis(), basis_cache)
        mean = rotated.z_expectation(tuple(w for w, _ in request.word))
        second = ExactReal(1)
    result = mean if kind == "expval" else second - mean * mean
    return np.asarray(float(result), dtype=np.float64)


def _public_samples(sim, wires, shots, rng):
    """Sample only requested public wires; unrequested outputs stay summed."""
    samples = np.empty((shots, len(wires)), dtype=np.int8)
    for shot in range(shots):
        event, parent = {}, ExactReal(1)
        for column, wire in enumerate(wires):
            event[wire] = 0
            p0 = sim.event_probability(event)
            if parent <= 0 or p0 < 0 or p0 > parent:
                raise ArithmeticError("invalid exact public conditional probability")
            bit = 0 if exact_bernoulli(p0 / parent, rng) else 1
            samples[shot, column] = bit
            event[wire] = bit
            parent = p0 if bit == 0 else parent - p0
    sim._query_stats["shots"] += shots
    return samples


def _observable_samples(request, samples, columns):
    shots = len(samples)
    values = np.ones(shots, dtype=np.int64)
    if request.projector is not None:
        for wire, bit in request.projector:
            values *= samples[:, columns[wire]] == bit
    else:
        for wire, _ in request.word:
            values *= 1 - 2 * samples[:, columns[wire]]
    return values


def _finite(sim, request, samples, columns):
    kind, shots = request.kind, len(samples)
    if request.has_observable:
        values = _observable_samples(request, samples, columns)
        if kind == "sample":
            return np.asarray(values, dtype=request.measurement.numeric_type)
        if kind == "counts":
            counts = Counter(float(x) for x in values)
            if request.measurement.all_outcomes:
                outcomes = ((0.0, 1.0) if request.projector else
                            (-1.0, 1.0) if request.word else (1.0,))
                for value in outcomes:
                    counts.setdefault(value, 0)
            return dict(sorted(counts.items()))
        mean = Fraction(int(np.sum(values)), shots)
        if kind == "expval":
            return np.asarray(float(mean), dtype=np.float64)
        second = Fraction(int(np.sum(values * values)), shots)
        return np.asarray(float(second - mean * mean), dtype=np.float64)
    selected = samples[:, [columns[w] for w in request.wires]]
    if kind == "sample":
        return np.asarray(selected, dtype=request.measurement.numeric_type)
    if kind == "counts":
        counts = Counter("".join(str(int(x)) for x in row) for row in selected)
        if request.measurement.all_outcomes:
            entries = _output_bound(sim, request.wires)
            width = len(request.wires)
            for value in range(entries):
                counts.setdefault(format(value, f"0{width}b") if width else "", 0)
        return dict(sorted(counts.items()))
    entries = _output_bound(sim, request.wires)
    indices = np.zeros(shots, dtype=np.int64)
    for column in range(selected.shape[1]):
        indices = (indices << 1) | selected[:, column]
    return np.bincount(indices, minlength=entries).astype(np.float64) / shots


def measure_tape(sim, tape, wire_order, rng):
    """Return PennyLane-compatible measurements for one compiled tape.

    ``rng`` must be ``random.Random`` (or a subclass).  Finite-shot groups
    consume that shared RNG in deterministic measurement order.  Shot vectors
    return one result per partition/copy; a single measurement is unwrapped,
    while multiple measurements form a tuple within each partition.
    """
    if not isinstance(rng, Random):
        raise TypeError("measurement rng must be random.Random")
    wire_order = tuple(wire_order)
    if len(wire_order) != sim.n or len(set(wire_order)) != len(wire_order):
        raise ValueError("wire_order must contain each simulator wire exactly once")
    mapping = {wire: i for i, wire in enumerate(wire_order)}
    if any(getattr(op, "name", "") == "MidMeasureMP"
           or getattr(op, "name", "").startswith("Conditional(") for op in tape.operations):
        raise NotImplementedError("mid-circuit measurements and classical conditions are unsupported")
    analytic = tape.shots.total_shots is None
    requests = [_request(m, mapping, tuple(range(sim.n)), analytic)
                for m in tape.measurements]
    for request in requests:
        if (request.kind in ("state", "probs") or
                (request.kind == "counts" and not request.has_observable
                 and request.measurement.all_outcomes)):
            _output_bound(sim, request.wires)

    def pack(results):
        return results[0] if len(results) == 1 else tuple(results)

    basis_cache = {}
    if analytic:
        return pack([_analytic(sim, request, basis_cache) for request in requests])

    groups, assignments = [], []
    for request in requests:
        basis = request.basis()
        for index, group in enumerate(groups):
            if all(w not in group["basis"] or group["basis"][w] == axis
                   for w, axis in basis.items()):
                group["basis"].update(basis)
                assignments.append(index)
                break
        else:
            assignments.append(len(groups))
            groups.append({"basis": dict(basis)})
    for group in groups:
        wires = tuple(sorted(group["basis"]))
        group["columns"] = {wire: i for i, wire in enumerate(wires)}
        rotated = _basis_simulator(sim, group["basis"], basis_cache)
        group["samples"] = _public_samples(rotated, wires, tape.shots.total_shots, rng)

    partitions, offset = [], 0
    for entry in tape.shots.shot_vector:
        for _ in range(entry.copies):
            end = offset + entry.shots
            result = [_finite(sim, request, groups[group]["samples"][offset:end],
                              groups[group]["columns"])
                      for request, group in zip(requests, assignments)]
            partitions.append(pack(result))
            offset = end
    return tuple(partitions) if tape.shots.has_partitioned_shots else partitions[0]

