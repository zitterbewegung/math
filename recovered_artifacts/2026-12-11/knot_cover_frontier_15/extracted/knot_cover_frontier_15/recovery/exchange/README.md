# Four-braid exchange certificates

The one-exchange-per-side search found explicit isotopies for three of the twelve published four-braid pairs. The two inputs for 6_1 and 7_7 are already conjugate. The new case beyond ordinary conjugacy is 7_4. Together the raw conjugacy and exchange stages cover 6/12. The importer and verifier accept the literal signed Artin braid words in the benchmark.

| Standalone result | Rows |
| --- | --- |
| Verified equivalent | 6_1, 7_4, 7_7 |
| Unknown | 7_2, 7_6, 8_4, 8_6, 8_8, 8_11, 8_13, 8_14, 8_15 |

## A five-letter conjugator for 7_4

Use signed integers for the Artin generators. The first word splits literally into two factors, α = [1,1,2,−1] on strands 1–3 and β = [2,2,3,−2,3] on strands 2–4. One exchange produces α σ₂⁻² β σ₂². Free cancellation gives E = [1,1,2,−1,3,−2,3,2,2]. With d = [1,1,3,2,1] and the published target V = [3,3,2,1,1,2,−1,−3,2], the equality E d = d V holds in the four-strand braid group. The original unreduced Burau traces at t = 2 modulo 101 are respectively 93 and 84. Trace is conjugacy invariant, so no direct four-braid conjugator exists for this pair. The test suite checks this hand-sized certificate and five corruptions. The timed automatic run finds another exchange and conjugator for the same input.

## Discovery and verification

For factors supported as above, the exchange theorem identifies the oriented closures of αβ and α σ₂²ᵐ β σ₂⁻²ᵐ. In these four-braids, σ₂² is the full twist on the two middle strands. The theorem and its equivalent forms are given in Reiko Shinjo and Alexander Stoimenow, *Exchange moves and nonconjugate braid representatives of knots*, section 2.2, Figures 2–3 and equation (2). The same paper supplied one side of the benchmark in section 5. This calculation uses established topology. [Published article](https://doi.org/10.1017/nmj.2019.10)

The fast stage rotates each literal input word, tests each split for the two required generator supports and tries one twist of either sign. It keeps both unmodified inputs among its candidates and requires at least one actual exchange in the proof. It retains at most 64 candidate words per side and accepts words up to length 24. Two modular Burau traces screen the remaining candidate pairs. SageMath and libbraiding find a candidate conjugating word. Replay performs the subgroup and signed-generator checks, verifies all conjugacy equations with the independent Python Garside implementation, and binds the proof to both input words. Discovery uses finite candidate bounds. The measurement runner times those computations without a wall-clock watchdog. A caller requiring a hard per-pair deadline can impose one outside the Sage worker.

The standalone timed sweep used an initialized SageMath 10.10 interpreter and 12 inputs. Median discovery plus internal replay took 2.138 ms per pair, with a maximum of 8.159 ms. A separate replay with the Garside weight cache cleared took 0.200–0.241 ms for the three certificates. The first call includes lazy braid and conjugacy setup. These figures cover this one sweep.

The optional broader scan on the six pairs still open after the union of raw conjugacy and the fast branch covered 415,298 candidate block pairs of total length at most 13. It found 251 exact conjugators from inputs to block presentations. From these presentations it tried one or two full twists in either direction on either or both sides. No additional bridge was found. The scan retains selected short representatives using a matrix-plus-writhe key, restricts possible end letters of the first block and keeps one exchanged candidate per modular fingerprint. The result is inconclusive for all six.

## Reproduction

From the directory containing `forward` and `recovery`, run discovery with SageMath and libbraiding on the Python path. The optional broader scan also uses NumPy. Replay and the tests need only standard Python and the supplied project code.

```bash
python recovery/exchange/benchmark_exchange.py discover
python recovery/exchange/benchmark_exchange.py replay
python recovery/exchange/test_exchange.py
OPENBLAS_NUM_THREADS=1 python recovery/exchange/scan_blocks.py \
    --ids exchange-8_4 exchange-8_8 exchange-8_11 exchange-8_13 exchange-8_14 exchange-8_15 \
    --out recovery/exchange/deep_exchange.json
```

`exchange_runs.jsonl` contains the literal positive certificates, search times, replay times and unknown results. `deep_exchange.json` contains the larger search counts, candidate-set sizes and wall time. The API entry points are `exchange.exchange_moves.discover(pair)` and `exchange.exchange_moves.replay(pair, certificate)` with the recovery directory on the Python path.
