# Unequal-width algebraic certificates

The six Vogel/Gittings pairs with unequal strand counts in the independent-positive stratum all have explicit oriented closure-equivalence certificates. The benchmark feeds the two original braids to each search. The knot label selects the benchmark row and plays no role in evaluating a move.

## Replay

From the archive root, with the benchmark panel at `forward/data/combined.json`, use:

```bash
python recovery/markov/supplement.py forward/data/combined.json
python recovery/markov/test_supplement.py forward/data/combined.json
```

The first command verifies the six saved witnesses in `certificates.json` and prints median replay time over five repetitions. The second checks rejection after changing an input, an endpoint, a rewrite, or a conjugator as applicable. The API `recovery.markov.supplement.replay(pair, certificate)` returns `equivalent` on success. These checks use Python’s standard library. Source and command paths assume the archive retains the `recovery` and `forward` directories.

## Discovery

The first search explores two frontiers ordered by width and word length. It applies a non-length-increasing signed Artin relation, a commuting relation, free cancellation, an outer exchange, or an outer destabilization. Every step records an optional generator-index reflection and a cyclic cut. A meet gives two explicit paths to a common word. At a per-side cap of 3,500 expansions, this found four pairs. Raising the cap to 140,000 for the two misses recovered 7_4 after 42,402 larger-side expansions. The 7_2 search still missed. The observed search times and both endpoint counts are retained in `words.json` and `deep.json`.

```bash
python recovery/markov/word_search.py forward/data/combined.json words.json --limit 3500
python recovery/markov/word_search.py forward/data/combined.json deep.json --ids pos-7_2 pos-7_4 --limit 140000
```

The hybrid search was developed after inspecting these misses. It explores reductions of the wider braid using a fixed ordering on width, length, outer-generator count and adjacent-letter variation. When both widths agree and the reduced word has at most as many letters as the original narrower word, it tries one signed stabilization on each side. Before a stabilization it permits a cyclic cut, conjugation by the half twist, and conjugation by the last generator, its inverse, or the identity. It screens candidates by exponent sum and unreduced Burau trace modulo 1009, then asks Sage for a conjugator. The verifier replays the original pair and checks the terminal equality with the Artin action on a free group. A search miss returns an inconclusive result.

A one-second search budget with 20,000 maximum expansions and 64 maximum candidate endpoints found all six pairs in each of three runs. The benchmark excludes Sage import and process startup, clears the explicit canonicalization and relator caches, and allows Sage’s internal caches to remain warm across trials. The search deadline is checked cooperatively between bounded operations. Each successful search includes an exact replay of its own certificate. The final witness data and individual timings for all 18 runs appear in `hybrid_benchmark.json`. These are in-sample measurements. With SageMath 10.10, run:

```bash
sage -python recovery/markov/benchmark_hybrid.py forward/data/combined.json hybrid_benchmark.json
sage -python recovery/markov/stabilized/hybrid.py discover forward/data/combined.json pos-7_2 found.json --seconds 1
python recovery/markov/stabilized/hybrid.py verify forward/data/combined.json pos-7_2 found.json
```

| Pair | Strands | Hybrid expansions | Sage conjugacy calls | Median discovery, seconds |
|---|---|---:|---:|---:|
| 5_2 | 3, 4 | 15 | 2 | 0.0038 |
| 6_1 | 4, 5 | 31 | 2 | 0.0060 |
| 7_2 | 4, 6 | 2,511 | 3 | 0.2914 |
| 7_3 | 3, 4 | 13 | 2 | 0.0044 |
| 7_4 | 4, 6 | 408 | 1 | 0.0381 |
| 7_5 | 3, 4 | 13 | 1 | 0.0033 |

The bundled 7_2 witness contains 77 local braid rewrites, five exchange moves and two destabilizations. The verifier also applies the recorded rotations and half-twist conjugations. Both resulting four-braids undergo a negative stabilization, and a 38-letter conjugator gives the final equality in the five-strand braid group. For 7_4 the bundle includes the original two-path witness. The benchmark additionally contains the faster hybrid witness.

The algebraic moves are established. Birman and Wrinkle give the stabilization–isotopy–destabilization decomposition of an exchange in Lemma 1, Figure 8. The contribution here is the explicit, replayed witnesses and the bounded search measurements. [Birman and Wrinkle, On transversally simple knots](https://www.math.columbia.edu/~jb/trans_simple.pdf)
