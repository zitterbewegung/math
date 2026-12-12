"""Bounded exact variable elimination for sparse Z8 phase-factor sums.

Inputs denote sum_x omega**P(x), omega=exp(i*pi/4), using monomial masks
and coefficients modulo eight. Original monomials remain implicit factors;
only elimination messages allocate exact four-integer cyclotomic tables.

Width is the largest elimination bucket union size minus one in the primal
graph, not matrix rank or monomial cut rank. Natural/reverse public-index
orders and deterministic bounded min-fill need no supplied decomposition.
Actual factor scopes independently verify each candidate before tables.
A failed heuristic is not an infeasibility certificate.

Work limits count conservative loop/ring units, not bit operations or CPU
seconds. Intermediate integer coefficients have O(n) bits. Entry limits
count cyclotomic values, not resident bytes. Deadline hooks are cooperative.
Width/table/work ineligibility declines before tables; deadline exhaustion
raises BudgetExceeded. No fallback evaluator is called here.
"""

from __future__ import annotations

from dataclasses import dataclass
from numbers import Integral
from time import perf_counter
from typing import Callable, Mapping

from .contraction import BudgetExceeded, Cyclo, ONE, ZERO, add, mul, scale, unit


def _bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


@dataclass(frozen=True)
class WidthConfig:
    max_width: int = 12
    max_table_entries: int = 65_536
    max_live_entries: int = 1_000_000
    max_total_entries: int = 4_000_000
    max_work: int = 10_000_000
    max_plan_work: int = 2_000_000
    max_plan_variables: int = 512
    max_terms: int = 100_000
    max_result_bits: int = 1_000_001
    max_seconds: float | None = None
    use_min_fill: bool = True

    def __post_init__(self):
        for name in ("max_width", "max_plan_variables"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        for name in ("max_table_entries", "max_live_entries", "max_total_entries",
                     "max_work", "max_plan_work", "max_terms", "max_result_bits"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 1:
                raise ValueError(f"{name} must be a positive integer")
        if self.max_seconds is not None and self.max_seconds <= 0:
            raise ValueError("max_seconds must be positive or None")


@dataclass(frozen=True)
class EliminationStep:
    variable: int
    union_scope: tuple[int, ...]
    output_scope: tuple[int, ...]
    table_entries: int
    work_units: int


@dataclass(frozen=True)
class WidthPlan:
    n: int
    phase: tuple[tuple[int, int], ...]
    order: tuple[int, ...]
    steps: tuple[EliminationStep, ...]
    induced_width: int
    estimated_work: int
    max_table_entries: int
    peak_live_entries: int
    total_allocated_entries: int
    method: str


@dataclass
class WidthResult:
    value: Cyclo | None
    stats: dict
    plan: WidthPlan | None


class _PlanningLimit(Exception):
    pass


class _Context:
    def __init__(self, config, stats, check_budget):
        self.config, self.stats, self.check_budget = config, stats, check_budget
        self.started, self.last_check = perf_counter(), 0
        for key, value in {
            "status": "planning", "decline_reason": None,
            "planning_work": 0, "planning_seconds": 0.0,
            "evaluation_seconds": 0.0, "candidate_orders": 0,
            "accepted_candidates": 0, "tables_allocated": 0,
            "table_entries_allocated": 0, "peak_live_entries": 0,
            "charged_work": 0, "actual_width": 0,
            "constant_messages": 0, "zero_early_exits": 0,
            "scope_checks": 0,
        }.items():
            stats.setdefault(key, value)

    def check(self):
        if self.check_budget is not None:
            self.check_budget()
        if (self.config.max_seconds is not None and
                perf_counter() - self.started > self.config.max_seconds):
            raise BudgetExceeded("width-elimination cooperative deadline exceeded")

    def plan_work(self, amount=1):
        self.stats["planning_work"] += amount
        if self.stats["planning_work"] - self.last_check >= 128:
            self.check()
            self.last_check = self.stats["planning_work"]
        if self.stats["planning_work"] > self.config.max_plan_work:
            raise _PlanningLimit


def _normalize(n, phase, context):
    if not isinstance(n, Integral) or n < 0:
        raise ValueError("n must be a nonnegative integer")
    if not isinstance(phase, Mapping):
        raise TypeError("phase must map monomial masks to integer coefficients")
    context.check()
    cfg = context.config
    if len(phase) > cfg.max_terms:
        context.stats["decline_reason"] = "input_terms"
        return None
    if n + 1 > cfg.max_result_bits:
        context.stats["decline_reason"] = "integer_precision"
        return None
    normalized, active = {}, 0
    for mask, coefficient in phase.items():
        if not isinstance(mask, Integral) or mask < 0 or int(mask).bit_length() > n:
            raise ValueError("phase monomial lies outside the declared variables")
        if not isinstance(coefficient, Integral):
            raise ValueError("phase coefficients must be integers")
        context.plan_work()
        coefficient = int(coefficient) % 8
        if coefficient:
            normalized[int(mask)] = coefficient
            active |= int(mask)
    if active.bit_count() > cfg.max_plan_variables:
        context.stats["decline_reason"] = "planning_variables"
        return None
    if any(mask.bit_count() > cfg.max_width + 1 for mask in normalized):
        context.stats["decline_reason"] = "input_factor_width"
        return None
    context.stats["active_variables"] = active.bit_count()
    context.stats["unused_variables"] = int(n) - active.bit_count()
    context.stats["integer_bits_bound"] = int(n) + 1
    return normalized, tuple(_bits(active))


def _work_units(union_size, factors):
    per_assignment = 1 + sum(2 if entries == 0 else 32 + 2 * scope.bit_count()
                             for scope, entries in factors)
    return (1 << union_size) * per_assignment + 4 * (1 << max(0, union_size - 1))


def _verify_order(n, phase, active, order, method, context):
    cfg, order = context.config, tuple(order)
    if (len(set(order)) != len(order) or
            any(not isinstance(v, Integral) or v < 0 or v >= n for v in order)):
        raise ValueError("order must contain distinct valid variable IDs")
    active_set = set(active)
    if len(order) == n and set(order) == set(range(n)):
        order = tuple(v for v in order if v in active_set)
    elif set(order) != active_set:
        raise ValueError("order must contain exactly all active variables or all n variables")
    order = tuple(int(v) for v in order)
    context.stats["candidate_orders"] += 1
    factors, incidence, next_id = {}, {v: set() for v in active}, 0
    for mask in phase:
        if mask:
            factors[next_id] = (mask, 0)
            for v in _bits(mask):
                incidence[v].add(next_id)
                context.plan_work()
            next_id += 1
    live = peak_live = total = work = width = largest = 0
    steps = []
    for variable in order:
        context.check()
        bucket_ids = sorted(incidence.pop(variable, ()))
        bucket = [factors[i] for i in bucket_ids]
        union = 1 << variable
        for scope, _ in bucket:
            union |= scope
        output = union ^ (1 << variable)
        bucket_width = output.bit_count()
        if bucket_width > cfg.max_width:
            return None, "induced_width"
        entries = 1 << bucket_width
        charge = _work_units(union.bit_count(), bucket)
        if entries > cfg.max_table_entries:
            return None, "table_entries"
        if live + entries > cfg.max_live_entries:
            return None, "live_entries"
        if total + entries > cfg.max_total_entries:
            return None, "total_entries"
        if work + charge > cfg.max_work:
            return None, "contraction_work"
        width, largest = max(width, bucket_width), max(largest, entries)
        peak_live = max(peak_live, live + entries)
        total += entries
        work += charge
        steps.append(EliminationStep(variable, tuple(_bits(union)), tuple(_bits(output)),
                                     entries, charge))
        for factor_id in bucket_ids:
            scope, stored = factors.pop(factor_id)
            live -= stored
            for v in _bits(scope ^ (1 << variable)):
                incidence[v].discard(factor_id)
                context.plan_work()
        if output:
            factors[next_id] = (output, entries)
            live += entries
            for v in _bits(output):
                incidence[v].add(next_id)
                context.plan_work()
            next_id += 1
        context.plan_work(len(bucket) + 1)
    if factors:
        raise AssertionError("verified order left uncontracted factors")
    context.stats["accepted_candidates"] += 1
    return WidthPlan(int(n), tuple(sorted(phase.items())), order, tuple(steps), width,
                     work, largest, peak_live, total, method), None


def _min_fill_order(phase, active, context):
    """Deterministic bounded min-fill; natural orders are independent candidates."""
    count = len(active)
    index = {v: i for i, v in enumerate(active)}
    neighbors = [0] * count
    for mask in phase:
        local = sum(1 << index[v] for v in _bits(mask))
        for v in _bits(local):
            neighbors[v] |= local ^ (1 << v)
            context.plan_work()
    remaining, order = (1 << count) - 1, []
    while remaining:
        context.check()
        best = None
        for v in _bits(remaining):
            adjacent = neighbors[v] & remaining
            degree = adjacent.bit_count()
            context.plan_work()
            if degree > context.config.max_width:
                continue
            missing_twice = 0
            for u in _bits(adjacent):
                missing_twice += (adjacent & ~neighbors[u] & ~(1 << u)).bit_count()
                context.plan_work()
            candidate = (missing_twice // 2, degree, active[v], v, adjacent)
            if best is None or candidate < best:
                best = candidate
        if best is None:
            return None
        _, _, _, v, adjacent = best
        order.append(active[v])
        for u in _bits(adjacent):
            neighbors[u] |= adjacent ^ (1 << u)
            context.plan_work()
        remaining ^= 1 << v
    return tuple(order)


def _plan(n, phase, context, supplied_order=None):
    started, candidates, reasons = perf_counter(), [], []
    try:
        normalized = _normalize(n, phase, context)
        if normalized is None:
            return None
        phase, active = normalized
        if supplied_order is not None:
            plan, reason = _verify_order(n, phase, active, supplied_order, "verified-public-order", context)
            if reason:
                context.stats["decline_reason"] = reason
            return plan
        for name, order in (("natural", active), ("reverse-natural", tuple(reversed(active)))):
            if candidates and order == candidates[0].order:
                continue
            plan, reason = _verify_order(n, phase, active, order, name, context)
            if plan is not None:
                candidates.append(plan)
            elif reason:
                reasons.append(reason)
        if context.config.use_min_fill and active:
            order = _min_fill_order(phase, active, context)
            if order is not None and not any(order == p.order for p in candidates):
                plan, reason = _verify_order(n, phase, active, order, "min-fill", context)
                if plan is not None:
                    candidates.append(plan)
                elif reason:
                    reasons.append(reason)
    except _PlanningLimit:
        reasons.append("planning_work")
    finally:
        context.stats["planning_seconds"] += perf_counter() - started
    if candidates:
        return min(candidates, key=lambda p: (p.estimated_work, p.peak_live_entries,
                                              p.induced_width, p.order))
    context.stats["decline_reason"] = reasons[-1] if reasons else context.stats["decline_reason"]
    return None


def plan_elimination(n, phase, config=None, *, stats=None, check_budget=None):
    """Discover and scope-verify a bounded layout without allocating tables."""
    stats = {} if stats is None else stats
    context = _Context(config or WidthConfig(), stats, check_budget)
    plan = _plan(n, phase, context)
    stats["status"] = "planned" if plan is not None else "declined"
    return plan


def verify_order(n, phase, order, config=None, *, stats=None, check_budget=None):
    """Verify an active-variable or all-variable order without value tables."""
    stats = {} if stats is None else stats
    context = _Context(config or WidthConfig(), stats, check_budget)
    plan = _plan(n, phase, context, supplied_order=order)
    stats["status"] = "planned" if plan is not None else "declined"
    return plan


@dataclass
class _Factor:
    scope: tuple[int, ...]
    coefficient: int = 0
    table: tuple[Cyclo, ...] | None = None

    @property
    def entries(self):
        return 0 if self.table is None else len(self.table)


def _contract(plan, context):
    cfg, stats = context.config, context.stats
    phase, active = dict(plan.phase), set(plan.order)
    scalar = scale(unit(phase.pop(0, 0)), 1 << (plan.n - len(active)))
    factors, incidence, next_id = {}, {v: set() for v in active}, 0
    for mask, coefficient in phase.items():
        scope = tuple(_bits(mask))
        factors[next_id] = _Factor(scope, coefficient)
        for v in scope:
            incidence[v].add(next_id)
        next_id += 1
    live, started = 0, perf_counter()
    try:
        for step in plan.steps:
            context.check()
            variable = step.variable
            bucket_ids = sorted(incidence.pop(variable, ()))
            bucket = [factors[i] for i in bucket_ids]
            union = {variable}
            for factor in bucket:
                union.update(factor.scope)
            if not union.issubset(step.union_scope):
                raise ArithmeticError("runtime factor scope exceeds its verified bucket")
            stats["scope_checks"] += 1
            output_scope = tuple(sorted(union - {variable}))
            local_order = output_scope + (variable,)
            positions = {v: i for i, v in enumerate(local_order)}
            width, entries = len(output_scope), 1 << len(output_scope)
            charge = _work_units(len(local_order),
                                 [(sum(1 << v for v in f.scope), f.entries) for f in bucket])
            if (width > cfg.max_width or entries > cfg.max_table_entries or
                    live + entries > cfg.max_live_entries or
                    stats["table_entries_allocated"] + entries > cfg.max_total_entries or
                    stats["charged_work"] + charge > cfg.max_work):
                raise BudgetExceeded("runtime width/table/work budget exceeded")
            stats["charged_work"] += charge
            stats["actual_width"] = max(stats["actual_width"], width)
            stats["tables_allocated"] += 1
            stats["table_entries_allocated"] += entries
            stats["peak_live_entries"] = max(stats["peak_live_entries"], live + entries)
            monomials, dense = [], []
            for factor in bucket:
                projection = tuple(positions[v] for v in factor.scope)
                if factor.table is None:
                    monomials.append((sum(1 << p for p in projection), factor.coefficient))
                else:
                    dense.append((projection, factor.table))
            table = []
            for output in range(entries):
                if output % 128 == 0:
                    context.check()
                total = ZERO
                for bit in (0, 1):
                    assignment = output | (bit << width)
                    exponent = sum(c for mask, c in monomials if assignment & mask == mask) % 8
                    value = unit(exponent)
                    for projection, values in dense:
                        index = sum(((assignment >> p) & 1) << j for j, p in enumerate(projection))
                        value = mul(value, values[index])
                        if value == ZERO:
                            break
                    total = add(total, value)
                table.append(total)
            if all(value == ZERO for value in table):
                stats["zero_early_exits"] += 1
                return ZERO
            for factor_id in bucket_ids:
                factor = factors.pop(factor_id)
                live -= factor.entries
                for v in factor.scope:
                    if v != variable:
                        incidence[v].discard(factor_id)
            if not output_scope or all(value == table[0] for value in table):
                scalar = mul(scalar, table[0])
                stats["constant_messages"] += 1
            else:
                factors[next_id] = _Factor(output_scope, table=tuple(table))
                live += entries
                for v in output_scope:
                    incidence[v].add(next_id)
                next_id += 1
        if factors:
            raise ArithmeticError("verified order did not exhaust runtime factors")
        return scalar
    finally:
        stats["evaluation_seconds"] += perf_counter() - started


def try_eliminate(n, phase, config=None, *, stats=None, check_budget=None, order=None):
    """Return WidthResult; value=None is a pre-table eligibility decline."""
    stats = {} if stats is None else stats
    context = _Context(config or WidthConfig(), stats, check_budget)
    plan = _plan(n, phase, context, supplied_order=order)
    if plan is None:
        stats["status"] = "declined"
        return WidthResult(None, stats, None)
    stats.update(selected_method=plan.method, selected_width=plan.induced_width,
                 estimated_work=plan.estimated_work,
                 planned_peak_live_entries=plan.peak_live_entries,
                 planned_total_entries=plan.total_allocated_entries)
    value = _contract(plan, context)
    stats["status"] = "completed"
    return WidthResult(value, stats, plan)


def evaluate_plan(plan, config=None, *, stats=None, check_budget=None):
    """Reverify a retained public plan before evaluating its stored phase."""
    if not isinstance(plan, WidthPlan):
        raise TypeError("plan must be WidthPlan")
    return try_eliminate(plan.n, dict(plan.phase), config, stats=stats,
                         check_budget=check_budget, order=plan.order)


class WidthEliminator:
    """Adapter callback(n, phase, shared_stats) -> Cyclo | None."""
    def __init__(self, config=None, check_budget: Callable[[], None] | None = None):
        self.config = config or WidthConfig()
        self.check_budget = check_budget
        self.last_result = None

    def __call__(self, n, phase, stats=None, *, check_budget=None):
        result = try_eliminate(n, phase, self.config,
                               check_budget=check_budget or self.check_budget)
        self.last_result = result
        if stats is not None:
            for name, amount in {
                "width_calls": 1,
                "width_accepts": int(result.value is not None),
                "width_declines": int(result.value is None),
                "width_planning_seconds": result.stats["planning_seconds"],
                "width_evaluation_seconds": result.stats["evaluation_seconds"],
                "width_planning_work": result.stats["planning_work"],
                "width_work": result.stats["charged_work"],
                "width_tables": result.stats["tables_allocated"],
                "width_table_entries": result.stats["table_entries_allocated"],
            }.items():
                stats[name] = stats.get(name, 0) + amount
            stats["width_max_actual"] = max(stats.get("width_max_actual", 0),
                                              result.stats["actual_width"])
            stats["width_peak_live_entries"] = max(stats.get("width_peak_live_entries", 0),
                                                     result.stats["peak_live_entries"])
            stats["width_last_decline_reason"] = result.stats["decline_reason"]
        return result.value

