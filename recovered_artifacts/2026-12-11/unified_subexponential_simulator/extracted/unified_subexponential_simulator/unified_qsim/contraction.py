"""Exact, compositional contraction of Boolean phase sums.

The sole mathematical object evaluated here is

    sum(x in {0,1}**n) omega ** P(x),    omega = exp(i*pi/4),

where ``P`` is a sparse multilinear polynomial modulo eight.  A monomial is
an integer variable bitmask; mask zero is the constant.  Every rewrite feeds
the same residual evaluator.  No rule chooses an independent simulator.

Results are four integers ``(a,b,c,d)`` denoting ``a+b*w+c*w**2+d*w**3``.
There is no floating-point arithmetic in the evaluator.  The supplied
``closure`` hook must itself verify any structural certificate before
returning an exact result, or return ``None`` when it cannot certify one.

The implementation has exponential worst-case complexity.  Its time limit
is cooperative: it is checked between operations and after closure calls;
it cannot interrupt arbitrary Python code inside a closure.
"""

from __future__ import annotations

from collections import OrderedDict
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import combinations
from math import comb
from numbers import Integral
from time import perf_counter
from typing import Callable, Mapping


Cyclo = tuple[int, int, int, int]
Phase = dict[int, int]
ZERO: Cyclo = (0, 0, 0, 0)
ONE: Cyclo = (1, 0, 0, 0)


class BudgetExceeded(RuntimeError):
    """An explicit resource refusal; no approximate result was returned."""


ResourceLimitError = BudgetExceeded


@dataclass(frozen=True)
class CertifiedResidual:
    """A verified integer multiple of one smaller shared phase sum.

    Certificate discovery belongs to the rule producing this object.  The
    engine validates dimensions and coefficients and performs all residual
    evaluation itself, under its existing cache and resource budgets.
    """
    coefficient: int
    n: int
    phase: Phase


def unit(exponent: int) -> Cyclo:
    """Return exactly ``omega**exponent``."""
    exponent %= 8
    values = [0, 0, 0, 0]
    values[exponent % 4] = 1 if exponent < 4 else -1
    return tuple(values)


def add(left: Cyclo, right: Cyclo) -> Cyclo:
    return tuple(a + b for a, b in zip(left, right))


def scale(value: Cyclo, integer: int) -> Cyclo:
    return tuple(integer * a for a in value)


def mul(left: Cyclo, right: Cyclo) -> Cyclo:
    """Multiply in Z[w]/(w**4+1)."""
    values = [0, 0, 0, 0]
    for i, a in enumerate(left):
        for j, b in enumerate(right):
            power = i + j
            values[power % 4] += a * b * (1 if power < 4 else -1)
    return tuple(values)


def rotate(value: Cyclo, exponent: int) -> Cyclo:
    return mul(value, unit(exponent))


def conj(value: Cyclo) -> Cyclo:
    result = ZERO
    for j, coefficient in enumerate(value):
        result = add(result, scale(unit(-j), coefficient))
    return result


def as_complex(value: Cyclo) -> complex:
    """Diagnostic conversion only; never used to obtain exact results."""
    from math import sqrt

    w = complex(1, 1) / sqrt(2)
    return sum(a * w**i for i, a in enumerate(value))


def _bits(mask: int):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def _put(phase: Phase, monomial: int, coefficient: int) -> None:
    coefficient = (phase.get(monomial, 0) + coefficient) % 8
    if coefficient:
        phase[monomial] = coefficient
    else:
        phase.pop(monomial, None)


def normalize(phase: Mapping[int, int]) -> Phase:
    result: Phase = {}
    for monomial, coefficient in phase.items():
        if not isinstance(monomial, Integral) or monomial < 0:
            raise ValueError("monomial masks must be nonnegative integers")
        if not isinstance(coefficient, Integral):
            raise ValueError("phase coefficients must be integers")
        _put(result, int(monomial), int(coefficient))
    return result


