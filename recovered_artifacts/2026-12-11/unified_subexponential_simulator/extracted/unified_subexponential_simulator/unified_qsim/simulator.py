"""Public API: a shared compiler and contractor for every query type."""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import comb
from random import Random
from time import perf_counter

from .contraction import Config, Engine, BudgetExceeded, boolean_phase
from .ir import Affine, PathSum, add_to, compile_path_sum, constrain, validate_gates
from .structural import StructuralRules
from .values import ExactAmplitude, ExactReal, cyclotomic_real, exact_bernoulli


@dataclass(frozen=True)
class SimulatorConfig:
    max_nodes: int = 200000
    max_cache_entries: int = 20000
    max_cache_terms: int = 1000000
    max_recursion_depth: int = 400
    max_terms: int = 100000
    max_seconds: float | None = 30.0
    max_path_variables: int = 4096
    max_query_cache: int = 4096
    max_output_entries: int = 65536
    enable_components: bool = True
    enable_clifford: bool = True
    enable_radical: bool = True
    enable_cuts: bool = True
    max_cut_rank: int = 3
    structural_max_variables: int = 96
    enable_algebra: bool = True
    enable_windows: bool = True
    enable_algebra_closure: bool = True
    algebra_max_variables: int = 24
    algebra_max_terms: int = 6000
    algebra_max_calls: int = 16
    enable_width_reduction: bool = False
    enable_colour_reduction: bool = False
    max_colour_triples: int = 250_000
    colour_max_discovery_work: int = 2_000_000
    width_limit: int = 12
    width_max_plan_work: int = 2_000_000
    width_max_work: int = 10_000_000
    width_max_table_entries: int = 65_536
    width_max_live_entries: int = 1_000_000

    def __post_init__(self):
        for name in ("max_nodes", "max_terms", "max_path_variables", "width_max_table_entries",
                     "width_max_work", "width_max_live_entries", "width_max_plan_work", "max_colour_triples", "colour_max_discovery_work", "max_output_entries",
                     "max_recursion_depth"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 1:
                raise ValueError(f"{name} must be a positive integer")
        for name in ("max_cache_entries", "max_cache_terms", "max_query_cache",
                     "algebra_max_variables", "algebra_max_terms", "algebra_max_calls",
                     "max_cut_rank", "structural_max_variables", "width_limit"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        if self.max_seconds is not None and self.max_seconds <= 0:
            raise ValueError("max_seconds must be positive or None")


class Circuit:
    """Small flat-gate frontend; qubit q is bit q in integer outcomes."""

    def __init__(self, n, gates=()):
        self.n = n
        self.gates = list(validate_gates(n, gates))

    def gate(self, name, *wires):
        self.gates.extend(validate_gates(self.n, [(name, *wires)]))
        return self

    def h(self, q): return self.gate("H", q)
    def x(self, q): return self.gate("X", q)
    def y(self, q): return self.gate("Y", q)
    def z(self, q): return self.gate("Z", q)
    def s(self, q): return self.gate("S", q)
    def sdg(self, q): return self.gate("SDG", q)
    def t(self, q): return self.gate("T", q)
    def tdg(self, q): return self.gate("TDG", q)
    def cx(self, control, target): return self.gate("CNOT", control, target)
    def cz(self, a, b): return self.gate("CZ", a, b)
    def ccz(self, a, b, c): return self.gate("CCZ", a, b, c)
    def ccx(self, a, b, target): return self.gate("CCX", a, b, target)
    def swap(self, a, b): return self.gate("SWAP", a, b)
    def mcz(self, *wires): return self.gate("MCZ", *wires)


class UnifiedSimulator:
    """Exact basis-input simulation using one weighted Boolean phase sum.

    All supported queries use the same contraction engine, its exact rules,
    and its residual cache. There is no whole-circuit backend dispatcher.
    Resource exhaustion raises BudgetExceeded; results are never silently
    approximated. The gate set is discrete Clifford+T plus CCZ/CCX/MCZ.
    """

    def __init__(self, n, gates=None, *, input_state=0, config=None):
        if isinstance(n, Circuit):
            if gates is not None:
                raise ValueError("pass either a Circuit or n and gates")
            n, gates = n.n, n.gates
        if gates is None:
            raise ValueError("a flat gate list is required")
        self.config = config or SimulatorConfig()
        self.n = n
        self.gates = validate_gates(n, gates)
        self.rules = None
        if self.config.enable_algebra:
            from .algebra_rule import AlgebraRules
            self.rules = AlgebraRules(max_variables=self.config.algebra_max_variables,
                                      max_terms=self.config.algebra_max_terms,
                                      max_calls=self.config.algebra_max_calls)
        self.ir = compile_path_sum(n, self.gates, input_state=input_state,
                                   rules=self.rules if self.config.enable_windows else None,
                                   max_terms=self.config.max_terms,
                                   max_variables=self.config.max_path_variables)
        engine_config = Config(max_nodes=self.config.max_nodes,
                               max_cache_entries=self.config.max_cache_entries,
                               max_cache_terms=self.config.max_cache_terms,
                               max_recursion_depth=self.config.max_recursion_depth,
                               max_terms=self.config.max_terms,
                               max_seconds=self.config.max_seconds,
                               enable_components=self.config.enable_components,
                               enable_clifford=self.config.enable_clifford)
        closure = self.rules if self.config.enable_algebra_closure else None
        self.structural = StructuralRules(enable_radical=self.config.enable_radical,
                                          enable_cuts=self.config.enable_cuts,
                                          max_cut_rank=self.config.max_cut_rank,
                                          max_variables=self.config.structural_max_variables,
                                          max_terms=self.config.max_terms)
        rewrite = self.structural if (self.config.enable_radical or self.config.enable_cuts) else None
        self.engine = Engine(config=engine_config, closure=closure, rewrite=rewrite)
        self.weight_iqp = None
        self.colour_iqp = None
        self.colour_events = None
        self.initial_basis = input_state
        if self.config.enable_width_reduction or self.config.enable_colour_reduction:
            from .width_elimination import WidthConfig, WidthEliminator
            from .weight_events import compile_weight_iqp

            width_config = WidthConfig(
                max_width=self.config.width_limit, max_work=self.config.width_max_work,
                max_table_entries=self.config.width_max_table_entries,
                max_live_entries=self.config.width_max_live_entries,
                max_total_entries=self.config.width_max_work,
                max_plan_work=self.config.width_max_plan_work,
                max_plan_variables=self.config.max_path_variables,
                max_result_bits=self.config.max_path_variables + 2,
                max_terms=self.config.max_terms)
            self.width_evaluator = WidthEliminator(width_config, self.engine._check_deadline)
            scan_start = perf_counter()
            if self.config.enable_width_reduction:
                self.weight_iqp = compile_weight_iqp(n, self.gates, input_state)
            self.ir.metadata["weight_iqp_scan_seconds"] = perf_counter() - scan_start
            self.ir.metadata["weight_iqp_recognized"] = self.weight_iqp is not None
            if self.config.enable_colour_reduction and 4 <= n and comb(n, 3) <= self.config.max_colour_triples:
                from .weight_events import ColourEvents, extract_iqp_phase
                from .hidden_colours import discover_hidden_colours
                scan_start = perf_counter()
                phase = extract_iqp_phase(n, self.gates, input_state)
                if phase is not None:
                    self.colour_iqp = discover_hidden_colours(
                        n, phase, stats=self.ir.metadata,
                        max_discovery_work=self.config.colour_max_discovery_work)
                    if self.colour_iqp is not None:
                        self.colour_events = ColourEvents(n, input_state, self.colour_iqp)
                self.ir.metadata["colour_iqp_scan_seconds"] = perf_counter() - scan_start
                self.ir.metadata["colour_iqp_recognized"] = self.colour_iqp is not None
            self.engine.accelerator = self._width_reduction
        self._amplitudes = {}
        self._events = {(): ExactReal(1)}
        self._query_stats = {"amplitude_queries": 0, "event_queries": 0,
                             "query_cache_hits": 0, "endpoint_rank_total": 0,
                             "query_seconds": 0.0, "shots": 0}

    def _width_sum(self, n, phase, stats):
        if n > self.config.max_path_variables or len(phase) > self.config.max_terms:
            return None
        self.engine._tick()
        return self.width_evaluator(n, phase, stats)

    def _width_reduction(self, n, phase, stats):
        from .by_weight import split_background, weight_sum
        background = split_background(n, phase) if self.config.enable_width_reduction else None
        if background is not None:
            value = weight_sum(n, background, self._width_sum, stats)
            if value is not None:
                return value
        value = self._width_sum(n, phase, stats)
        if value is not None or not self.config.enable_colour_reduction:
            return value
        if n < 4 or comb(n, 3) > self.config.max_colour_triples:
            return None
        from .hidden_colours import discover_hidden_colours, hidden_sum
        plan = discover_hidden_colours(
            n, phase, stats=stats, check_budget=self.engine._check_deadline,
            max_discovery_work=self.config.colour_max_discovery_work)
        return None if plan is None else hidden_sum(plan, self._width_sum, stats)

    def _put(self, cache, key, value):
        if self.config.max_query_cache > 0:
            if len(cache) >= self.config.max_query_cache:
                cache.pop(next(iter(cache)))
            cache[key] = value

    def _outcome(self, outcome):
        if type(outcome) is not int or not 0 <= outcome < (1 << self.n):
            raise ValueError("outcome must be an n-bit nonnegative integer")
        return outcome

    def _iqp_scalar(self, outcome):
        if self.weight_iqp is not None:
            value = self.weight_iqp.scalar(outcome, self._width_sum, self.engine.stats)
            if value is not None:
                return value
        if self.colour_iqp is None:
            return None
        from .hidden_colours import hidden_sum
        residual = dict(self.colour_iqp.residual)
        sign_wires = outcome ^ self.initial_basis
        for wire in range(self.n):
            if (sign_wires >> wire) & 1:
                mask = 1 << wire
                coefficient = (residual.get(mask, 0) + 4) % 8
                if coefficient:
                    residual[mask] = coefficient
                else:
                    residual.pop(mask, None)
        plan = replace(self.colour_iqp, residual=residual)
        return hidden_sum(plan, self._width_sum, self.engine.stats)

    def amplitude(self, outcome=0):
        outcome = self._outcome(outcome)
        self._query_stats["amplitude_queries"] += 1
        if outcome in self._amplitudes:
            self._query_stats["query_cache_hits"] += 1
            return self._amplitudes[outcome]
        started = perf_counter()
        if self.weight_iqp is not None or self.colour_iqp is not None:
            with self.engine.active_work():
                value = self._iqp_scalar(outcome)
            if value is not None:
                result = ExactAmplitude(value, 2 * self.n)
                self._put(self._amplitudes, outcome, result)
                self._query_stats["query_seconds"] += perf_counter() - started
                return result
        equations = [(wire.mask, wire.bit ^ ((outcome >> q) & 1))
                     for q, wire in enumerate(self.ir.wires)]
        reduced = constrain(self.ir.variables, self.ir.phase, equations,
                            max_terms=self.config.max_terms)
        if reduced is None:
            value = (0, 0, 0, 0)
        else:
            variables, phase, rank = reduced
            self._query_stats["endpoint_rank_total"] += rank
            value = self.engine.sum(variables, phase)
        result = ExactAmplitude(value, self.ir.sqrt2_exponent)
        self._put(self._amplitudes, outcome, result)
        self._query_stats["query_seconds"] += perf_counter() - started
        return result

    def probability(self, outcome=0):
        """Exact full-string probability in Q(sqrt(2))."""
        result = self.amplitude(outcome).squared_abs()
        if result < 0 or result > 1:
            raise ArithmeticError(f"probability outside [0,1]: {result}")
        return result

    def _event(self, event):
        if not hasattr(event, "items"):
            raise ValueError("event must map wire numbers to bits")
        result = []
        for wire, bit in event.items():
            if type(wire) is not int or not 0 <= wire < self.n or type(bit) is not int or bit not in (0, 1):
                raise ValueError("event keys must be valid wires and values must be integer bits")
            result.append((wire, bit))
        return tuple(sorted(result))

    def _doubled_query(self, key=(), z_wires=()):
        """Contract U^dagger P U after exact affine endpoint elimination."""
        count = self.ir.variables
        phase = dict(self.ir.phase)
        for mask, coefficient in self.ir.phase.items():
            add_to(phase, {mask << count: -coefficient}, max_terms=self.config.max_terms)
        equations = [(wire.mask ^ (wire.mask << count), 0) for wire in self.ir.wires]
        for q, bit in key:
            wire = self.ir.wires[q]
            equations.append((wire.mask, wire.bit ^ bit))
        if z_wires:
            form = Affine()
            for q in z_wires:
                form = form ^ self.ir.wires[q]
            add_to(phase, boolean_phase(form.mask, form.bit, 4), max_terms=self.config.max_terms)
        reduced = constrain(2 * count, phase, equations, max_terms=self.config.max_terms)
        if reduced is None:
            return ExactReal()
        variables, phase, rank = reduced
        self._query_stats["endpoint_rank_total"] += rank
        value = self.engine.sum(variables, phase)
        return cyclotomic_real(value, self.ir.sqrt2_exponent)

    def event_probability(self, event):
        """Exact marginal P(output[q] == bit for q, bit in event.items())."""
        key = self._event(event)
        self._query_stats["event_queries"] += 1
        if key in self._events:
            self._query_stats["query_cache_hits"] += 1
            return self._events[key]
        started = perf_counter()
        accounted_before = self._query_stats["query_seconds"]
        if len(key) == self.n:
            result = self.probability(sum(bit << q for q, bit in key))
        else:
            result = None
            if self.weight_iqp is not None:
                with self.engine.active_work():
                    result = self.weight_iqp.event(dict(key), self._width_sum, self.engine.stats)
            if result is None and self.colour_events is not None:
                with self.engine.active_work():
                    result = self.colour_events.event(dict(key), self._width_sum, self.engine.stats)
            if result is None:
                result = self._doubled_query(key)
        if result < 0 or result > 1:
            raise ArithmeticError(f"marginal probability outside [0,1]: {result}")
        self._put(self._events, key, result)
        accounted_inside = self._query_stats["query_seconds"] - accounted_before
        self._query_stats["query_seconds"] += perf_counter() - started - accounted_inside
        return result

    def z_expectation(self, wires):
        """Exact expectation of the specified product of Pauli Z operators."""
        wires = tuple(wires)
        if len(set(wires)) != len(wires) or any(type(q) is not int or not 0 <= q < self.n for q in wires):
            raise ValueError("Z wires must be distinct valid wire numbers")
        if not wires:
            return ExactReal(1)
        started = perf_counter()
        result = self._doubled_query(z_wires=wires)
        self._query_stats["query_seconds"] += perf_counter() - started
        if result < -1 or result > 1:
            raise ArithmeticError(f"Pauli expectation outside [-1,1]: {result}")
        return result

    def probabilities(self, wires=None):
        """Return a requested marginal table, charging its exponential output."""
        wires = tuple(range(self.n)) if wires is None else tuple(wires)
        if len(set(wires)) != len(wires) or any(type(q) is not int or not 0 <= q < self.n for q in wires):
            raise ValueError("wires must be distinct valid wire numbers")
        if (1 << len(wires)) > self.config.max_output_entries:
            raise BudgetExceeded("requested probability table exceeds output-entry budget")
        return {outcome: self.event_probability({q: (outcome >> j) & 1 for j, q in enumerate(wires)})
                for outcome in range(1 << len(wires))}

    def sample(self, shots=1, seed=None):
        """Exact sequential sampling; only public conditional probabilities draw bits."""
        if type(shots) is not int or shots < 0:
            raise ValueError("shots must be a nonnegative integer")
        rng = seed if isinstance(seed, Random) else Random(seed)
        outcomes = []
        for _ in range(shots):
            event, parent, outcome = {}, ExactReal(1), 0
            for q in range(self.n):
                event[q] = 0
                p0 = self.event_probability(event)
                if parent <= 0 or p0 < 0 or p0 > parent:
                    raise ArithmeticError("invalid exact conditional probability")
                bit = 0 if exact_bernoulli(p0 / parent, rng) else 1
                event[q] = bit
                parent = p0 if bit == 0 else parent - p0
                outcome |= bit << q
            outcomes.append(outcome)
        self._query_stats["shots"] += shots
        return outcomes

    def stats(self):
        return {"compiler": dict(self.ir.metadata), "contraction": dict(self.engine.stats),
                "queries": dict(self._query_stats),
                "algebra": dict(self.rules.stats) if self.rules is not None else {},
                "arithmetic": "exact Z[exp(i*pi/4)] with explicit sqrt(2) normalization",
                "output_bit_order": "qubit q is bit q (little endian)"}
