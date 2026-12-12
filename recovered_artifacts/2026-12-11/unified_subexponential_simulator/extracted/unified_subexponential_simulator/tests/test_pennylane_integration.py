"""Independent public-PennyLane integration tests.

The comparison device is PennyLane's ``default.qubit`` matrix simulator.  It
does not use this project's compiler, arithmetic, contractions or certificates.
Native amplitude comparisons preserve global phase and explicitly translate
PennyLane's ordered-wire indexing to the native little-endian bit convention.

Run from the project root with::

    python -m unittest discover -s tests -p test_pennylane_integration.py -v
"""
from fractions import Fraction
from random import Random
import unittest
from unittest.mock import patch

import numpy as np
import pennylane as qml
from pennylane.exceptions import DeviceError, QuantumFunctionError, WireError

from pennylane_unified import UnifiedDevice
from unified_qsim import BudgetExceeded, SimulatorConfig, UnifiedSimulator
from unified_qsim.vendor.loader import load_module


def queue_gates(gates, labels):
    """Build PennyLane operations directly, independently of plugin lowering."""
    constructors = {
        "H": qml.Hadamard, "X": qml.PauliX, "Y": qml.PauliY,
        "Z": qml.PauliZ, "S": qml.S, "T": qml.T,
        "CNOT": qml.CNOT, "CX": qml.CNOT, "CZ": qml.CZ,
        "CCZ": qml.CCZ, "CCX": qml.Toffoli, "SWAP": qml.SWAP,
    }
    for name, *wires in gates:
        mapped = [labels[wire] for wire in wires]
        if name in ("SDG", "TDG"):
            qml.adjoint(qml.S if name == "SDG" else qml.T)(wires=mapped)
        elif name == "MCZ":
            qml.ctrl(qml.Z, control=mapped[:-1])(wires=mapped[-1])
        else:
            constructors[name](wires=mapped)


def hidden_coherent_fixture():
    """Scrambled five-wire window with entangled complex-valued boundaries."""
    algebra = load_module("algebra")
    hidden = load_module("hidden")
    n, polynomial = load_module("shared").family(1)
    polynomial = hidden.transform(polynomial, hidden.random_basis(n, Random(948)))
    diagonal = [({1: "Z", 2: "CZ", 3: "CCZ"}[term.bit_count()], *algebra.bits(term))
                for term in sorted(polynomial) if term]
    hadamards = [("H", wire) for wire in range(n)]
    gates = [("H", 0), ("CNOT", 0, 5), ("T", 5), ("S", 1),
             ("H", 3), ("Y", 4)] + hadamards + diagonal + hadamards
    gates += [("CNOT", 2, 5), ("T", 0), ("S", 3), ("H", 1),
              ("CCX", 1, 3, 5), ("H", 5), ("SWAP", 0, 4), ("TDG", 2)]
    return n + 1, gates, 0b100101


def pl_index_to_native(index, number_of_wires):
    return sum(((index >> (number_of_wires - 1 - wire)) & 1) << wire
               for wire in range(number_of_wires))