def add_phase(left: Mapping[int, int], right: Mapping[int, int],
              scale: int = 1) -> Phase:
    """Return ``left + scale*right`` modulo eight without mutating inputs."""
    result = normalize(left)
    for monomial, coefficient in normalize(right).items():
        _put(result, monomial, scale * coefficient)
    return result


def boolean_phase(affine_mask: int, bit: int = 0, coefficient: int = 1,
                  *, max_terms: int | None = 1_000_000) -> Phase:
    """Encode ``coefficient * (bit XOR parity(affine_mask))`` modulo eight.

    Variable IDs are unchanged.  The exact integer parity expansion has
    coefficient ``(-2)**(degree-1)``; modulo eight, degrees above three
    vanish.  A nonzero affine constant complements the parity polynomial.
    """
    if not isinstance(affine_mask, Integral) or affine_mask < 0:
        raise ValueError("affine_mask must be a nonnegative integer")
    if bit not in (0, 1):
        raise ValueError("affine constant must be zero or one")
    if not isinstance(coefficient, Integral):
        raise ValueError("phase coefficient must be an integer")
    coefficient %= 8
    if not coefficient:
        return {}
    variables = tuple(_bits(int(affine_mask)))
    coefficients = [(degree, coefficient * ((-2) ** (degree - 1))
                     * (-1 if bit else 1) % 8)
                    for degree in range(1, min(3, len(variables)) + 1)]
    count = int(bool(bit)) + sum(comb(len(variables), d)
                                 for d, c in coefficients if c)
    if max_terms is not None and count > max_terms:
        raise BudgetExceeded("affine phase expansion exceeds max_terms")
    result = {0: coefficient} if bit else {}
    for degree, value in coefficients:
        if value:
            for indices in combinations(variables, degree):
                result[sum(1 << i for i in indices)] = value
    return result


xor_phase = boolean_phase


def restrict(phase: Mapping[int, int], variable: int, bit: int) -> Phase:
    """Substitute one Boolean value; preserve every other variable ID."""
    if not isinstance(variable, Integral) or variable < 0:
        raise ValueError("variable must be a nonnegative integer")
    if bit not in (0, 1):
        raise ValueError("restricted bit must be zero or one")
    flag = 1 << int(variable)
    result: Phase = {}
    for monomial, coefficient in normalize(phase).items():
        if not monomial & flag:
            _put(result, monomial, coefficient)
        elif bit:
            _put(result, monomial ^ flag, coefficient)
    return result


def substitute_affine(phase: Mapping[int, int], variable: int,
                      affine_mask: int, bit: int = 0,
                      *, max_terms: int | None = 1_000_000) -> Phase:
    """Replace ``x_variable`` by an affine parity, preserving other IDs.

    The substituted mask cannot contain ``variable``.  Boolean identities
    ``x*x=x`` are applied while multiplying monomials, not afterward as an
    assumption.  In a term ``m*x``, variables already in ``m`` are first set
    to one inside the parity; this avoids unnecessary expansion.
    """
    if not isinstance(variable, Integral) or variable < 0:
        raise ValueError("variable must be a nonnegative integer")
    if not isinstance(affine_mask, Integral) or affine_mask < 0:
        raise ValueError("affine_mask must be a nonnegative integer")
    if bit not in (0, 1):
        raise ValueError("affine constant must be zero or one")
    flag = 1 << int(variable)
    if affine_mask & flag:
        raise ValueError("an affine substitution cannot contain its variable")
    result: Phase = {}
    for monomial, coefficient in normalize(phase).items():
        if not monomial & flag:
            _put(result, monomial, coefficient)
        else:
            other = monomial ^ flag
            constant = bit ^ ((affine_mask & other).bit_count() & 1)
            expansion = boolean_phase(affine_mask & ~other, constant,
                                      coefficient, max_terms=max_terms)
            for submonomial, subcoefficient in expansion.items():
                _put(result, other | submonomial, subcoefficient)
        if max_terms is not None and len(result) > max_terms:
            raise BudgetExceeded("affine substitution exceeds max_terms")
    return result


