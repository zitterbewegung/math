"""Detect symmetric ANF layers, then remove their global interactions by a cyclic DFT."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
from math import comb

from .contraction import ZERO, Cyclo, add, mul, unit


@dataclass
class WeightBackground:
    residual: dict[int, int]
    modes: tuple[tuple[int, Cyclo], ...]
    layer_coefficients: dict[int, int]
    denominator: int = 8


def split_background(n, phase):
    """Find strict-majority symmetric layers whose total phase is 8-periodic on 0..n.

    phase is a normalized public ANF; a missing coefficient is zero. A nonzero
    strict majority means enumerating its entire degree layer costs <2 times
    the number of present terms. Only degrees >=2 with at least four possible
    monomials are considered; singletons cannot add primal-graph edges.
    """
    histograms = defaultdict(Counter)
    for mask, coeff in phase.items():
        degree = mask.bit_count()
        if degree >= 2 and coeff % 8:
            histograms[degree][coeff % 8] += 1
    layers = {}
    for degree, counts in histograms.items():
        possibilities = comb(n, degree)
        coefficient, frequency = counts.most_common(1)[0]
        if possibilities >= 4 and 2 * frequency > possibilities:
            layers[degree] = coefficient
    if not layers:
        return None

    def symmetric_phase(weight):
        return sum(c * comb(weight, d) for d, c in layers.items()) % 8

    residues = [symmetric_phase(h) for h in range(8)]
    if any(symmetric_phase(h) != residues[h % 8] for h in range(8, n + 1)):
        return None
    modes = []
    for k in range(8):
        numerator = ZERO
        for h, value in enumerate(residues):
            numerator = add(numerator, unit(value - k * h))
        if numerator != ZERO:
            modes.append((k, numerator))
    residual = dict(phase)
    for degree, coefficient in layers.items():
        for positions in combinations(range(n), degree):
            mask = sum(1 << v for v in positions)
            difference = (residual.get(mask, 0) - coefficient) % 8
            if difference:
                residual[mask] = difference
            else:
                residual.pop(mask, None)
    return WeightBackground(residual, tuple(modes), layers)


def shift_weight(n, residual, k):
    """Multiply the phase factor by omega^(k times Hamming weight)."""
    row = dict(residual)
    if k % 8:
        for v in range(n):
            mask = 1 << v
            coeff = (row.get(mask, 0) + k) % 8
            if coeff:
                row[mask] = coeff
            else:
                row.pop(mask, None)
    return row


def weight_sum(n, background, evaluate, stats):
    total = ZERO
    for k, coefficient in background.modes:
        value = evaluate(n, shift_weight(n, background.residual, k), stats)
        if value is None:
            return None
        total = add(total, mul(coefficient, value))
    if any(z % background.denominator for z in total):
        raise ArithmeticError("Fourier numerator is not an integer multiple of the denominator")
    stats["weight_hits"] = stats.get("weight_hits", 0) + 1
    stats["weight_modes"] = stats.get("weight_modes", 0) + len(background.modes)
    return tuple(z // background.denominator for z in total)
