"""Optional cross-check against independently assembled Spherogram diagrams and HFK.

Requires spherogram==2.4.1 and knot_floer_homology==1.2.2.
Use --cases and --proofs to specify the originals and positive JSONL file.
"""
import argparse
import json
from importlib.metadata import version
from pathlib import Path

from knot_floer_homology import pd_to_hfk
from spherogram import Crossing, Link

from bridge_check import braid_diagram, canonical


def oriented_visits(link):
    if len(link.link_components) != 1:
        raise ValueError("expected one oriented component")
    component = link.link_components[0]
    indices = {x: i for i, x in enumerate(link.crossings)}
    return canonical(4 * indices[t.crossing] + 2 * int(t.is_over_crossing()) +
                     int(t.crossing.sign == 1) for t in component)


def sphere_link(word):
    crossings = {}
    traversal = []
    for x in word:
        idx, over, positive = x >> 2, bool(x & 2), bool(x & 1)
        if idx not in crossings:
            crossings[idx] = Crossing(idx)
        c = crossings[idx]
        tail = (3 if positive else 1) if over else 0
        c.make_tail(tail)
        traversal.append((c, tail))
    for j, (c, tail) in enumerate(traversal):
        c[(tail + 2) % 4] = traversal[(j + 1) % len(traversal)]
    for c in crossings.values():
        c.orient()
    return Link(list(crossings.values()), check_planarity=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", required=True)
    parser.add_argument("--proofs", required=True)
    args = parser.parse_args()
    rows = {r["id"]: r for r in json.loads(Path(args.cases).read_text())}
    endpoint_count = 0
    for r in rows.values():
        for b in r["pair"]:
            assert braid_diagram(b) == oriented_visits(Link(braid_closure=b[1]))
            endpoint_count += 1
    proofs = [json.loads(s) for s in Path(args.proofs).read_text().splitlines()]
    intermediate_count = 0
    for proof in proofs:
        if not proof["verified"]:
            continue
        a, b = rows[proof["id"]]["pair"]
        hfk = pd_to_hfk(Link(braid_closure=a[1]).PD_code())["ranks"]
        assert hfk == pd_to_hfk(Link(braid_closure=b[1]).PD_code())["ranks"]
        for w in proof["certificate"]["intermediate"]:
            link = sphere_link(w)
            assert oriented_visits(link) == canonical(w)
            assert hfk == pd_to_hfk(link.PD_code())["ranks"]
            intermediate_count += 1
    print(json.dumps({
        "spherogram": version("spherogram"),
        "knot_floer_homology": version("knot_floer_homology"),
        "braid_endpoints_oriented_traversal_matched": endpoint_count,
        "intermediate_orientation_planarity_and_floer_matches": intermediate_count,
        "positive_pairs_with_matching_floer_ranks": sum(p["verified"] for p in proofs),
    }, indent=2))


if __name__ == "__main__":
    main()
