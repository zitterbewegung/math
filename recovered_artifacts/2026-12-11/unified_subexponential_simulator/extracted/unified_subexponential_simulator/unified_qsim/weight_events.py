"""Exact IQP amplitudes and marginals after symmetric-background removal.

For U=H^n D_P H^n, an event on k outputs leaves n+k path variables:
unmeasured ket/bra variables are shared and measured variables have two
adjacent copies. A one-class background needs at most 64 paired Fourier
contractions. The recovered Boolean two-class template needs at most 36. All returned
values are exact; a declined width evaluation returns None to the caller.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field, replace
from time import perf_counter

from .by_weight import WeightBackground, split_background, weight_sum
from .contraction import ZERO, add, conj, mul
from .ir import validate_gates
from .values import ExactReal, cyclotomic_real


def _put(phase, mask, coefficient):
    value = (phase.get(mask, 0) + coefficient) % 8
    if value:
        phase[mask] = value
    else:
        phase.pop(mask, None)


def _bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def _increment(stats, key, amount=1):
    stats[key] = stats.get(key, 0) + amount


class FourierEvents:
    """Computational-basis events from an exact sum of unary Fourier characters."""

    def _layout(self, measured):
        """Create adjacent ket/bra copies, sharing unobserved coordinates."""
        measured = tuple(sorted(measured))
        if measured in self._layouts:
            self._layouts.move_to_end(measured)
            return self._layouts[measured]
        measured_set = set(measured)
        ket, bra, variable = [], [], 0
        for wire in range(self.n):
            ket.append(1 << variable)
            variable += 1
            if wire in measured_set:
                bra.append(1 << variable)
                variable += 1
            else:
                bra.append(ket[-1])
        doubled = {}
        for monomial, coefficient in self.background.residual.items():
            a = sum(ket[i] for i in _bits(monomial))
            b = sum(bra[i] for i in _bits(monomial))
            _put(doubled, a, coefficient)
            _put(doubled, b, -coefficient)
        result = (variable, tuple(ket), tuple(bra), doubled)
        self._layouts[measured] = result
        if len(self._layouts) > 128:
            self._layouts.popitem(last=False)
        return result

    def event(self, event, evaluator, stats):
        """Return exact terminal event mass, using at most the squared Fourier mode count in calls.

        ``event`` maps physical wire indices to integer bits. The callback
        ``evaluator(n, phase, stats)`` handles width discovery, certification,
        contraction and its elapsed-time checks. A None result declines this
        accelerator without approximation. Cumulative BudgetExceeded errors
        propagate immediately; they are not route-local refusals.
        """
        if not hasattr(event, "items"):
            raise ValueError("IQP event must map wire indices to bits")
        event = dict(event)
        if any(type(wire) is not int or not 0 <= wire < self.n
               or type(bit) is not int or bit not in (0, 1)
               for wire, bit in event.items()):
            raise ValueError("invalid IQP event")
        _increment(stats, "weight_iqp_event_queries")
        if not event:
            _increment(stats, "weight_iqp_event_hits")
            return ExactReal(1)
        count, ket, bra, doubled = self._layout(event)
        base = dict(doubled)
        for wire, value in event.items():
            if value ^ (self.input_state >> wire & 1):
                _put(base, ket[wire], 4)
                _put(base, bra[wire], 4)

        # A mode pair contributes c_k*conj(c_l), and the bra phase is negated.
        # Merge equal residual phases before evaluating; never sample a mode.
        grouped = {}
        characters = self._characters()
        for ket_shifts, ck in characters:
            for bra_shifts, cl in characters:
                phase = dict(base)
                for a, b, k, ell in zip(ket, bra, ket_shifts, bra_shifts):
                    _put(phase, a, k)
                    _put(phase, b, -ell)
                key = tuple(sorted(phase.items()))
                grouped[key] = add(grouped.get(key, ZERO), mul(ck, conj(cl)))
        grouped = {key: coefficient for key, coefficient in grouped.items()
                   if coefficient != ZERO}
        _increment(stats, "weight_iqp_event_modes", len(grouped))
        stats["weight_iqp_event_peak_variables"] = max(
            stats.get("weight_iqp_event_peak_variables", 0), count)
        total = ZERO
        for key, coefficient in grouped.items():
            value = evaluator(count, dict(key), stats)
            if value is None:
                _increment(stats, "weight_iqp_event_declines")
                return None
            total = add(total, mul(coefficient, value))

        # Multiplying a ket and a bra Fourier coefficient squares the denominator.
        denominator = self.background.denominator
        if denominator <= 0 or denominator & (denominator - 1):
            raise ArithmeticError("the Fourier denominator must be a power of two")
        result = cyclotomic_real(total, self.n + len(event) + 2*(denominator.bit_length()-1))
        if result < 0 or result > 1:
            raise ArithmeticError("certified IQP event mass is outside [0,1]")
        _increment(stats, "weight_iqp_event_hits")
        return result


@dataclass
class WeightIQP(FourierEvents):
    n: int
    input_state: int
    phase: dict[int, int]
    background: WeightBackground
    preparation_seconds: float = 0.0
    # This caches remappings by observed-wire set, not probability values.
    # Prefix values are already cached by the common simulator query layer.
    _layouts: OrderedDict = field(default_factory=OrderedDict, repr=False)

    def scalar(self, outcome, evaluator, stats):
        """Return the unnormalized Walsh amplitude numerator, or None.

        The caller divides by 2**n, equivalently sqrt(2)**(2*n). The supplied
        evaluator must return exact cyclotomic integers for each residual.
        """
        if type(outcome) is not int or not 0 <= outcome < (1 << self.n):
            raise ValueError("invalid IQP output")
        _increment(stats, "weight_iqp_scalar_queries")
        residual = dict(self.background.residual)
        for wire in _bits(outcome ^ self.input_state):
            _put(residual, 1 << wire, 4)
        modified = replace(self.background, residual=residual)
        value = weight_sum(self.n, modified, evaluator, stats)
        if value is None:
            _increment(stats, "weight_iqp_scalar_declines")
        else:
            _increment(stats, "weight_iqp_scalar_hits")
        return value


    def _characters(self):
        return tuple(((k,) * self.n, coeff) for k, coeff in self.background.modes)


@dataclass
class ColourEvents(FourierEvents):
    n: int
    input_state: int
    background: object
    _layouts: OrderedDict = field(default_factory=OrderedDict, repr=False)

    def _characters(self):
        return tuple((tuple(2 * (b if colour else a) for colour in self.background.colours), coeff)
                     for a, b, coeff in self.background.modes)



def extract_iqp_phase(n, gates, input_state=0):
    """Recognize a complete chronological H layer, diagonal layer, H layer.

    A layer contains one H on every physical wire, in any order. The diagonal
    supports Z/S/SDG/T/TDG/CZ/CCZ/MCZ, including duplicates and cancellations.
    Unsupported or malformed shapes return None. No gate or dimension hint
    beyond the public circuit itself is supplied to background discovery.
    """
    if type(n) is not int or n < 1 or type(input_state) is not int:
        return None
    if not 0 <= input_state < (1 << n):
        return None
    try:
        gates = validate_gates(n, gates)
    except (TypeError, ValueError):
        return None
    if len(gates) < 2 * n:
        return None
    expected = set(range(n))
    first, last = gates[:n], gates[-n:]
    if (any(gate[0] != "H" for gate in first + last)
            or {gate[1] for gate in first} != expected
            or {gate[1] for gate in last} != expected):
        return None
    single = {"Z": 4, "S": 2, "SDG": 6, "T": 1, "TDG": 7}
    phase = {}
    for name, *wires in gates[n:-n]:
        if name in single:
            coefficient = single[name]
        elif name in {"CZ", "CCZ", "MCZ"}:
            coefficient = 4
        else:
            return None
        _put(phase, sum(1 << wire for wire in wires), coefficient)
    return phase


def compile_weight_iqp(n, gates, input_state=0):
    """Compile a verified weight-background plan from a complete public IQP tape."""
    started = perf_counter()
    phase = extract_iqp_phase(n, gates, input_state)
    if phase is None:
        return None
    background = split_background(n, phase)
    if background is None or background.denominator != 8 or len(background.modes) > 8:
        return None
    return WeightIQP(n, input_state, phase, background,
                     preparation_seconds=perf_counter() - started)


__all__ = ["WeightIQP", "compile_weight_iqp"]
