"""Operator-lowering checks against PennyLane's independent gate matrices."""
import unittest
from itertools import product

import numpy as np
import pennylane as qml
from pennylane.exceptions import DeviceError

from pennylane_unified.operations import lower_operations
from unified_qsim import UnifiedSimulator


def reverse_bits(value, count):
    result = 0
    for _ in range(count):
        result = (result << 1) | (value & 1)
        value >>= 1
    return result


class OperationLoweringTests(unittest.TestCase):
    def assert_unitary_matches(self, operations, wire_order):
        operations = tuple(operations)
        gates, initial = lower_operations(operations, wire_order)
        self.assertEqual(initial, 0)
        n = len(wire_order)
        expected = np.eye(1 << n, dtype=complex)
        for operation in operations:
            expected = qml.matrix(operation, wire_order=wire_order) @ expected
        actual = np.empty_like(expected)
        for column in range(1 << n):
            simulator = UnifiedSimulator(n, gates, input_state=reverse_bits(column, n))
            for row in range(1 << n):
                actual[row, column] = complex(simulator.amplitude(reverse_bits(row, n)))
        # Global phase is observable at this interface and is not normalized away.
        np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-12)
        return gates

    def test_fixed_native_classes_and_labelled_wires(self):
        factories = [
            lambda: qml.Hadamard("q"), lambda: qml.PauliX("q"),
            lambda: qml.PauliY("q"), lambda: qml.PauliZ("q"),
            lambda: qml.S("q"), lambda: qml.T("q"), lambda: qml.SX("q"),
            lambda: qml.Identity(wires=["q", 19]),
            lambda: qml.CNOT(wires=[19, "q"]),
            lambda: qml.CZ(wires=["q", 19]),
            lambda: qml.SWAP(wires=[19, "q"]),
        ]
        for factory in factories:
            operation = factory()
            with self.subTest(operation=operation):
                self.assert_unitary_matches([operation], ["q", 19])
                self.assert_unitary_matches([qml.adjoint(operation, lazy=True)], ["q", 19])
        for operation in (qml.Toffoli(["c", 19, "q"]), qml.CCZ(["q", "c", 19])):
            self.assert_unitary_matches([operation], [19, "q", "c"])

    def test_nested_adjoint_and_global_phase(self):
        operation = qml.adjoint(qml.adjoint(qml.T("q"), lazy=True), lazy=True)
        gates = self.assert_unitary_matches([operation], ["q"])
        self.assertEqual(gates, (("T", 0),))
        operations = [qml.Y("q"), qml.X("q"), qml.Hadamard("q"),
                      qml.adjoint(qml.S("q")), qml.T("q")]
        self.assert_unitary_matches(operations, ["q"])

    def test_controlled_z_all_polarities(self):
        for controls in (("a",), ("a", "b"), ("a", "b", "c")):
            wires = ("target",) + tuple(reversed(controls))
            for values in product((False, True), repeat=len(controls)):
                with self.subTest(controls=controls, values=values):
                    operation = qml.ctrl(qml.Z("target"), control=controls,
                                         control_values=values)
                    self.assert_unitary_matches([operation], wires)

    def test_nested_controlled_and_adjoint_z(self):
        inner = qml.ops.op_math.Controlled(qml.adjoint(qml.Z("t")),
                                          control_wires=["b"], control_values=[False])
        outer = qml.ops.op_math.Controlled(inner, control_wires=["a"],
                                          control_values=[True])
        self.assert_unitary_matches([qml.adjoint(outer, lazy=True)], ["b", "t", "a"])

    def test_multicontrolled_x_and_negative_controls(self):
        for values in ((True, True, True), (False, True, False)):
            operation = qml.MultiControlledX(wires=["a", "b", "c", "t"],
                                            control_values=values)
            gates = self.assert_unitary_matches([operation], ["t", "a", "c", "b"])
            self.assertTrue(any(gate[0] == "MCZ" for gate in gates))
        self.assert_unitary_matches([qml.ctrl(qml.X("t"), control=["a", "b"],
                                              control_values=[False, True])],
                                    ["t", "a", "b"])

    def test_basis_state_subset_and_integer_preparation(self):
        wires = ("left", 17, "right", "unused")
        for state in ([1, 0], [0, 1], 2):
            operation = qml.BasisState(state, wires=["right", "left"])
            following = [qml.Hadamard(17), qml.CNOT(["right", 17]), qml.T("left")]
            gates, initial = lower_operations([operation, *following], wires)
            expected = operation.state_vector(wire_order=wires).reshape(-1).astype(complex)
            for gate in following:
                expected = qml.matrix(gate, wire_order=wires) @ expected
            simulator = UnifiedSimulator(len(wires), gates, input_state=initial)
            actual = [complex(simulator.amplitude(reverse_bits(row, len(wires))))
                      for row in range(1 << len(wires))]
            np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-12)
        gates, state = lower_operations([qml.BasisState([1, 0], wires=[17, "right"])], wires)
        self.assertEqual((gates, state), ((), 2))

    def test_empty_input_and_identity(self):
        self.assertEqual(lower_operations([], []), ((), 0))
        self.assertEqual(lower_operations([qml.Identity("q")], ["q"]), ((), 0))

    def test_strict_preparation_position(self):
        preparations = [
            [qml.X(0), qml.BasisState([1], wires=[0])],
            [qml.Identity(0), qml.BasisState([1], wires=[0])],
            [qml.BasisState([0], wires=[0]), qml.BasisState([1], wires=[0])],
            [qml.adjoint(qml.BasisState([1], wires=[0]), lazy=True)],
        ]
        for operations in preparations:
            with self.assertRaises(DeviceError):
                lower_operations(operations, [0])

    def test_unsupported_parameters_and_templates_are_not_decomposed(self):
        operations = [qml.RX(0, 0), qml.RX(np.pi / 2, 0), qml.RZ(np.pi / 4, 0),
                      qml.PhaseShift(np.pi / 4, 0), qml.GlobalPhase(np.pi / 4),
                      qml.QubitUnitary(np.eye(2), wires=0), qml.StatePrep([1, 0], wires=0),
                      qml.ctrl(qml.T(0), control=1),
                      qml.adjoint(qml.RX(0.23, 0), lazy=True)]
        for operation in operations:
            with self.subTest(kind=type(operation).__name__), self.assertRaises(DeviceError):
                lower_operations([operation], [0, 1])

    def test_name_spoofing_and_subclasses_are_rejected(self):
        class SpoofedX(qml.operation.Operation):
            num_wires = 1
            num_params = 0
            @property
            def name(self):
                return "PauliX"
            @staticmethod
            def compute_decomposition(*args, **kwargs):
                raise AssertionError("unsupported decomposition must never be called")

        class SubclassX(qml.PauliX):
            @staticmethod
            def compute_matrix():
                return np.eye(2)

        class SubclassAdjoint(qml.ops.op_math.Adjoint):
            pass

        for operation in (SpoofedX(0), SubclassX(0),
                          qml.adjoint(SubclassX(0), lazy=True),
                          SubclassAdjoint(qml.X(0)),
                          qml.ops.op_math.Controlled(SubclassX(0), control_wires=[1])):
            with self.subTest(kind=type(operation).__name__), self.assertRaises(DeviceError):
                lower_operations([operation], [0, 1])

    def test_invalid_wire_orders(self):
        for operation, wires in ((qml.X("missing"), [0]), (qml.X(0), [0, 0]),
                                 (qml.X(0), [[0]])):
            with self.assertRaises(DeviceError):
                lower_operations([operation], wires)


if __name__ == "__main__":
    unittest.main(verbosity=2)
