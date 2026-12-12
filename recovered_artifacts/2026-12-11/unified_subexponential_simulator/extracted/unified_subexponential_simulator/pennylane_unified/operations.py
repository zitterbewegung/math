"""Strict exact lowering of PennyLane operators to the unified phase engine.

PennyLane's first wire in ``wire_order`` maps to engine bit zero.  This is an
internal mapping, not PennyLane's statevector indexing convention; device
result conversion must perform the corresponding bit-order conversion.

Only known operator classes and explicitly justified identities are accepted.
No name-based dispatch, numerical angle rounding, matrix fitting, or arbitrary
operator decomposition is used.  In particular, unsupported rotations remain
unsupported even when a particular parameter happens to be near a fixed gate.
"""
from __future__ import annotations

from collections.abc import Iterable

import pennylane as qml
from pennylane.exceptions import DeviceError
from pennylane.ops.op_math.adjoint import Adjoint, AdjointOperation
from pennylane.ops.op_math.controlled import Controlled, ControlledOp


_ADJOINT_TYPES = frozenset({Adjoint, AdjointOperation})
_CONTROLLED_TYPES = frozenset({
    Controlled, ControlledOp, qml.CNOT, qml.CZ, qml.Toffoli, qml.CCZ,
    qml.MultiControlledX,
})
_FIXED_GATES = {
    qml.Hadamard: "H", qml.PauliX: "X", qml.PauliY: "Y", qml.PauliZ: "Z",
    qml.S: "S", qml.T: "T", qml.CNOT: "CNOT", qml.CZ: "CZ",
    qml.Toffoli: "CCX", qml.CCZ: "CCZ", qml.SWAP: "SWAP",
}
_INVERSE_GATE = {"S": "SDG", "SDG": "S", "T": "TDG", "TDG": "T"}


def _failure(operation, reason):
    cls = type(operation)
    return DeviceError(f"unified.exact cannot lower {cls.__module__}.{cls.__name__}: {reason}")


def _mapped_wires(operation, mapping):
    wires = tuple(operation.wires)
    try:
        if len(set(wires)) != len(wires):
            raise _failure(operation, "operation wires must be distinct")
        return tuple(mapping[wire] for wire in wires)
    except KeyError as error:
        raise _failure(operation, f"wire {error.args[0]!r} is absent from device wire_order") from error
    except TypeError as error:
        raise _failure(operation, "operation wires must be hashable") from error


def _unwrap_adjoint(operation, inverse=False):
    seen = set()
    while type(operation) in _ADJOINT_TYPES:
        if id(operation) in seen:
            raise _failure(operation, "cyclic adjoint expression")
        seen.add(id(operation))
        try:
            base = operation.base
        except (AttributeError, KeyError) as error:
            raise _failure(operation, "malformed adjoint wrapper without a base operator") from error
        operation, inverse = base, not inverse
    return operation, inverse


def _invert(gates):
    return tuple((_INVERSE_GATE.get(gate[0], gate[0]), *gate[1:])
                 for gate in reversed(gates))


def _positive_controlled_pauli(name, controls, target):
    wires = tuple(controls) + (target,)
    if name == "Z":
        gate = {1: "Z", 2: "CZ", 3: "CCZ"}.get(len(wires), "MCZ")
        return ((gate, *wires),)
    if not controls:
        return (("X", target),)
    if len(controls) == 1:
        return (("CNOT", *wires),)
    if len(controls) == 2:
        return (("CCX", *wires),)
    # H_target C^k(Z) H_target = C^k(X), including every input phase.
    return (("H", target), ("MCZ", *wires), ("H", target))


