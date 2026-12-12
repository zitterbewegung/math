"""Device entry point and adapter between PennyLane tapes and exact execution."""
from collections.abc import Mapping
from random import Random

from pennylane.devices import Device
from pennylane.devices.modifiers import single_tape_support
from pennylane.exceptions import DeviceError, WireError
from pennylane.tape import QuantumScript

from unified_qsim import SimulatorConfig, UnifiedSimulator

from .measurements import measure_tape
from .operations import lower_operations


@single_tape_support
class UnifiedDevice(Device):
    """Execute discrete quantum circuits with the unified exact contraction engine.

    `wires` can be a wire count, an ordered collection of labels, or None for
    PennyLane's dynamic tape wires. `simulator_config` accepts a SimulatorConfig or its
    constructor options. `seed` initializes the finite-shot random stream.
    Analytic execution returns ordinary PennyLane numerical result types.
    Use compile_exact(tape) to query and reuse the exact engine directly.
    """

    name = "Unified exact phase-sum simulator"

    def __init__(self, wires=None, shots=None, *, seed=None, simulator_config=None):
        if isinstance(wires, int) and (type(wires) is bool or wires < 0):
            raise ValueError("wires must be a nonnegative count or an ordered collection")
        super().__init__(wires=wires, shots=shots)
        config = simulator_config
        if config is None:
            config = SimulatorConfig()
        elif isinstance(config, Mapping):
            config = SimulatorConfig(**config)
        if not isinstance(config, SimulatorConfig):
            raise TypeError("simulator_config must be a SimulatorConfig or a mapping of its options")
        self.config = config
        self._rng = Random(seed)
        self.last_stats = None

    def wire_order(self, tape):
        """Return public wire labels in order of the exact engine's bit indices."""
        if not isinstance(tape, QuantumScript):
            raise TypeError("compile_exact requires a PennyLane QuantumScript or QuantumTape")
        if self.wires is not None:
            order = tuple(self.wires)
            missing = [wire for wire in tape.wires if wire not in order]
            if missing:
                raise WireError(f"Wires {missing!r} are outside device wires {order!r}")
            return order
        # Use PennyLane's public normalization, including measurement-only and
        # work wires. Dense integer labels may already be in standard order.
        mapped = tape.map_to_standard_wires()
        indices = tuple(mapped.wires)
        if set(indices) != set(range(len(indices))):
            raise WireError("PennyLane could not map dynamic wires to contiguous indices")
        return tuple(label for _, label in sorted(zip(indices, tape.wires), key=lambda p: p[0]))

    def compile_exact(self, tape):
        """Compile a tape's unitary preparation to an independently reusable exact plan.

        The returned UnifiedSimulator exposes wire_order, amplitude, probability,
        event_probability, z_expectation, sample and stats. Native integer bit
        position j refers to wire_order[j]. Tape measurements and shots do not
        affect the prepared state. They are evaluated by execute on the QNode path.
        """
        order = self.wire_order(tape)
        if tape.batch_size is not None:
            raise DeviceError("Parameter broadcasting is unsupported by unified.exact")
        gates, basis = lower_operations(tape.operations, order)
        sim = UnifiedSimulator(len(order), gates, input_state=basis, config=self.config)
        sim.input_state = basis
        sim.wire_order = order
        return sim

    def supports_derivatives(self, execution_config=None, circuit=None):
        return False

    def execute(self, circuits, execution_config=None):
        """Compile each tape once and evaluate its terminal measurements."""
        if execution_config is not None and (
            execution_config.use_device_gradient
            or execution_config.gradient_method in ("device", "adjoint", "backprop")
        ):
            raise DeviceError("unified.exact supports forward execution of discrete gates")
        results = []
        for tape in circuits:
            sim = self.compile_exact(tape)
            results.append(measure_tape(sim, tape, sim.wire_order, self._rng))
            self.last_stats = sim.stats()
            if self.tracker.active:
                self.tracker.update(executions=1, shots=tape.shots.total_shots)
                self.tracker.record()
        if self.tracker.active:
            self.tracker.update(batches=1)
            self.tracker.record()
        return tuple(results)