weighted_substitute = substitute_affine


@dataclass(frozen=True)
class Config:
    max_nodes: int = 1_000_000
    max_cache_entries: int = 50_000
    max_terms: int = 250_000
    max_seconds: float | None = None
    enable_components: bool = True
    enable_clifford: bool = True
    max_cache_terms: int = 1_000_000
    max_recursion_depth: int = 400

    def __post_init__(self):
        for name in ("max_nodes", "max_terms", "max_recursion_depth"):
            if not isinstance(getattr(self, name), int) or getattr(self, name) < 1:
                raise ValueError(f"{name} must be a positive integer")
        for name in ("max_cache_entries", "max_cache_terms"):
            if not isinstance(getattr(self, name), int) or getattr(self, name) < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        if self.max_seconds is not None and self.max_seconds <= 0:
            raise ValueError("max_seconds must be positive or None")


class Engine:
    """One exact recursive evaluator with reusable, bounded residual caching.

    Budgets and counters are cumulative over calls to ``sum`` on this
    instance.  Cache eviction affects performance only.  In contrast,
    exceeding work, term, recursion, or elapsed-active-time limits raises
    ``BudgetExceeded``.  A failed calculation never creates a cached answer
    for its unfinished residual.
    """

    def __init__(self, config: Config | None = None,
                 closure: Callable[[int, Phase, dict], Cyclo | CertifiedResidual | None] | None = None,
                 rewrite: Callable[[int, Phase, dict], list | None] | None = None):
        self.config = config if config is not None else Config()
        self.closure = closure
        self.rewrite = rewrite
        self.accelerator = None
        self.cache: OrderedDict[tuple, Cyclo] = OrderedDict()
        self._cache_terms = 0
        self._active_start: float | None = None
        self._elapsed = 0.0
        self.stats = {
            "queries": 0, "calls": 0, "nodes": 0, "cache_hits": 0,
            "cache_evictions": 0, "component_splits": 0,
            "component_factors": 0, "unused_variables": 0,
            "linear_eliminations": 0, "gaussian_eliminations": 0,
            "affine_constraints": 0, "branches": 0,
            "closure_calls": 0, "closure_hits": 0, "closure_residuals": 0,
            "rewrite_calls": 0, "rewrite_hits": 0,
            "rewrite_terms": 0, "rewrite_factors": 0,
            "zero_cancellations": 0, "phase_substitutions": 0,
            "canonicalizations": 0, "peak_terms": 0,
            "peak_variables": 0, "peak_cache_entries": 0,
            "peak_cache_terms": 0, "peak_recursion_depth": 0,
            "active_seconds": 0.0,
        }

    def sum(self, n: int, phase: Mapping[int, int]) -> Cyclo:
        if not isinstance(n, Integral) or n < 0:
            raise ValueError("number of variables must be a nonnegative integer")
        if self._active_start is not None:
            raise RuntimeError("Engine.sum is not reentrant")
        phase = normalize(phase)
        full = (1 << int(n)) - 1
        if any(monomial & ~full for monomial in phase):
            raise ValueError("phase contains a variable outside the declared range")
        self._check_terms(phase)
        self.stats["queries"] += 1
        with self.active_work():
            return self._evaluate(full, phase, 0)

    @contextmanager
    def active_work(self):
        """Charge all time spent in one public contraction to the shared clock."""
        if self._active_start is not None:
            raise RuntimeError("contraction work is not reentrant")
        self._active_start = perf_counter()
        try:
            self._check_deadline()
            yield
            self._check_deadline()
        finally:
            self._elapsed += perf_counter() - self._active_start
            self._active_start = None
            self.stats["active_seconds"] = self._elapsed

    def _check_deadline(self):
        if self.config.max_seconds is not None:
            running = (perf_counter() - self._active_start
                       if self._active_start is not None else 0.0)
            if self._elapsed + running > self.config.max_seconds:
                raise BudgetExceeded("cumulative active-time budget exceeded")

    def _tick(self):
        self._check_deadline()
        if self.stats["nodes"] >= self.config.max_nodes:
            raise BudgetExceeded("cumulative contraction-node budget exceeded")
        self.stats["nodes"] += 1

    def _check_terms(self, phase):
        if len(phase) > self.config.max_terms:
            raise BudgetExceeded("phase exceeds max_terms")
        self.stats["peak_terms"] = max(self.stats["peak_terms"], len(phase))

    def _canonical(self, free: int, phase: Phase):
        """Strip constants/unused variables and compact remaining IDs."""
        self._check_terms(phase)
        self._check_deadline()
        constant = phase.get(0, 0) % 8
        phase = {m: c % 8 for m, c in phase.items() if m and c % 8}
        active = 0
        for monomial in phase:
            active |= monomial
        if active & ~free:
            raise AssertionError("a residual mentions an eliminated variable")
        unused = (free & ~active).bit_count()
        self.stats["unused_variables"] += unused
        multiplier = scale(unit(constant), 1 << unused)
        n = active.bit_count()
        self.stats["peak_variables"] = max(self.stats["peak_variables"], n)
        if active != (1 << n) - 1:
            indices = {old: new for new, old in enumerate(_bits(active))}
            phase = {sum(1 << indices[i] for i in _bits(m)): c
                     for m, c in phase.items()}
            self.stats["canonicalizations"] += 1
        return n, phase, multiplier

    def _cache_put(self, key, value):
        capacity = self.config.max_cache_entries
        size = len(key)
        if not capacity or size > self.config.max_cache_terms:
            return
        if key in self.cache:
            self.cache.move_to_end(key)
            return
        while self.cache and (len(self.cache) >= capacity or
                              self._cache_terms + size > self.config.max_cache_terms):
            old, _ = self.cache.popitem(last=False)
            self._cache_terms -= len(old)
            self.stats["cache_evictions"] += 1
        self.cache[key] = value
        self._cache_terms += size
        self.stats["peak_cache_entries"] = max(self.stats["peak_cache_entries"],
                                                 len(self.cache))
        self.stats["peak_cache_terms"] = max(self.stats["peak_cache_terms"],
                                               self._cache_terms)

    def _evaluate(self, free: int, phase: Phase, depth: int) -> Cyclo:
        self._check_deadline()
        if depth > self.config.max_recursion_depth:
            raise BudgetExceeded("contraction recursion-depth budget exceeded")
        self.stats["peak_recursion_depth"] = max(self.stats["peak_recursion_depth"], depth)
        self.stats["calls"] += 1
        n, phase, multiplier = self._canonical(free, phase)
        if not phase:
            return multiplier
        key = tuple(sorted(phase.items()))
        if key in self.cache:
            self.stats["cache_hits"] += 1
            value = self.cache[key]
            self.cache.move_to_end(key)
            return mul(multiplier, value)
        value = None
        if depth == 0 and self.accelerator is not None:
            value = self.accelerator(n, phase, self.stats)
        if value is None:
            value = self._compute(n, phase, depth)
        self._cache_put(key, value)
        return mul(multiplier, value)

    @staticmethod
    def _components(n: int, phase: Phase):
        parent = list(range(n))

        def find(v):
            while parent[v] != v:
                parent[v] = parent[parent[v]]
                v = parent[v]
            return v

        for monomial in phase:
            first, *rest = _bits(monomial)
            root = find(first)
            for v in rest:
                parent[find(v)] = root
        masks = {}
        polynomials = {}
        for v in range(n):
            root = find(v)
            masks[root] = masks.get(root, 0) | (1 << v)
        for monomial, coefficient in phase.items():
            root = find((monomial & -monomial).bit_length() - 1)
            polynomials.setdefault(root, {})[monomial] = coefficient
        return [(masks[r], polynomials[r]) for r in sorted(masks)]

    @staticmethod
    def _star(n: int, phase: Phase):
        """Find an isolated linear or exactly eliminable Clifford star."""
        eligible = [True] * n
        neighbors = [0] * n
        occurrences = [0] * n
        for monomial, coefficient in phase.items():
            variables = tuple(_bits(monomial))
            for v in variables:
                occurrences[v] += 1
            if len(variables) == 2 and coefficient == 4:
                a, b = variables
                neighbors[a] |= 1 << b
                neighbors[b] |= 1 << a
            elif len(variables) > 1:
                for v in variables:
                    eligible[v] = False
        choices = []
        for v in range(n):
            a = phase.get(1 << v, 0)
            if eligible[v] and (not neighbors[v] or a % 2 == 0):
                choices.append((neighbors[v].bit_count(), a % 4 != 0, v))
        if not choices:
            return None
        _, _, v = min(choices)
        return v, phase.get(1 << v, 0), neighbors[v], occurrences

    @staticmethod
    def _branch_variable(n: int, phase: Phase):
        scores = [0] * n
        occurrences = [0] * n
        for monomial, coefficient in phase.items():
            degree = monomial.bit_count()
            weight = max(1, degree - 1) * (2 if coefficient % 2 else 1)
            for v in _bits(monomial):
                scores[v] += weight
                occurrences[v] += 1
        return max(range(n), key=lambda v: (scores[v], occurrences[v], -v))

    def _compute(self, n: int, phase: Phase, depth: int) -> Cyclo:
        multiplier = ONE
        # Clifford/linear elimination is iterative, so large easy instances
        # do not consume Python recursion depth merely by losing variables.
        while phase:
            self._tick()
            self._check_terms(phase)
            full = (1 << n) - 1
            if self.config.enable_components:
                components = self._components(n, phase)
                if len(components) > 1:
                    self.stats["component_splits"] += 1
                    self.stats["component_factors"] += len(components)
                    value = ONE
                    for mask, component in components:
                        value = mul(value, self._evaluate(mask, component, depth + 1))
                        if value == ZERO:
                            self.stats["zero_cancellations"] += 1
                            return ZERO
                    return mul(multiplier, value)

            star = self._star(n, phase) if self.config.enable_clifford else None
            if star is not None:
                v, a, neighbors, occurrences = star
                flag = 1 << v
                rest = {m: c for m, c in phase.items() if not m & flag}
                free = full ^ flag
                if not neighbors:
                    self.stats["linear_eliminations"] += 1
                    factor = add(ONE, unit(a))
                    if factor == ZERO:
                        self.stats["zero_cancellations"] += 1
                        return ZERO
                    multiplier = mul(multiplier, factor)
                elif a in (0, 4):
                    self.stats["affine_constraints"] += 1
                    self.stats["phase_substitutions"] += 1
                    pivot = min(_bits(neighbors), key=lambda j: (occurrences[j], j))
                    pivot_flag = 1 << pivot
                    rest = substitute_affine(rest, pivot, neighbors ^ pivot_flag,
                                             a // 4, max_terms=self.config.max_terms)
                    free ^= pivot_flag
                    multiplier = scale(multiplier, 2)
                else:
                    assert a in (2, 6)
                    self.stats["gaussian_eliminations"] += 1
                    factor = add(ONE, unit(a))
                    multiplier = mul(multiplier, factor)
                    rest = add_phase(rest, boolean_phase(neighbors, 0, -a,
                                                         max_terms=self.config.max_terms))
                n, phase, extra = self._canonical(free, rest)
                multiplier = mul(multiplier, extra)
                continue

            if self.rewrite is not None:
                self.stats["rewrite_calls"] += 1
                reduction = self.rewrite(n, dict(phase), self.stats)
                self._check_deadline()
                if reduction is not None:
                    # The contract is an exact sum of integer-weighted
                    # products of smaller phase sums.  Validate the entire
                    # reduction before evaluating any of its children.
                    if not isinstance(reduction, (list, tuple)):
                        raise TypeError("rewrite must return a term list or None")
                    prepared = []
                    for term in reduction:
                        if not isinstance(term, (list, tuple)) or len(term) != 2:
                            raise TypeError("rewrite terms must be (integer, factors)")
                        coefficient, factors = term
                        if not isinstance(coefficient, Integral):
                            raise TypeError("rewrite coefficient must be an integer")
                        if not isinstance(factors, (list, tuple)):
                            raise TypeError("rewrite factors must be a list")
                        children = []
                        for child in factors:
                            if not isinstance(child, (list, tuple)) or len(child) != 2:
                                raise TypeError("rewrite factors must be (n, phase)")
                            child_n, child_phase = child
                            if not isinstance(child_n, Integral) or not 0 <= child_n < n:
                                raise ValueError("rewrite children must have fewer variables")
                            child_phase = normalize(child_phase)
                            child_mask = (1 << int(child_n)) - 1
                            if any(m & ~child_mask for m in child_phase):
                                raise ValueError("rewrite child contains an out-of-range variable")
                            self._check_terms(child_phase)
                            children.append((child_mask, child_phase))
                        prepared.append((int(coefficient), children))
                    self.stats["rewrite_hits"] += 1
                    self.stats["rewrite_terms"] += len(prepared)
                    self.stats["rewrite_factors"] += sum(len(f) for _, f in prepared)
                    total = ZERO
                    for coefficient, factors in prepared:
                        if not coefficient:
                            continue
                        value = scale(ONE, coefficient)
                        for child_mask, child_phase in factors:
                            value = mul(value, self._evaluate(child_mask, child_phase,
                                                              depth + 1))
                            if value == ZERO:
                                break
                        total = add(total, value)
                    return mul(multiplier, total)

            if self.closure is not None:
                self.stats["closure_calls"] += 1
                closed = self.closure(n, dict(phase), self.stats)
                self._check_deadline()
                if closed is not None:
                    if isinstance(closed, CertifiedResidual):
                        if not isinstance(closed.coefficient, Integral):
                            raise TypeError("certified residual coefficient must be an integer")
                        if not isinstance(closed.n, Integral) or not 0 <= closed.n < n:
                            raise ValueError("certified residual must have fewer variables")
                        child_phase = normalize(closed.phase)
                        child_mask = (1 << int(closed.n)) - 1
                        if any(m & ~child_mask for m in child_phase):
                            raise ValueError("certified residual contains an out-of-range variable")
                        self._check_terms(child_phase)
                        self.stats["closure_hits"] += 1
                        self.stats["closure_residuals"] += 1
                        residual_value = self._evaluate(child_mask, child_phase, depth + 1)
                        return mul(multiplier, scale(residual_value, int(closed.coefficient)))
                    if (not isinstance(closed, (tuple, list)) or len(closed) != 4
                            or not all(isinstance(c, Integral) for c in closed)):
                        raise TypeError("closure must return CertifiedResidual, four exact integers, or None")
                    self.stats["closure_hits"] += 1
                    return mul(multiplier, tuple(int(c) for c in closed))

            self.stats["branches"] += 1
            v = self._branch_variable(n, phase)
            free = full ^ (1 << v)
            low = self._evaluate(free, restrict(phase, v, 0), depth + 1)
            high = self._evaluate(free, restrict(phase, v, 1), depth + 1)
            return mul(multiplier, add(low, high))
        return multiplier


# Descriptive aliases for callers that prefer explicit ring-operation names.
cyclo_add = add
cyclo_mul = mul
cyclo_conj = conj
cyclo_scale = scale
cyclo_rotate = rotate

