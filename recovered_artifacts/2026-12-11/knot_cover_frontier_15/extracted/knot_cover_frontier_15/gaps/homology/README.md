# Diagram-derived homology tests

The knot Floer test separated three of the twelve previously unresolved pairs. The top occupied Alexander grading, which equals the Seifert genus, already distinguished each. All three were recorded as auxiliary genus checks in `forward/data/README.md`. They now have input-bound replay through `floer.py`. The total dimensions agree in each pair, so comparing only total rank would miss all three. [Ozsváth and Szabó, knot Floer homology](https://arxiv.org/abs/math/0209056) · [Ozsváth and Szabó, genus bounds and mutation](https://arxiv.org/abs/math/0303225)

| Distinct knots | Maximal Alexander gradings | Total dimensions |
|---|---|---|
| 11n39 and 11n45 | 2 and 3 | 41 and 41 |
| 11n73 and 11n74 | 3 and 2 | 25 and 25 |
| 11n151 and 11n152 | 2 and 3 | 39 and 39 |

`floer.py` reads two literal `[strand_count, braid_word]` entries. The existing oriented Gauss traversal follows each starting strand, validates the braid, requires one closed component and records both signed visits to each crossing. The PD conversion removes adjacent visits to a common crossing by a Reidemeister I move, then labels oriented arcs consecutively. The understrand enters quadrant zero. The overstrand enters quadrant three at positive crossings and one at negative crossings. The crossingless diagram has the unknot profile. The rest pass to Szabó's bordered knot Floer calculator over F₂. The stored invariants are Alexander–Maslov bigraded dimensions and the calculator's τ, ν and ε. A difference issues a certificate containing both braids and both normalized profiles. Replay recomputes and checks the entire record. Agreement leaves the pair unresolved. This type of certificate trusts the native Floer calculator. [Calculator](https://web.math.princeton.edu/~szabo/HFKcalc.html) · [Python wrapper](https://github.com/3-manifolds/knot_floer_homology)

| Floer panel | Negative pairs separated | Equal-profile positive controls | Discovery median per pair | Discovery sum |
|---|---:|---:|---:|---:|
| Development | 3/33 | 22/22 | 6.61 ms | 0.423 s |
| Fresh selection | 0/20 | 10/10 | 19.60 ms | 0.616 s |
| Previous nine-crossing controls | 10/10 | 10/10 | 8.72 ms | 1.725 s |

Spherogram independently constructed each closed braid, simplified reducing type I and II moves and supplied its own PD code to the same Floer calculator. The two routes agreed on all 210 endpoint occurrences. Separate child processes replayed all 13 unequal-profile records. All 20 fresh negative pairs consist of alternating knots. On alternating knots the Alexander polynomial and signature determine the bigraded knot Floer homology. [Ozsváth and Szabó, alternating knots](https://msp.org/gt/2003/7-1/gt-v7-n1-p06-p.pdf)

`bench.py` ran each paired discovery, independent PD conversion, and certificate replay in a separate fork with warm imports, no profile cache, and a ten-second deadline per operation. Timings include worker startup and exit. These stage timings were collected on a shared machine and some sweeps overlapped. The JSONL logs store discovery profiles, wall and compute times, independent conversion results, and each emitted certificate with replay status.

Khoca computed both the reduced and unreduced integral Khovanov homology of the twelve old gaps directly from their braid words. Free ranks and cyclic torsion multiplicities tied in every bigrading on all twelve pairs. The 12-pair audit took 4.11 seconds inside one warmed interpreter, with a median of 310 milliseconds per pair. Each profile in `khovanov_gaps.jsonl` uses Khoca's native `[degree, quantum_grading, torsion, multiplicity]` with zero representing a free summand. Terms with identical degree, grading and torsion are summed before comparing. [Khoca](https://github.com/LLewark/khoca)

Run these commands at the extracted project root with Python 3.12 on a POSIX system.

```sh
python -m pip install -r gaps/homology/requirements.txt
python gaps/homology/bench.py forward/data/combined.json rerun_development.jsonl
python gaps/homology/bench.py gaps/holdout/cases.json rerun_holdout.jsonl
python gaps/homology/bench.py recovery/validation/cases.json rerun_previous_controls.jsonl
python gaps/homology/floer.py pair.json > certificate.json
python gaps/homology/floer.py pair.json --verify certificate.json
python -m pip install -r gaps/homology/requirements-khovanov.txt
python gaps/homology/khovanov.py rerun_khovanov.jsonl
```
