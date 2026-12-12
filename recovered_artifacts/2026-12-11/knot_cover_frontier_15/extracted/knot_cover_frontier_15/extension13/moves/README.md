# Recovering positive matches from independent diagrams

The opt-in lookup runs the original positive prover. If it returns unknown, an extra search uses a bidirectional beam with 16 layers, width 8, one edge of dual-path slack, and at most one additional crossing per replacement. Each phase receives the requested wall-clock allowance. The overall cap per candidate is twice the requested allowance, including a fresh proof replay. The coloring and covering-group filters run before that cap.

From the release root, use a JSON braid of the form `[strands, signed_word]`.

```sh
python -m no_poly_table.search query.json --extra-bridge --seconds 1
```

The Python entry point is `KnotTable(extended=True).lookup(braid, seconds=1)`. The search uses only the two braids. Each positive witness specifies the oriented spherical diagrams and the bridge replaced at every step.

## The three previous misses

| Direct DT-to-Vogel query | Moves | Standalone discovery and replay | Independent graph replay |
|---|---:|---:|---:|
| 11a_311 | 13 | 0.493 s | 0.0060 s |
| 11a_230 | 12 | 0.549 s | 0.0062 s |
| 12a_279 | 15 | 0.367 s | 0.0068 s |

These timings come from the new search running first, before other beam settings. All three sign-negated alternatives exhausted the wider search. Each signed job received at most 58.5 seconds of search time with time left for verification. The input pairs, moves, and stage timings are in the six per-sign JSON files.

The separate graph checker obtains each braid endpoint directly from Spherogram. It reconstructs every intermediate diagram from its crossing rotations, verifies planarity and oriented traversal, then compares the rooted crossing-partner positions on the two open intervals obtained by cutting each bridge. It imports neither the original search nor its checker. The independent replay covers all 40 moves.

## Integrated benchmark

The first integrated run used one second per phase. It recovered all 24 archived transformed-braid controls and all 10 earlier independent-diagram controls. It verified an expected name for 10 of the 12 corrected Vogel queries, with one of the two signs matching per certified name. The full run includes all 24 signs. The two missed names were 12a_279 and 12n_595. Both proof stages reached timeouts on their direct presentations. The standalone timing above measures a separate run.

A separate budget comparison used three seconds per phase, up to six seconds per candidate, for the 34 earlier controls and all 24 corrected Vogel signs. All 34 controls and all 12 intended Vogel names received verified matches. Eleven direct presentations and one sign-negated presentation supplied the twelve positive certificates. The median complete lookup across the 24 signed presentations was 3.546 seconds. The full traces and proofs are stored in `integrated_three_seconds.json`.

The six new names were selected before examining their diagrams or running the solver. The selection sampled one reversible alternating and one reversible nonalternating knot for each of 10, 11 and 12 crossings using seed 91827463. All previously sampled names were excluded. Spherogram decoded each knot's published Hoste–Thistlethwaite alias, then produced a Vogel braid. Both signs entered lookup. Four of the six names received checked direct-sign matches across 12 signed queries. The other two names, 11a_84 and 11n_61, remained unknown in both signs. All 12 inputs retained their expected name in the candidate set. The saved corpus includes every proof, search outcome and timer.

```sh
python extension13/moves/explore.py --workers 3
python extension13/moves/audit.py
python extension13/moves/benchmark.py
python extension13/moves/benchmark.py --run --file /tmp/moves-integrated.json
python extension13/moves/benchmark.py --run --historical-only --seconds 3 --file /tmp/moves-historical-3s.json
```

The first two commands reproduce exploratory searches and their independent audit. The third replays saved integrated matches. Generating the independent queries requires the same pinned KnotInfo and Spherogram input packages as `no_poly_table/vogel.py`.
