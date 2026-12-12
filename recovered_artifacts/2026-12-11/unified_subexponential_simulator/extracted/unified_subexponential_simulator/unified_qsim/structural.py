"""Certified algebraic rewrites into the shared phase-sum evaluator.

These rules accept only real sign phases of Boolean degree at most three.
They reuse the retained exact GF(2) primitives, but never invoke a retained
gap evaluator or a separate simulator.  Their output is a list of terms
``(integer_coefficient, [(child_n, child_phase), ...])`` denoting a sum of
products of smaller phase sums.  ``None`` declines a rewrite; ``[]`` means
the exact value is zero.

The balanced cut is a heuristic candidate, not an optimal layout theorem.
Input-size and cross-rank bounds keep discovery deliberately limited.
"""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter

from .vendor.loader import load_module


@dataclass(frozen=True)
class StructuralRules:
    enable_radical: bool = True
    enable_cuts: bool = True
    max_cut_rank: int = 3
    max_variables: int = 96
    max_terms: int = 250_000

    def __post_init__(self):
        for name in ("max_cut_rank", "max_variables"):
            if not isinstance(getattr(self, name), int) or getattr(self, name) < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        if not isinstance(self.max_terms, int) or self.max_terms < 1:
            raise ValueError("max_terms must be a positive integer")

    def __call__(self, n, phase, stats):
        defaults = {
            "structural_calls": 0, "structural_discovery_seconds": 0.0,
            "structural_skipped_size": 0, "structural_rejected_terms": 0,
            "radical_attempts": 0, "radical_dimension_max": 0,
            "radical_pinned_directions": 0, "radical_reductions": 0,
            "radical_zero_reductions": 0, "cut_attempts": 0,
            "cut_reductions": 0, "cut_sectors": 0, "max_cut_rank": 0,
        }
        for key, value in defaults.items():
            stats.setdefault(key, value)
        stats["structural_calls"] += 1
        started = perf_counter()
        try:
            if n > self.max_variables or len(phase) > self.max_terms:
                stats["structural_skipped_size"] += 1
                return None
            if (not n or any(c % 8 != 4 or m.bit_count() > 3
                             for m, c in phase.items())):
                return None
            f = set(phase)
            algebra = load_module("algebra")
            if self.enable_radical:
                stats["radical_attempts"] += 1
                radical = algebra.cubic_radical(f, n)
                stats["radical_dimension_max"] = max(stats["radical_dimension_max"],
                                                       len(radical))
                if radical:
                    isotropic = algebra.isotropic(f, radical)
                    result = algebra.pin(f, n, isotropic)
                    if result is None:
                        stats["radical_reductions"] += 1
                        stats["radical_zero_reductions"] += 1
                        stats["radical_pinned_directions"] += len(isotropic)
                        return []
                    coefficient, residual, child_n = result
                    if len(residual) <= self.max_terms and child_n < n:
                        stats["radical_reductions"] += 1
                        stats["radical_pinned_directions"] += len(isotropic)
                        return [(coefficient, [(child_n, {m: 4 for m in residual})])]
                    stats["structural_rejected_terms"] += 1
            if self.enable_cuts:
                return self._cut(algebra, f, n, stats)
            return None
        finally:
            stats["structural_discovery_seconds"] += perf_counter() - started

    def _cut(self, algebra, f, n, stats):
        groups = algebra.cubic_components(f, n)
        if len(groups) < 2:
            return None
        stats["cut_attempts"] += 1
        groups.sort(key=lambda g: (-len(g), tuple(g)))
        left, right = [], []
        for group in groups:
            (left if len(left) <= len(right) else right).extend(group)
        if not left or not right:
            return None
        lmask = sum(1 << i for i in left)
        rmask = ((1 << n) - 1) ^ lmask
        lindex = {v: i for i, v in enumerate(left)}
        rindex = {v: i for i, v in enumerate(right)}
        fl, fr = set(), set()
        rows = [0] * len(right)
        for monomial in f:
            if not monomial & ~lmask:
                fl.add(sum(1 << lindex[i] for i in algebra.bits(monomial)))
            elif not monomial & ~rmask:
                fr.add(sum(1 << rindex[i] for i in algebra.bits(monomial)))
            else:
                # Cubic connectivity guarantees every crossing term is
                # quadratic; reject defensively if this invariant fails.
                if monomial.bit_count() != 2:
                    return None
                i = next(algebra.bits(monomial & lmask))
                j = next(algebra.bits(monomial & rmask))
                rows[rindex[j]] ^= 1 << lindex[i]
        basis, pivots = [], {}
        for row in rows:
            reduced = row
            while reduced and reduced.bit_length() - 1 in pivots:
                reduced ^= pivots[reduced.bit_length() - 1]
            if reduced:
                pivots[reduced.bit_length() - 1] = reduced
                basis.append(reduced)
                if len(basis) > self.max_cut_rank:
                    return None
        rank = len(basis)
        coefficients = [algebra.coordinates(basis, row) for row in rows]
        terms = []
        for label in range(1 << rank):
            solution = algebra.solve(basis, [(label >> i) & 1 for i in range(rank)],
                                     len(left))
            if solution is None:
                raise AssertionError("independent cross-cut labels must be solvable")
            offset, columns = solution
            gl = algebra.restrict(fl, len(left), offset, columns)
            gr = fr.copy()
            for i, row in enumerate(coefficients):
                if algebra.parity(row & label):
                    gr.symmetric_difference_update({1 << i})
            if len(gl) > self.max_terms or len(gr) > self.max_terms:
                stats["structural_rejected_terms"] += 1
                return None
            terms.append((1, [(len(columns), {m: 4 for m in gl}),
                              (len(right), {m: 4 for m in gr})]))
        stats["cut_reductions"] += 1
        stats["cut_sectors"] += len(terms)
        stats["max_cut_rank"] = max(stats["max_cut_rank"], rank)
        return terms

