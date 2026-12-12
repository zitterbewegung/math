"""Measurement adapter checks against PennyLane and exact public laws."""

from collections import Counter
from random import Random
import unittest

import numpy as np
import pennylane as qml

from unified_qsim import SimulatorConfig, UnifiedSimulator
from unified_qsim.contraction import BudgetExceeded
from pennylane_unified.measurements import measure_tape


def make_sim(n, gates=(), input_state=0, **config):
    sim = UnifiedSimulator(n, gates, input_state=input_state,
                           config=SimulatorConfig(**config))
    sim.input_state = input_state
    return sim


class PortMeasurementTests(unittest.TestCase):
    def test_analytic_state_probabilities_and_wire_order(self):
        wire_order = ("b", "unused", "a")
        sim = make_sim(3, [("H", 0), ("T", 0), ("CNOT", 0, 2)], input_state=2)
        ops = [qml.X("unused"), qml.Hadamard("b"), qml.T("b"), qml.CNOT(["b", "a"])]
        measurements = [qml.state(), qml.probs(wires=["a", "unused", "b"]),
                        qml.probs(wires=["a"]), qml.expval(qml.Z("a") @ qml.Z("b"))]
        tape = qml.tape.QuantumScript(ops, measurements)
        actual = measure_tape(sim, tape, wire_order, Random(1))
        # The public execute workflow applies device-wire ordering. Calling
        # DefaultQubit.execute directly skips that preprocessing contract.
        expected = qml.execute((tape,), qml.device("default.qubit", wires=wire_order),
                               diff_method=None)[0]
        for a, e in zip(actual, expected):
            np.testing.assert_allclose(a, e, atol=2e-14, rtol=0)

    def test_pauli_means_variances_and_shared_engine(self):
        sim = make_sim(3, [("H", 0), ("S", 0), ("H", 1), ("T", 1), ("CNOT", 1, 2)])
        ops = [qml.Hadamard(0), qml.S(0), qml.Hadamard(1), qml.T(1), qml.CNOT([1, 2])]
        observables = [qml.Y(0), qml.X(1) @ qml.X(2), qml.Y(1) @ qml.X(2),
                       qml.Identity(0), qml.Z(1) @ qml.Z(2)]
        tape = qml.tape.QuantumScript(ops, [m(o) for o in observables for m in (qml.expval, qml.var)])
        original_engine = sim.engine
        phase_before = dict(sim.ir.phase)
        actual = measure_tape(sim, tape, [0, 1, 2], Random(1))
        expected = qml.device("default.qubit", wires=3).execute(tape)
        np.testing.assert_allclose(actual, expected, atol=2e-14, rtol=0)
        self.assertIs(sim.engine, original_engine)
        self.assertEqual(sim.ir.phase, phase_before)
        self.assertGreater(sim.engine.stats["queries"], 0)
        self.assertGreater(sim._query_stats["measurement_basis_variants"], 0)

    def test_projector_without_full_state_on_large_register(self):
        sim = make_sim(80, [("H", 0), ("CNOT", 0, 79)], max_output_entries=4)
        tape = qml.tape.QuantumScript([], [qml.expval(qml.Projector([1, 1], [79, 0])),
                                         qml.var(qml.Projector([1, 1], [79, 0])),
                                         qml.probs(wires=[79])])
        actual = measure_tape(sim, tape, range(80), Random(3))
        self.assertEqual(float(actual[0]), 0.5)
        self.assertEqual(float(actual[1]), 0.25)
        np.testing.assert_array_equal(actual[2], [0.5, 0.5])
        with self.assertRaises(BudgetExceeded):
            measure_tape(sim, qml.tape.QuantumScript([], [qml.state()]), range(80), Random(3))

    def test_finite_basis_measurements_share_draws(self):
        sim = make_sim(2, [("H", 0), ("CNOT", 0, 1), ("X", 1)])
        tape = qml.tape.QuantumScript([], [qml.sample(wires=["a", "b"]),
            qml.counts(wires=["b", "a"], all_outcomes=True),
            qml.expval(qml.Z("a")), qml.var(qml.Z("a")),
            qml.probs(wires=["b", "a"]), qml.sample(qml.Z("a") @ qml.Z("b"))], shots=257)
        samples, counts, mean, var, probs, product = measure_tape(sim, tape, ["a", "b"], Random(44))
        self.assertEqual(samples.shape, (257, 2))
        np.testing.assert_array_equal(samples[:, 0] ^ samples[:, 1], np.ones(257))
        expected_counts = {"00": 0, "01": 0, "10": 0, "11": 0}
        expected_counts.update(Counter("".join(map(str, row[::-1])) for row in samples))
        self.assertEqual(counts, expected_counts)
        values = 1 - 2 * samples[:, 0]
        self.assertAlmostEqual(float(mean), float(np.mean(values)))
        self.assertAlmostEqual(float(var), float(np.var(values)))
        np.testing.assert_array_equal(probs, [counts[k] / 257 for k in sorted(counts)])
        np.testing.assert_array_equal(product, -np.ones(257))
        self.assertEqual(sim._query_stats["shots"], 257)

    def test_compatible_non_z_measurements_share_draws(self):
        sim = make_sim(2, [("H", 0), ("T", 0), ("H", 1)])
        tape = qml.tape.QuantumScript([], [qml.sample(qml.X(0)), qml.sample(qml.Z(1)),
                                         qml.sample(qml.X(0) @ qml.Z(1))], shots=73)
        x, z, xz = measure_tape(sim, tape, [0, 1], Random(81))
        np.testing.assert_array_equal(xz, x * z)
        self.assertEqual(sim._query_stats["shots"], 73)

    def test_one_shot_shapes_observable_dtype_and_reproducibility(self):
        tape = qml.tape.QuantumScript([], [qml.sample(wires=[0]), qml.sample(qml.Y(0)),
                                         qml.counts(qml.Y(0), all_outcomes=True)], shots=1)
        results = []
        for _ in range(2):
            sim = make_sim(1, [("H", 0), ("S", 0)])
            results.append(measure_tape(sim, tape, [0], Random(123)))
        self.assertEqual(results[0][0].shape, (1, 1))
        self.assertEqual(results[0][1].shape, (1,))
        self.assertEqual(results[0][1].dtype, np.dtype(float))
        np.testing.assert_array_equal(results[0][0], results[1][0])
        np.testing.assert_array_equal(results[0][1], [1.0])
        self.assertEqual(results[0][2], {-1.0: 0, 1.0: 1})

    def test_shot_vector_and_copies(self):
        tape = qml.tape.QuantumScript([], [qml.sample(wires=[0]), qml.expval(qml.Z(0))],
                                     shots=[1, (3, 2), 5])
        sim = make_sim(1, [("H", 0)])
        partitions = measure_tape(sim, tape, [0], Random(7))
        self.assertEqual(len(partitions), 4)
        for (samples, mean), shots in zip(partitions, (1, 3, 3, 5)):
            self.assertEqual(samples.shape, (shots, 1))
            self.assertAlmostEqual(float(mean), float(np.mean(1 - 2 * samples[:, 0])))
        single = qml.tape.QuantumScript([], [qml.sample(wires=[0])], shots=[1, (2, 2)])
        parts = measure_tape(make_sim(1), single, [0], Random(1))
        self.assertEqual([part.shape for part in parts], [(1, 1), (2, 1), (2, 1)])

    def test_identity_and_projector_finite_outputs(self):
        sim = make_sim(2, [("X", 1)])
        tape = qml.tape.QuantumScript([], [qml.sample(qml.Identity(0)),
            qml.counts(qml.Identity(0), all_outcomes=True),
            qml.sample(qml.Projector([1, 0], [1, 0])),
            qml.counts(qml.Projector([1, 0], [1, 0]), all_outcomes=True),
            qml.var(qml.Projector([1, 0], [1, 0]))], shots=5)
        identity, counts, projector, pc, variance = measure_tape(sim, tape, [0, 1], Random(2))
        np.testing.assert_array_equal(identity, np.ones(5))
        np.testing.assert_array_equal(projector, np.ones(5))
        self.assertEqual(counts, {1.0: 5})
        self.assertEqual(pc, {0.0: 0, 1.0: 5})
        self.assertEqual(float(variance), 0.0)

    def test_explicit_unsupported_contracts(self):
        unsupported = [qml.probs(op=qml.X(0)), qml.expval(qml.Hadamard(0)),
                       qml.expval(2 * qml.Z(0)), qml.expval(qml.X(0) @ qml.Y(0)),
                       qml.expval(qml.Projector([1, 0], [0])), qml.density_matrix([0])]
        for mp in unsupported:
            with self.subTest(mp=mp):
                with self.assertRaises(NotImplementedError):
                    measure_tape(make_sim(1), qml.tape.QuantumScript([], [mp]), [0], Random(1))
        for mp in (qml.sample(wires=[0]), qml.counts(wires=[0])):
            with self.assertRaises(ValueError):
                measure_tape(make_sim(1), qml.tape.QuantumScript([], [mp]), [0], Random(1))
        with self.assertRaises(ValueError):
            measure_tape(make_sim(1), qml.tape.QuantumScript([], [qml.state()], shots=1), [0], Random(1))
        with qml.tape.QuantumTape() as tape:
            mid = qml.measure(0)
            qml.sample(mid)
        with self.assertRaises(NotImplementedError):
            measure_tape(make_sim(1), tape, [0], Random(1))
        with self.assertRaises(ValueError):
            measure_tape(make_sim(1), qml.tape.QuantumScript([], [qml.probs(wires=[7])]), [0], Random(1))

    def test_custom_observable_subclasses_are_rejected(self):
        class SpoofX(qml.PauliX):
            @staticmethod
            def compute_matrix():
                return np.diag([1, -1])

        class SpoofProd(qml.ops.op_math.Prod):
            def matrix(self, wire_order=None):
                return -super().matrix(wire_order=wire_order)

        class SpoofProjector(qml.ops.qubit.BasisStateProjector):
            @staticmethod
            def compute_matrix(basis_state):
                return np.eye(2)

        for observable in (SpoofX(0), SpoofProd(qml.X(0), qml.Y(1)),
                           SpoofProjector([0], wires=[0])):
            with self.subTest(observable=observable):
                with self.assertRaises(NotImplementedError):
                    measure_tape(make_sim(2), qml.tape.QuantumScript([], [qml.expval(observable)]),
                                 [0, 1], Random(1))

    def test_full_register_projector_has_no_eigenvalue_allocation(self):
        projector = qml.Projector([0] * 128, wires=range(128))
        projector.eigvals = lambda: (_ for _ in ()).throw(AssertionError("must not build eigenvalues"))
        projector.matrix = lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("must not build matrix"))
        for shots in (None, 2):
            sim = make_sim(128, max_output_entries=2)
            tape = qml.tape.QuantumScript([], [qml.expval(projector)], shots=shots)
            self.assertEqual(float(measure_tape(sim, tape, range(128), Random(1))), 1.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

