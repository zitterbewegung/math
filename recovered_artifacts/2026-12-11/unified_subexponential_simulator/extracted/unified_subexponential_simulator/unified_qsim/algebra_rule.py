"""Verified hidden-algebra reductions inside the unified contraction engine.

This module does not select a historical simulator.  It produces either a
smaller certified residual or a coherent operator replacement, both of which rejoin
the shared phase representation.  Recognition is incomplete and bounded by
explicit size and call limits.  It never treats rejection as a hardness claim.

The retained recognizer verifies the full Boolean phase, its recovered private
space, the relative-polar algebra/Lagrangian, the polynomial inverse, and the
final quadratic dependence on the remaining controls.  See vendor/PROVENANCE.
"""
from __future__ import annotations

from bisect import bisect_left
from collections import OrderedDict
from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass
from time import perf_counter
from typing import Any

from .contraction import CertifiedResidual
from .vendor.loader import load_module


_DIAGONAL = frozenset({"Z", "CZ", "CCZ", "MCZ"})
_ARITY = {"H": 1, "X": 1, "CX": 2, "CNOT": 2, "SWAP": 2,
          "Z": 1, "CZ": 2, "CCZ": 3, "MCZ": None}


def _add_counter(target, key, amount):
    if target is None:
        return
    if isinstance(target, MutableMapping):
        target[key] = target.get(key, 0) + amount
    elif hasattr(target, key):
        setattr(target, key, getattr(target, key) + amount)


@dataclass(frozen=True)
class AlgebraWindow:
    """Verified full operator kernel for the indicated physical wires.

    For public input x and output y, let labels=P^T(x xor y). The replacement
    kernel has phase G(c, labels_private) + c dot labels_control and prefactor
    2^(-(len(wires)+r)/2). No internal variable is measured or sampled.
    """
    wires: tuple[int, ...]
    plan: Any
    diagonal_span: tuple[int, int]
    input_hadamards: tuple[int, ...]
    output_hadamards: tuple[int, ...]


