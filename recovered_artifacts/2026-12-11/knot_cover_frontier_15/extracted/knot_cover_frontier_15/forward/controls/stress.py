"""Measure known same-braid controls around the 4096-symbol Artin action cutoff."""

import argparse
import json
import platform
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

from artin import action, artin_proof, inverse, reduced
from certify import evaluate, validate
from closure_normal import closure_proof, replay_normal
from decide import verify
from garside import _weight, equivalent
from simplify import normalize
from solver import replay


REPETITIONS = (3, 6, 9, 12, 24, 48, 96, 192)
CAP = 4096


def make_pair(m):
    """For 3 | m the prefix acts trivially on strand labels and the suffix is a 3-cycle."""
    prefix = [-2, 1] * m
    return [[3, prefix + [1, 2, 1, 1]], [3, prefix + [2, 1, 2, 1]]]


def inspect_cap(braid):
    """Instrument the baseline update and cross-check its outcome against the shipped action."""
    n, word = braid
    images = [[i + 1] for i in range(n)]
    for step, letter in enumerate(word, 1):
        i = abs(letter) - 1
        x, y = images[i:i + 2]
        if letter > 0:
            images[i:i + 2] = [reduced((x, y, inverse(x))), x]
        else:
            images[i:i + 2] = [y, reduced((inverse(y), x, y))]
        symbols = sum(map(len, images))
        if symbols > CAP:
            assert action(braid) is None
            return {"capped": True, "symbols_at_stop": symbols, "letters_processed": step}
    assert action(braid) == images
    return {"capped": False, "symbols_at_stop": sum(map(len, images)), "letters_processed": len(word)}


def measure(fn, repeats):
    samples = []
    for _ in range(repeats):
        _weight.cache_clear()
        start = time.perf_counter_ns()
        result = fn()
        samples.append(time.perf_counter_ns() - start)
    return result, {"median_ns": statistics.median(samples), "samples_ns": samples}


def bench_one(m, repeats):
    pair = make_pair(m)
    left, right = pair
    for braid in pair:
        validate(braid)
    assert normalize(left)[-1] != normalize(right)[-1]
    known = evaluate(pair, "moves", path=pair)
    cap_trace = [inspect_cap(braid) for braid in pair]
    times = {}
    raw, times["normal_form_pair_equality"] = measure(
        lambda: equivalent(3, left[1], right[1]), repeats)
    assert raw is True
    images, times["artin_both_actions"] = measure(
        lambda: [action(braid) for braid in pair], repeats)
    assert [im is None for im in images] == [trace["capped"] for trace in cap_trace]
    artin_cert, times["artin_certificate_discovery"] = measure(lambda: artin_proof(pair), repeats)
    assert (artin_cert is None) == any(trace["capped"] for trace in cap_trace)
    if artin_cert is not None:
        verdict, times["artin_certificate_replay"] = measure(lambda: replay(pair, artin_cert), repeats)
        assert verdict == "equivalent"
    else:
        times["artin_certificate_replay"] = None
    cert, times["normal_certificate_discovery_including_normalize"] = measure(
        lambda: closure_proof(pair, list(map(normalize, pair))), repeats)
    assert cert["method"] == "garside-closure" and cert["cuts"] == [0, 0]
    verdict, times["normal_certificate_replay"] = measure(lambda: replay_normal(pair, cert), repeats)
    assert verdict == "equivalent"
    verdict, times["supplied_one_move_certificate_replay"] = measure(lambda: verify(pair, known), repeats)
    assert verdict == "equivalent"
    return {
        "prefix_repetitions": m,
        "word_length_each": len(left[1]),
        "pair": pair,
        "known_relation_zero_based_offset": 2 * m,
        "expected": "equivalent",
        "input_closures_verified_as_knots": True,
        "old_greedy_endpoints_equal": False,
        "action_traces_left_right": cap_trace,
        "baseline_artin_certificate_found": artin_cert is not None,
        "normal_certificate_cuts": cert["cuts"],
        "normal_certificate_proper_factor_count": len(cert["form"][1]),
        "normal_replay_verdict": "equivalent",
        "one_move_replay_verdict": "equivalent",
        "timings": times,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("stress.json"))
    parser.add_argument("--repeats", type=int, default=11)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    rows = [bench_one(m, args.repeats) for m in REPETITIONS]
    result = {
        "classification": "constructed positive stress controls in a single B_3 family",
        "construction": "Common prefix [-2,1]^m followed by 1211 or 2121. Apply 121 = 212 once.",
        "clock": "perf_counter_ns for in-process single-pair operations, excluding imports and JSON I/O",
        "repeats_per_operation": args.repeats,
        "cache_policy": "The Garside simple-pair LRU is cleared outside each timed sample; within-pair reuse is allowed.",
        "stage_definitions": {
            "normal_form_pair_equality": "Two raw normal forms and their equality comparison.",
            "artin_both_actions": "Both old capped actions, even if the first caps.",
            "artin_certificate_discovery": "Unmodified Artin certificate builder; it skips the right word if the left caps.",
            "artin_certificate_replay": "Baseline solver replay with a precomputed certificate; null when discovery capped.",
            "normal_certificate_discovery_including_normalize": "Two greedy path normalizations and the new certificate stage. Omits all other portfolio stages.",
            "normal_certificate_replay": "Check the saved paths and independently recompute both normal forms with the same normal-form implementation.",
            "supplied_one_move_certificate_replay": "Baseline move verifier checks the explicit one-relation path supplied by construction.",
        },
        "python": sys.version,
        "platform": platform.platform(),
        "action_symbol_cap": CAP,
        "pairs": len(rows),
        "pairs_with_either_action_capped": sum(not row["baseline_artin_certificate_found"] for row in rows),
        "total_capped_individual_actions": sum(trace["capped"] for row in rows for trace in row["action_traces_left_right"]),
        "normal_certificates_replayed": len(rows),
        "rows": rows,
    }
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
