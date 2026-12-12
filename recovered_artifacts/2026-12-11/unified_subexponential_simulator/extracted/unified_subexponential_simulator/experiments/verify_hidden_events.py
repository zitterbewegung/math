"""Reproduce the exact 729-event hidden-colour integration check.

From the source-project root:

    PYTHONPATH=. python experiments/verify_hidden_events.py

With the wheel installed, this script also runs by absolute path under
``python -I`` from any working directory. It uses only the standard library
and the installed ``unified_qsim`` package; no test helper is imported.

The reference enumerates all 64 assignments of the six original Boolean
variables for each of 64 output strings. Squared Walsh amplitudes
are converted to Q(sqrt(2)) by an independent eight-residue autocorrelation,
without the simulator's amplitude, conjugation, or probability routines.
All 3**6 partial computational-basis events are then checked exactly.
"""
from fractions import Fraction
from itertools import combinations, product
import json
from random import Random

from unified_qsim.hidden_colours import discover_hidden_colours
from unified_qsim.weight_events import ColourEvents
from unified_qsim.width_elimination import WidthConfig, WidthEliminator


N = 6
SEED = 311
INPUT_STATE = 37


def public_phase():
    """Create a scrambled even-index-sum layer and one public-local defect."""
    permutation = list(range(N))
    Random(SEED).shuffle(permutation)
    phase = {}
    for i, j, k in combinations(range(N), 3):
        if (i + j + k) % 2 == 0:
            mask = ((1 << permutation[i]) | (1 << permutation[j])
                    | (1 << permutation[k]))
            phase[mask] = 4
    defect = (1 << 2) | (1 << 3) | (1 << 4)
    if defect in phase:
        del phase[defect]
    else:
        phase[defect] = 4
    phase[0] = 3
    for wire in range(N):
        phase[1 << wire] = (1 + 2 * wire) % 8
    return phase


def reference_probabilities(phase):
    """Return exact (rational, sqrt(2)-coefficient) pairs from Walsh sums."""
    probabilities = []
    denominator = 1 << (2 * N)
    for output in range(1 << N):
        residues = [0] * 8
        for x in range(1 << N):
            power = sum(coefficient for mask, coefficient in phase.items()
                        if x & mask == mask)
            power += 4 * ((x & (INPUT_STATE ^ output)).bit_count() % 2)
            residues[power % 8] += 1

        # |sum_r residues[r] omega**r|**2 = sum_k norm[k] omega**k.
        # The autocorrelation is even. Paired +/-i terms cancel, and the
        # +/-pi/4 and +/-3pi/4 pairs give sqrt(2)*(norm[1]-norm[3]).
        norm = [sum(residues[r] * residues[(r - k) % 8]
                    for r in range(8)) for k in range(8)]
        if any(norm[k] != norm[-k % 8] for k in range(8)):
            raise AssertionError("reference autocorrelation is not even")
        probabilities.append((Fraction(norm[0] - norm[4], denominator),
                              Fraction(norm[1] - norm[3], denominator)))

    total = tuple(sum((p[i] for p in probabilities), Fraction(0)) for i in (0, 1))
    if total != (Fraction(1), Fraction(0)):
        raise AssertionError(f"reference probabilities are not normalized: {total}")
    return probabilities


def main():
    phase = public_phase()
    plan = discover_hidden_colours(N, phase)
    if plan is None:
        raise AssertionError("the public phase did not receive a hidden-colour certificate")
    if plan.defect_count != 1:
        raise AssertionError(f"unexpected certified defect count: {plan.defect_count}")
    actual_events = ColourEvents(N, INPUT_STATE, plan)
    evaluate = WidthEliminator(WidthConfig(max_width=5, use_min_fill=False))
    probabilities = reference_probabilities(phase)

    checked, peak_modes = 0, 0
    for pattern in product((None, 0, 1), repeat=N):
        event = {wire: bit for wire, bit in enumerate(pattern) if bit is not None}
        matching = [p for output, p in enumerate(probabilities)
                    if all((output >> wire & 1) == bit for wire, bit in event.items())]
        expected = tuple(sum((p[i] for p in matching), Fraction(0)) for i in (0, 1))
        stats = {}
        result = actual_events.event(event, evaluate, stats)
        if result is None:
            raise AssertionError(f"the exact event route declined: {event}")
        if (result.a, result.b) != expected:
            raise AssertionError(f"event {event}: {(result.a, result.b)} != {expected}")
        peak_modes = max(peak_modes, stats.get("weight_iqp_event_modes", 0))
        checked += 1

    if checked != 729 or peak_modes != 36:
        raise AssertionError(f"unexpected check count or Fourier-pair peak: {checked}, {peak_modes}")
    print(json.dumps({
        "success": True,
        "qubits": N,
        "seed": SEED,
        "input_state": INPUT_STATE,
        "reference_outcomes": len(probabilities),
        "exact_events_checked": checked,
        "nonzero_fourier_characters": len(plan.modes),
        "mode_pair_peak": peak_modes,
        "certified_cubic_defects": plan.defect_count,
        "complex_unary_and_global_phases": True,
        "reference_normalization_exact": True,
        "irrational_reference_outcomes": sum(p[1] != 0 for p in probabilities),
        "detector_inputs": ["n", "public_phase"],
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