def _controlled_pauli(operation, mapping, inverse):
    """Flatten exact controlled X/Z wrappers, preserving control polarity."""
    controls, values = [], []
    seen = set()
    original = operation
    while True:
        operation, inverse = _unwrap_adjoint(operation, inverse)
        if type(operation) not in _CONTROLLED_TYPES:
            break
        if id(operation) in seen:
            raise _failure(original, "cyclic controlled expression")
        seen.add(id(operation))
        _mapped_wires(operation, mapping)
        control_wires = tuple(operation.control_wires)
        control_values = tuple(operation.control_values)
        if len(control_values) != len(control_wires):
            raise _failure(original, "control values must match the control wires")
        controls.extend(control_wires)
        values.extend(bool(value) for value in control_values)
        operation = operation.base

    wires = _mapped_wires(operation, mapping)
    if type(operation) is qml.Identity:
        if operation.data:
            raise _failure(operation, "Identity must have no parameters")
        return ()
    if type(operation) not in {qml.PauliX, qml.PauliZ} or len(wires) != 1:
        raise _failure(original, "only controlled PauliX and PauliZ have exact lowering rules")
    if operation.data:
        raise _failure(operation, "fixed Pauli gates must have no parameters")
    try:
        if len(set(controls)) != len(controls) or set(controls) & set(operation.wires):
            raise _failure(original, "controlled factors must have disjoint distinct wires")
        mapped_controls = tuple(mapping[wire] for wire in controls)
    except KeyError as error:
        raise _failure(original, f"unknown control wire {error.args[0]!r}") from error
    name = "X" if type(operation) is qml.PauliX else "Z"
    flips = tuple(("X", wire) for wire, value in zip(mapped_controls, values) if not value)
    middle = _positive_controlled_pauli(name, mapped_controls, wires[0])
    result = flips + middle + tuple(reversed(flips))
    # Controlled X and Z are Hermitian. Keeping this explicit also ensures the
    # emitted chronological sequence obeys the general adjoint contract.
    return _invert(result) if inverse else result


def _lower_unitary(operation, mapping):
    original = operation
    operation, inverse = _unwrap_adjoint(operation)
    kind = type(operation)
    if kind in _FIXED_GATES:
        wires = _mapped_wires(operation, mapping)
        if operation.data:
            raise _failure(operation, "fixed gates must have no parameters")
        gates = ((_FIXED_GATES[kind], *wires),)
    elif kind is qml.Identity:
        _mapped_wires(operation, mapping)
        if operation.data:
            raise _failure(operation, "Identity must have no parameters")
        gates = ()
    elif kind is qml.SX:
        wires = _mapped_wires(operation, mapping)
        if operation.data or len(wires) != 1:
            raise _failure(operation, "SX must be a fixed one-wire operation")
        # PennyLane's SX is exactly H S H, with no omitted global phase.
        gates = (("H", wires[0]), ("S", wires[0]), ("H", wires[0]))
    elif kind in _CONTROLLED_TYPES:
        return _controlled_pauli(operation, mapping, inverse)
    else:
        raise _failure(original, "unsupported exact operator class; no automatic decomposition is used")
    return _invert(gates) if inverse else tuple(gates)


def _basis_input(operation, mapping):
    wires = _mapped_wires(operation, mapping)
    if len(operation.data) != 1:
        raise _failure(operation, "BasisState needs one binary state vector")
    state = operation.data[0]
    try:
        if qml.math.is_abstract(state):
            raise _failure(operation, "BasisState must be concrete, not traced")
        values = qml.math.toarray(state)
        if values.shape != (len(wires),):
            raise _failure(operation, "BasisState must have one bit per listed wire")
        bits = values.tolist()
        if any(bit not in (0, 1) for bit in bits):
            raise _failure(operation, "BasisState values must be exactly zero or one")
    except DeviceError:
        raise
    except (TypeError, ValueError, AttributeError) as error:
        raise _failure(operation, "BasisState must be a concrete binary vector") from error
    return sum(int(bit) << wire for bit, wire in zip(bits, wires))


def lower_operations(operations: Iterable, wire_order) -> tuple[tuple[tuple, ...], int]:
    """Return ``(engine_gates, input_state)`` for an exact supported tape.

    ``wire_order[0]`` maps to the engine's least significant bit. BasisState
    may initialize any subset of those wires, but it must be the first
    operation and appear at most once. Every unspecified wire starts at zero.

    Supported classes are the fixed native Clifford+T operations, SX, exact
    adjoints (including nested wrappers), and controlled X/Z operations of
    arbitrary arity. Negative controls use exact X conjugation. Parameters,
    names, or decompositions of an unknown class never establish support.
    """
    try:
        wires = tuple(wire_order)
        if len(set(wires)) != len(wires):
            raise DeviceError("unified.exact wire_order must contain distinct wires")
        mapping = {wire: position for position, wire in enumerate(wires)}
        operations = tuple(operations)
    except TypeError as error:
        raise DeviceError("unified.exact requires iterable operations and distinct hashable wires") from error
    gates, initial = [], 0
    for index, operation in enumerate(operations):
        if type(operation) is qml.BasisState:
            if index != 0:
                raise _failure(operation, "BasisState is supported only as the first operation")
            initial = _basis_input(operation, mapping)
        else:
            gates.extend(_lower_unitary(operation, mapping))
    return tuple(gates), initial


__all__ = ["lower_operations"]
