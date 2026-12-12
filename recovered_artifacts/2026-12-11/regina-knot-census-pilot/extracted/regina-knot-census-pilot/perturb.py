"""Seeded, equivalence-preserving classical Reidemeister perturbations.

All move certificates use Regina's Jenkins serialization, which retains the
indexed diagram data needed to replay strand IDs. Certificates are checked
against Regina's implementation of the individual local moves.
"""

from __future__ import annotations

import random
from typing import Any

import regina


def _copy_start(start: regina.Link | str) -> regina.Link:
    if isinstance(start, str):
        return regina.Link.fromJenkins(start)
    return regina.Link(start, False)


def _apply(link: regina.Link, kind: str, parameters: dict[str, int]) -> bool:
    """Apply one validated move, rejecting invalid strand IDs safely."""
    strand_keys = {"r1": ("arc",), "r2": ("upper", "lower"), "r3": ("arc",)}
    if kind not in strand_keys:
        raise ValueError(f"Unsupported move kind {kind!r}")
    for key in strand_keys[kind]:
        index = parameters[key]
        if not isinstance(index, int) or not -1 <= index < 2 * link.size():
            raise ValueError(f"Invalid strand ID {index!r}")
    side_keys = ("upper_side", "lower_side") if kind == "r2" else ("side",)
    if any(parameters[key] not in (0, 1) for key in side_keys):
        raise ValueError("Move sides must be zero or one")
    if kind == "r1":
        if parameters["sign"] not in (-1, 1):
            raise ValueError("Crossing sign must be minus one or plus one")
        return link.r1(link.strand(parameters["arc"]), parameters["side"], parameters["sign"])
    if kind == "r2":
        return link.r2(
            link.strand(parameters["upper"]), parameters["upper_side"],
            link.strand(parameters["lower"]), parameters["lower_side"],
        )
    return link.r3(link.strand(parameters["arc"]), parameters["side"])


def _record_attempt(link: regina.Link, moves: list[dict[str, Any]],
                    kind: str, parameters: dict[str, int]) -> bool:
    before = link.jenkins()
    before_crossings = link.size()
    if not _apply(link, kind, parameters):
        return False
    moves.append({
        "kind": kind,
        "parameters": parameters,
        "before": before,
        "after": link.jenkins(),
        "before_crossings": before_crossings,
        "after_crossings": link.size(),
    })
    return True


def perturb(link: regina.Link, seed: int, rounds: int = 2
            ) -> tuple[regina.Link, list[dict[str, Any]]]:
    """Return a copied diagram and a replayable successful-move history.

    Add exactly one R1 twist, then attempt one R2 insertion and one R3 move
    per round, with at most 25 random legal-location trials for each. A
    missing legal move is skipped and is visible in the successful-move
    history. The seed controls every location, side, and crossing sign.
    """
    if rounds < 0:
        raise ValueError("rounds must be nonnegative")
    if link.countComponents() != 1 or link.virtualGenus() != 0:
        raise ValueError("perturb requires a single classical knot")
    result = regina.Link(link, False)
    rng = random.Random(seed)
    moves: list[dict[str, Any]] = []
    arc = rng.randrange(2 * result.size()) if result.size() else -1
    inserted = _record_attempt(result, moves, "r1", {
        "arc": arc, "side": rng.randrange(2), "sign": rng.choice((-1, 1)),
    })
    if not inserted:
        raise RuntimeError("R1 insertion unexpectedly failed")
    for _ in range(rounds):
        for _ in range(25):
            parameters = {
                "upper": rng.randrange(2 * result.size()),
                "lower": rng.randrange(2 * result.size()),
                "upper_side": rng.randrange(2),
                "lower_side": rng.randrange(2),
            }
            if _record_attempt(result, moves, "r2", parameters):
                break
        for _ in range(25):
            parameters = {"arc": rng.randrange(2 * result.size()), "side": rng.randrange(2)}
            if _record_attempt(result, moves, "r3", parameters):
                break
    return result, moves


def replay(start: regina.Link | str, moves: list[dict[str, Any]],
           expected_end: regina.Link | str | None = None) -> bool:
    """Verify every logged local move and every exact intermediate state.

    Return True on success. Raise ValueError on an invalid or tampered
    certificate. This trusts Regina's local move implementation and does
    not infer equivalence from matching invariant values. When expected_end
    is supplied, also bind the certificate to that exact indexed diagram.
    """
    current = _copy_start(start)
    try:
        for step, move in enumerate(moves):
            if current.jenkins() != move["before"]:
                raise ValueError(f"Move {step}: initial diagram mismatch")
            if current.size() != move["before_crossings"]:
                raise ValueError(f"Move {step}: initial crossing count mismatch")
            if not _apply(current, move["kind"], move["parameters"]):
                raise ValueError(f"Move {step}: local move rejected")
            if current.jenkins() != move["after"]:
                raise ValueError(f"Move {step}: resulting diagram mismatch")
            if current.size() != move["after_crossings"]:
                raise ValueError(f"Move {step}: resulting crossing count mismatch")
    except (KeyError, TypeError, IndexError) as error:
        raise ValueError("Malformed move certificate") from error
    if expected_end is not None:
        endpoint = _copy_start(expected_end)
        if current.jenkins() != endpoint.jenkins():
            raise ValueError("Final diagram does not match the expected endpoint")
    return True