class AlgebraRules:
    """Bounded, cached exact algebraic contractions and coherent replacements.

    ``rules(n, phase, stats)`` returns a ``CertifiedResidual`` for the shared
    engine, or None when this rule does not certify a result.  If d private
    dimensions are eliminated, Gap(f)=2**(d/2)*Gap(q).  The conditional q is
    evaluated by the same engine; no retained gap evaluator is called. All call and size
    limits apply before expensive discovery.  They are operation/size limits,
    not a hard wall-clock deadline or a bound on the recognizer's intermediate
    ANF allocations.  Timings include rejected attempts.
    """
    def __init__(self, max_variables=24, max_terms=6000, max_calls=16,
                 cache_size=128):
        for name, value in (("max_variables", max_variables),
                            ("max_terms", max_terms), ("max_calls", max_calls),
                            ("cache_size", cache_size)):
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        self.max_variables = max_variables
        self.max_terms = max_terms
        self.max_calls = max_calls
        self.cache_size = cache_size
        self.stats = {}
        self._calls = 0
        self._cache = OrderedDict()

    def _count(self, key, amount=1, stats=None):
        _add_counter(self.stats, key, amount)
        if stats is not self.stats:
            _add_counter(stats, key, amount)

    def _recognize(self, n, f, stats=None):
        if n > self.max_variables or len(f) > self.max_terms:
            self._count("algebra_skipped_size", stats=stats)
            return None
        if n < 3 or not any(t.bit_count() == 3 for t in f):
            return None  # The common engine evaluates quadratic phases directly.
        if any(t < 0 or t >> n or t.bit_count() > 3 for t in f):
            return None
        key = (n, tuple(sorted(f)))
        if key in self._cache:
            self._cache.move_to_end(key)
            self._count("algebra_cache_hits", stats=stats)
            return self._cache[key]
        if self._calls >= self.max_calls:
            self._count("algebra_skipped_calls", stats=stats)
            return None
        self._calls += 1
        self._count("algebra_attempts", stats=stats)
        started = perf_counter()
        try:
            plan = load_module("compiler").AlgebraIQPPlan(n, f)
        except ValueError:
            plan = None
            self._count("algebra_rejections", stats=stats)
        else:
            self._count("algebra_verified", stats=stats)
        finally:
            self._count("algebra_discovery_seconds", perf_counter() - started, stats)
        if self.cache_size:
            self._cache[key] = plan
            if len(self._cache) > self.cache_size:
                self._cache.popitem(last=False)
        return plan

    def __call__(self, n, phase: Mapping[int, int], stats=None):
        if type(n) is not int or n < 0:
            raise ValueError("invalid residual dimension")
        if n > self.max_variables or len(phase) > self.max_terms:
            self._count("algebra_skipped_size", stats=stats)
            return None
        f = set()
        for mask, coefficient in phase.items():
            if type(mask) is not int or mask < 0 or mask >> n:
                raise ValueError("invalid residual monomial")
            c = coefficient % 8
            if c not in (0, 4):
                return None
            if c == 4:
                f.add(mask)
        plan = self._recognize(n, f, stats)
        if plan is None:
            return None
        started = perf_counter()
        # The verified private Fourier contraction gives
        #   Gap(f)/2**n = Gap(q)/2**(r+d/2),  n=r+d.
        # Hence Gap(f)=2**(d/2)*Gap(q).  Return q without evaluating it;
        # its Gaussian elimination belongs to the shared engine/cache.
        if plan.d <= 0 or plan.d % 2 or not 0 <= plan.r < n:
            raise ArithmeticError("invalid private dimension in algebra certificate")
        residual = CertifiedResidual(1 << (plan.d // 2), plan.r,
                                     {m: 4 for m in plan.condition(0)})
        self._count("algebra_residual_construction_seconds", perf_counter() - started, stats)
        self._count("algebra_scalar_closures", stats=stats)
        self._count("algebra_residual_rewrites", stats=stats)
        return residual

    def discover_windows(self, n, gates, stats=None):
        """Return raw gates and disjoint certified H/diagonal/H replacements.

        This adapts the retained per-wire-history algorithm with size and call
        guards before discovery. Input wires may be entangled and may be reused.
        Shared boundary Hadamards can be consumed only once. A maximal diagonal
        interval is attempted as one candidate; failed intervals remain raw.
        """
        if type(n) is not int or n < 0:
            raise ValueError("invalid circuit dimension")
        gates = tuple(tuple(gate) for gate in gates)
        history = [[] for _ in range(n)]
        for position, gate in enumerate(gates):
            if not gate or gate[0] not in _ARITY:
                raise ValueError("unsupported gate in real recognition chunk")
            name, *wires = gate
            arity = _ARITY[name]
            if (not wires or (arity is not None and len(wires) != arity)
                    or len(set(wires)) != len(wires)
                    or any(type(q) is not int or q < 0 or q >= n for q in wires)):
                raise ValueError("invalid gate in recognition chunk")
            for q in wires:
                history[q].append(position)
        skipped, replacements = set(), {}
        i = 0
        while i < len(gates):
            if gates[i][0] not in _DIAGONAL:
                i += 1
                continue
            a = i
            while i < len(gates) and gates[i][0] in _DIAGONAL:
                i += 1
            b = i
            wires = tuple(sorted({q for gate in gates[a:b] for q in gate[1:]}))
            if len(wires) > self.max_variables or b - a > self.max_terms:
                self._count("algebra_skipped_size", stats=stats)
                continue
            before, after = [], []
            for q in wires:
                events = history[q]
                first, last = bisect_left(events, a), bisect_left(events, b)
                if first == 0 or last == len(events):
                    break
                left, right = events[first - 1], events[last]
                if (gates[left] != ("H", q) or gates[right] != ("H", q)
                        or left in skipped or right in skipped):
                    break
                before.append(left)
                after.append(right)
            else:
                index = {q: j for j, q in enumerate(wires)}
                f = set()
                for gate in gates[a:b]:
                    mask = sum(1 << index[q] for q in gate[1:])
                    f.symmetric_difference_update({mask})
                plan = self._recognize(len(wires), f, stats)
                if plan is None:
                    continue
                window = AlgebraWindow(wires, plan, (a, b), tuple(before), tuple(after))
                replacements[a] = (b, window)
                skipped.update(before)
                skipped.update(after)
                self._count("algebra_windows", stats=stats)
                self._count("algebra_window_path_reduction", len(wires) - plan.r, stats)
        ops, i = [], 0
        while i < len(gates):
            if i in skipped:
                i += 1
            elif i in replacements:
                i, window = replacements[i]
                ops.append(window)
            else:
                ops.append(gates[i])
                i += 1
        return ops


def discover_windows(n, gates, max_variables=24, max_terms=6000, stats=None,
                     max_calls=16, rules=None):
    """Convenience entry point; pass ``rules`` to reuse its cache and budget."""
    if rules is None:
        rules = AlgebraRules(max_variables=max_variables, max_terms=max_terms,
                             max_calls=max_calls)
    return rules.discover_windows(n, gates, stats)
