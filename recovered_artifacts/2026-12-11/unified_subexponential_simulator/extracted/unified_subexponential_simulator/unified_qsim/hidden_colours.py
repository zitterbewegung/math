"""Certified recovery and contraction of a hidden two-colour cubic layer.

The cubic Boolean coefficient on {i,j,k} is modelled as

    a_ijk = b XOR c_i XOR c_j XOR c_k XOR e_ijk.

Input coefficients use the common Z8 phase convention: a cubic Boolean one
is coefficient four. Other degrees are retained unchanged in the residual.
No colours, ordering, planted partition, or decomposition are supplied.

Recovery fixes c_0=0. For i>0, vote over pairs {t,v} disjoint from {0,i}
using a_itv XOR a_0tv. With D erroneous triples, at most D of the
M=binom(n-2,2) votes can be wrong for any i: every erroneous triple occurs
in at most one of those comparisons. Thus 2D<M suffices for every strict
majority to be correct. A second majority recovers b; the implementation
then recomputes all cubic residuals and certifies this same strict bound.
Ties and failures of the bound decline. The bound is sufficient, not an
optimal decoding radius or a claim about arbitrary cubic polynomials.

For selected counts h0,h1 in the recovered colour classes, the background
Boolean phase is

    b=0: h1*binom(h0,2) + binom(h1,3),
    b=1: binom(h0,3) + h0*binom(h1,2)                 (mod 2).

Both are 4-periodic in each count. Their exact DFT on Z4 x Z4 has at most
16 characters i**(k0*h0+k1*h1), each divided by 16. A character adds only
linear phase coefficients 2*k_c modulo eight, so it adds no graph edges.
``hidden_sum`` returns the original unnormalised sum, with exact integer
division by 16; circuit-level Hadamard normalisation remains the caller's.

Discovery and verification require O(n**3 + |P|) mask/ring operations,
including missing cubic coefficients. This is not a claim that finding an
optimal arbitrary hidden partition is easy. The work cap is checked before
enumeration; an optional cooperative cumulative-budget hook may raise.
Integer-mask bit costs and exact-integer bit costs are separate from this
operation count. Failed discovery and verification are charged in stats.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from itertools import combinations
from math import comb
from time import perf_counter

from .contraction import Cyclo, ZERO, add, mul, unit


@dataclass(frozen=True)
class HiddenColours:
    n: int
    colours: tuple[int, ...]
    cubic_bit: int
    residual: dict[int, int]
    modes: tuple[tuple[int, int, Cyclo], ...]
    defect_count: int
    discovery_work: int
    denominator: int = 16


def _increment(stats, key, amount=1):
    stats[key] = stats.get(key, 0) + amount


def _put(phase, mask, coefficient):
    coefficient = (phase.get(mask, 0) + coefficient) % 8
    if coefficient:
        phase[mask] = coefficient
    else:
        phase.pop(mask, None)


def _background_bit(h0, h1, cubic_bit):
    if cubic_bit:
        return (comb(h0, 3) + h0 * comb(h1, 2)) % 2
    return (h1 * comb(h0, 2) + comb(h1, 3)) % 2


def _modes(cubic_bit):
    modes = []
    for k0 in range(4):
        for k1 in range(4):
            coefficient = ZERO
            for h0 in range(4):
                for h1 in range(4):
                    power = 4 * _background_bit(h0, h1, cubic_bit)
                    coefficient = add(coefficient,
                                      unit(power - 2 * (k0 * h0 + k1 * h1)))
            if coefficient != ZERO:
                modes.append((k0, k1, coefficient))
    return tuple(modes)


def discover_hidden_colours(n, phase, *, stats=None, check_budget=None,
                            max_discovery_work=2_000_000):
    """Return a verified hidden-colour plan, or None on a local refusal.

    ``phase`` maps public n-bit monomial masks to integer coefficients modulo
    eight. Missing cubic coefficients are zero. Non-Boolean cubic phases
    decline. All noncubic phases, including constants, are preserved.
    ``check_budget`` is called cooperatively and its exceptions propagate.
    """
    if stats is None:
        stats = {}
    if type(max_discovery_work) is not int or max_discovery_work < 1:
        raise ValueError("max_discovery_work must be a positive integer")
    started, work = perf_counter(), 0
    _increment(stats, "hidden_colours_discovery_attempts")

    def decline(reason):
        _increment(stats, "hidden_colours_discovery_declines")
        stats["hidden_colours_decline_reason"] = reason
        return None

    def check():
        if check_budget is not None:
            check_budget()

    try:
        check()
        if type(n) is not int or n < 4 or not isinstance(phase, Mapping):
            return decline("unsupported dimension or phase mapping")
        pair_count = comb(n - 2, 2)
        triple_count = comb(n, 3)
        estimate = len(phase) + (n - 1) * pair_count + 2 * triple_count
        stats["hidden_colours_estimated_work"] = max(
            stats.get("hidden_colours_estimated_work", 0), estimate)
        if estimate > max_discovery_work:
            return decline("discovery work cap")

        normalized, cubic = {}, set()
        limit = 1 << n
        for mask, coefficient in phase.items():
            work += 1
            if (type(mask) is not int or mask < 0 or mask >= limit
                    or type(coefficient) is not int):
                return decline("invalid phase term")
            coefficient %= 8
            if coefficient:
                normalized[mask] = coefficient
            if mask.bit_count() == 3:
                if coefficient not in (0, 4):
                    return decline("non-Boolean cubic coefficient")
                if coefficient:
                    cubic.add(mask)
            if work % 256 == 0:
                check()

        colours = [0]
        bits = tuple(1 << i for i in range(n))
        for i in range(1, n):
            ones = 0
            available = (v for v in range(1, n) if v != i)
            for t, v in combinations(available, 2):
                pair = bits[t] | bits[v]
                ones += ((pair | bits[i]) in cubic) ^ ((pair | 1) in cubic)
                work += 1
            _increment(stats, "hidden_colours_pair_votes", pair_count)
            check()
            if 2 * ones == pair_count:
                return decline("tied colour vote")
            colours.append(int(2 * ones > pair_count))

        ones = 0
        for index, (i, j, k) in enumerate(combinations(range(n), 3), 1):
            mask = bits[i] | bits[j] | bits[k]
            ones += int(mask in cubic) ^ colours[i] ^ colours[j] ^ colours[k]
            work += 1
            if index % 256 == 0:
                check()
        _increment(stats, "hidden_colours_background_votes", triple_count)
        if 2 * ones == triple_count:
            return decline("tied background vote")
        cubic_bit = int(2 * ones > triple_count)

        residual, defects = dict(normalized), 0
        for index, (i, j, k) in enumerate(combinations(range(n), 3), 1):
            mask = bits[i] | bits[j] | bits[k]
            background = cubic_bit ^ colours[i] ^ colours[j] ^ colours[k]
            defects += int(mask in cubic) ^ background
            if background:
                _put(residual, mask, -4)
            work += 1
            if index % 256 == 0:
                check()
        _increment(stats, "hidden_colours_verified_triples", triple_count)
        if 2 * defects >= pair_count:
            return decline("strict sparse-defect certificate failed")

        modes = _modes(cubic_bit)
        check()
        _increment(stats, "hidden_colours_discoveries")
        stats["hidden_colours_defect_count"] = defects
        stats["hidden_colours_fourier_characters"] = len(modes)
        return HiddenColours(n, tuple(colours), cubic_bit, residual, modes,
                             defects, work)
    finally:
        _increment(stats, "hidden_colours_discovery_work", work)
        _increment(stats, "hidden_colours_discovery_seconds",
                   perf_counter() - started)


def hidden_sum(plan, evaluator, stats=None):
    """Contract a verified plan through at most 16 exact residual calls.

    The callback is ``evaluator(n, phase, stats) -> Cyclo | None``. A callback
    refusal returns None; cumulative resource exceptions propagate. Exact
    phases are added before any contraction, never sampled as a mixture.
    """
    if stats is None:
        stats = {}
    if not isinstance(plan, HiddenColours) or plan.denominator != 16:
        raise ValueError("expected a certified hidden-colour plan")
    _increment(stats, "hidden_colours_queries")
    grouped = {}
    for k0, k1, coefficient in plan.modes:
        phase = dict(plan.residual)
        for wire, colour in enumerate(plan.colours):
            _put(phase, 1 << wire, 2 * (k1 if colour else k0))
        key = tuple(sorted(phase.items()))
        grouped[key] = add(grouped.get(key, ZERO), coefficient)
    grouped = {key: value for key, value in grouped.items() if value != ZERO}
    _increment(stats, "hidden_colours_modes", len(grouped))
    total = ZERO
    for phase, coefficient in grouped.items():
        value = evaluator(plan.n, dict(phase), stats)
        if value is None:
            _increment(stats, "hidden_colours_declines")
            return None
        total = add(total, mul(coefficient, value))
    if any(value % 16 for value in total):
        raise ArithmeticError("hidden-colour Fourier numerator is not divisible by 16")
    _increment(stats, "hidden_colours_hits")
    return tuple(value // 16 for value in total)


__all__ = ["HiddenColours", "discover_hidden_colours", "hidden_sum"]