class PennyLaneIntegrationTests(unittest.TestCase):
    def assert_close(self, actual, expected, *, atol=2e-12):
        np.testing.assert_allclose(actual, expected, atol=atol, rtol=2e-12)

    def execute_qnode(self, device_name, wires, prepare, measurement, **device_options):
        device = qml.device(device_name, wires=wires, **device_options)

        @qml.qnode(device, interface=None, diff_method=None, cache=False)
        def circuit():
            prepare()
            return measurement()

        return circuit(), device

    def compare_qnode(self, wires, prepare, measurement):
        actual, device = self.execute_qnode("unified.exact", wires, prepare, measurement)
        expected, _ = self.execute_qnode("default.qubit", wires, prepare, measurement)
        if isinstance(expected, tuple):
            self.assertEqual(len(actual), len(expected))
            for observed, target in zip(actual, expected):
                self.assert_close(observed, target)
        else:
            self.assert_close(actual, expected)
        return actual, device

    def test_registered_device_and_irrational_probability(self):
        def prepare():
            qml.Hadamard(0)
            qml.T(0)
            qml.Hadamard(0)

        actual, device = self.compare_qnode(1, prepare, lambda: qml.probs(wires=[0]))
        self.assertIsInstance(device, UnifiedDevice)
        self.assert_close(actual, [(2 + np.sqrt(2)) / 4, (2 - np.sqrt(2)) / 4])
        self.assertIsInstance(device.last_stats, dict)

    def test_state_preserves_complex_and_global_phase(self):
        gates = [("Y", 0), ("X", 0), ("H", 1), ("T", 1), ("H", 1),
                 ("CNOT", 1, 2), ("S", 2), ("H", 2), ("TDG", 0)]
        labels = ["left", 9, "right"]
        actual, _ = self.compare_qnode(labels, lambda: queue_gates(gates, labels), qml.state)
        self.assertGreater(np.max(np.abs(np.imag(actual))), 0.1)

    def test_nonzero_basis_state_and_native_amplitude_endianness(self):
        labels = ["right", -3, "left"]
        gates = [("Y", 1), ("H", 0), ("T", 0), ("CNOT", 0, 2),
                 ("S", 2), ("H", 2), ("SWAP", 0, 1), ("TDG", 1)]

        def prepare():
            qml.BasisState(np.array([1, 0, 1]), wires=labels)
            queue_gates(gates, labels)

        expected, _ = self.execute_qnode("default.qubit", labels, prepare, qml.state)
        with qml.tape.QuantumTape() as tape:
            prepare()
            qml.probs(wires=["left", "right"])
        device = qml.device("unified.exact", wires=labels)
        native = device.compile_exact(tape)
        self.assertIsInstance(native, UnifiedSimulator)
        self.assertEqual(native.wire_order, tuple(labels))
        self.assertEqual(native.input_state, 5)
        actual = [native.amplitude(pl_index_to_native(index, len(labels))).to_complex()
                  for index in range(1 << len(labels))]
        self.assert_close(actual, expected)

    def test_exact_access_retains_irrational_number(self):
        tape = qml.tape.QuantumScript(
            [qml.Hadamard("q"), qml.T("q"), qml.Hadamard("q")],
            [qml.probs(wires="q")],
        )
        native = qml.device("unified.exact", wires=["q"]).compile_exact(tape)
        probability = native.probability(0)
        self.assertEqual((probability.a, probability.b), (Fraction(1, 2), Fraction(1, 4)))

    def test_fixed_reversed_integer_wires_and_measurement_order(self):
        labels = [2, 1, 0]

        def prepare():
            qml.X(0)
            qml.Hadamard(2)
            qml.T(2)
            qml.CNOT(wires=[2, 1])
            qml.Hadamard(2)

        self.compare_qnode(labels, prepare,
                           lambda: (qml.probs(wires=[0, 2, 1]), qml.probs(wires=[1, 0])))

    def test_mixed_labels_and_unused_device_wire(self):
        labels = ["right", -2, 5, "left", "unused"]

        def prepare():
            qml.Hadamard("left")
            qml.Y("right")
            qml.CNOT(wires=["left", 5])
            qml.T("left")
            qml.Hadamard("left")
            qml.S(-2)

        self.compare_qnode(labels, prepare,
                           lambda: (qml.probs(wires=["left", "right"]),
                                    qml.probs(wires=["unused", 5, -2])))

    def test_dynamic_dense_labels_encountered_out_of_order(self):
        def prepare():
            qml.X(2)
            qml.Hadamard(0)
            qml.CNOT(wires=[0, 1])
            qml.T(0)
            qml.Hadamard(0)

        self.compare_qnode(None, prepare, lambda: qml.probs(wires=[2, 0, 1]))

    def test_dynamic_string_and_measurement_only_wire(self):
        def prepare():
            qml.X("last")
            qml.Hadamard("first")
            qml.CNOT(wires=["first", "middle"])

        self.compare_qnode(None, prepare,
                           lambda: qml.probs(wires=["never_operated", "middle", "last"]))

    def test_partial_basis_state_preparation(self):
        def prepare():
            qml.BasisState(np.array([1, 0]), wires=["c", "a"])
            qml.Hadamard("b")
            qml.CNOT(wires=["b", "a"])
            qml.T("a")

        self.compare_qnode(["a", "b", "c"], prepare,
                           lambda: (qml.state(), qml.probs(wires=["c", "a"])))

    def test_pauli_expectations_and_variances(self):
        def prepare():
            qml.Hadamard("a")
            qml.T("a")
            qml.CNOT(wires=["a", "b"])
            qml.S("b")
            qml.Hadamard("c")

        self.compare_qnode(["a", "b", "c"], prepare,
                           lambda: (qml.expval(qml.X("a") @ qml.Y("b")),
                                    qml.expval(qml.Z("a") @ qml.Z("b")),
                                    qml.var(qml.X("a") @ qml.Y("b")),
                                    qml.expval(qml.Z("c"))))

    def test_batch_of_distinct_quantum_scripts(self):
        tapes = [
            qml.tape.QuantumScript([qml.X("b"), qml.Hadamard("a"), qml.T("a")],
                                  [qml.probs(wires=["b", "a"])]),
            qml.tape.QuantumScript([qml.Hadamard("a"), qml.CNOT(wires=["a", "b"])],
                                  [qml.expval(qml.Z("a") @ qml.Z("b"))]),
        ]
        actual = qml.execute(tapes, qml.device("unified.exact", wires=["a", "b"]),
                             diff_method=None, interface=None, cache=False)
        expected = qml.execute(tapes, qml.device("default.qubit", wires=["a", "b"]),
                               diff_method=None, interface=None, cache=False)
        self.assertEqual(len(actual), 2)
        for observed, target in zip(actual, expected):
            self.assert_close(observed, target)

    def test_shot_vectors_return_partitioned_shapes_and_correlated_samples(self):
        device = qml.device("unified.exact", wires=["a", "b"], seed=721)

        @qml.set_shots(shots=[3, (5, 2)])
        @qml.qnode(device, interface=None, diff_method=None)
        def circuit():
            qml.Hadamard("a")
            qml.CNOT(wires=["a", "b"])
            return (qml.sample(wires=["b", "a"]),
                    qml.counts(wires=["b", "a"], all_outcomes=True),
                    qml.expval(qml.Z("a") @ qml.Z("b")),
                    qml.probs(wires=["b", "a"]))

        results = circuit()
        self.assertEqual(len(results), 3)
        for result, shots in zip(results, (3, 5, 5)):
            samples, counts, expectation, probabilities = result
            self.assertEqual(np.shape(samples), (shots, 2))
            self.assertTrue(np.array_equal(samples[:, 0], samples[:, 1]))
            self.assertEqual(set(counts), {"00", "01", "10", "11"})
            self.assertEqual(sum(counts.values()), shots)
            self.assertEqual(counts["01"], 0)
            self.assertEqual(counts["10"], 0)
            self.assert_close(expectation, 1)
            self.assert_close(np.sum(probabilities), 1)
            self.assert_close(probabilities[[1, 2]], [0, 0])

    def test_seed_reproducibility_and_finite_shot_observable(self):
        def run():
            device = qml.device("unified.exact", wires=["a", "b"], seed=912)

            @qml.set_shots(shots=129)
            @qml.qnode(device, interface=None, diff_method=None)
            def circuit():
                qml.Hadamard("a")
                qml.CNOT(wires=["a", "b"])
                return qml.sample(wires=["b", "a"]), qml.sample(qml.Z("a"))

            return circuit()

        first, second = run(), run()
        self.assertTrue(np.array_equal(first[0], second[0]))
        self.assertTrue(np.array_equal(first[1], second[1]))
        self.assertEqual(np.shape(first[1]), (129,))
        self.assertTrue(set(np.asarray(first[1]).tolist()) <= {-1, 1})

    def test_single_shot_sample_shape_matches_default_qubit(self):
        def circuit_for(name):
            device = qml.device(name, wires=2, seed=21)

            @qml.set_shots(shots=1)
            @qml.qnode(device, interface=None, diff_method=None)
            def circuit():
                qml.X(1)
                return qml.sample(wires=[1, 0]), qml.sample(qml.Z(1))

            return circuit()

        actual, expected = circuit_for("unified.exact"), circuit_for("default.qubit")
        for observed, target in zip(actual, expected):
            self.assertEqual(np.shape(observed), np.shape(target))
            self.assert_close(observed, target)

    def test_entangled_hidden_window_survives_lowering_and_reuse(self):
        n, gates, initial = hidden_coherent_fixture()
        labels = [f"q{wire}" for wire in reversed(range(n))]

        def prepare():
            qml.BasisState(np.array([(initial >> wire) & 1 for wire in range(n)]),
                           wires=labels)
            queue_gates(gates, labels)

        _, device = self.compare_qnode(labels, prepare, qml.state)
        with qml.tape.QuantumTape() as tape:
            prepare()
            qml.probs(wires=[labels[4], labels[0]])
        native = device.compile_exact(tape)
        self.assertEqual(native.ir.metadata["algebra_windows"], 1)
        self.assertGreater(native.ir.metadata["algebra_window_variables_saved"], 0)
        actual = float(native.event_probability({0: 1, 4: 0}))
        expected, _ = self.execute_qnode("default.qubit", labels, prepare,
                                         lambda: qml.probs(wires=[labels[4], labels[0]]))
        self.assert_close(actual, expected[1])
        self.assertGreater(native.stats()["queries"]["event_queries"], 0)

    def test_eighty_wire_local_marginal_does_not_enumerate_amplitudes(self):
        device = qml.device("unified.exact", wires=80,
                            simulator_config=SimulatorConfig(max_output_entries=4, max_seconds=10))

        @qml.qnode(device, interface=None, diff_method=None)
        def circuit():
            qml.Hadamard(0)
            for wire in range(1, 80):
                qml.CNOT(wires=[0, wire])
            return qml.probs(wires=[79, 0])

        with patch.object(UnifiedSimulator, "amplitude", side_effect=AssertionError(
                "a local marginal must not enumerate full-string amplitudes")):
            with patch.object(qml.devices.DefaultQubit, "execute", side_effect=AssertionError(
                    "the plugin must not dispatch to default.qubit")):
                result = circuit()
        self.assert_close(result, [0.5, 0, 0, 0.5])
        self.assertEqual(device.last_stats["queries"]["amplitude_queries"], 0)

    def test_output_budget_is_enforced_through_qnode(self):
        device = qml.device("unified.exact", wires=4,
                            simulator_config={"max_output_entries": 8})

        @qml.qnode(device, interface=None, diff_method=None)
        def circuit():
            qml.Hadamard(0)
            return qml.state()

        with self.assertRaises(BudgetExceeded):
            circuit()

    def test_unsupported_continuous_gate_fails_explicitly(self):
        device = qml.device("unified.exact", wires=1)

        @qml.qnode(device, interface=None, diff_method=None)
        def circuit():
            qml.RX(0.123, wires=0)
            return qml.probs(wires=0)

        with self.assertRaises(DeviceError):
            circuit()

    def test_unsupported_arbitrary_state_preparation_fails_explicitly(self):
        device = qml.device("unified.exact", wires=1)

        @qml.qnode(device, interface=None, diff_method=None)
        def circuit():
            qml.StatePrep(np.array([np.sqrt(0.3), np.sqrt(0.7)]), wires=[0])
            return qml.probs(wires=0)

        with self.assertRaises(DeviceError):
            circuit()

    def test_device_declines_backpropagation(self):
        device = qml.device("unified.exact", wires=1)
        self.assertFalse(device.supports_derivatives())
        with self.assertRaises((QuantumFunctionError, DeviceError)):
            @qml.qnode(device, interface="autograd", diff_method="backprop")
            def circuit():
                qml.Hadamard(0)
                return qml.expval(qml.Z(0))

            circuit()

    def test_outside_fixed_device_wire_is_rejected(self):
        tape = qml.tape.QuantumScript([qml.X("outside")], [qml.probs(wires="inside")])
        device = qml.device("unified.exact", wires=["inside"])
        with self.assertRaises(WireError):
            device.compile_exact(tape)


if __name__ == "__main__":
    unittest.main(verbosity=2)
