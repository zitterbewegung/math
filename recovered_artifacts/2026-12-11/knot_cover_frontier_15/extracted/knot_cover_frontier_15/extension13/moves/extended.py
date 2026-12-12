"""Optional extra positive search for arbitrary oriented knot closures."""
from time import monotonic
from no_poly_table import proof


def _search_extra(pair):
    witness = proof.search_bridge(pair, layers=16, width=8, slack=1, growth=1)
    if witness is None:
        return None
    return dict(pair=pair, method="diagram-bridge", verdict="equivalent", witness=witness)


def confirm(pair, seconds=1.0):
    """Allow one baseline budget and one extra budget, with fresh verification."""
    start = monotonic()
    overall_deadline = proof._deadline(start, seconds) + seconds
    original = proof.confirm(pair, seconds)
    if original["verdict"] == "equivalent":
        return original
    phase_start = monotonic()
    deadline = min(overall_deadline, phase_start + seconds)
    # Withhold 5% of this phase for the independent proof process.
    search_end = min(deadline, phase_start + 0.95*seconds)
    result = proof._run(_search_extra, search_end, pair)
    original["search_seconds"] += monotonic()-phase_start
    status = result["status"]
    candidate = result.get("result")
    detail = ("found" if candidate else "exhausted") if status=="complete" else status
    original["attempts"].append(dict(stage="deep-pickup", status=detail))
    if candidate is not None:
        replay_start = monotonic()
        checked = proof._checked(pair, candidate, deadline)
        original.update(checked,stage="deep-pickup")
        original["replay_seconds"] += monotonic()-replay_start
        if checked["status"] == "verified":
            original["certificate"] = candidate
    elif status == "timeout":
        original["status"] = "timeout"
    elif status == "error":
        original.update(status="error", reason=result.get("reason","extra worker failed"))
    original["wall_seconds"] = monotonic()-start
    return original
