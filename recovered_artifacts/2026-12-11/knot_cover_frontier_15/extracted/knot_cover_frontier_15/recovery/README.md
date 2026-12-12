# Recovering equivalent oriented knot presentations

The updated local solver certified 22/22 equivalent pairs on the 55-pair development panel, up from 3/22. A fresh positive panel tested nine-crossing knots. The one-second solver recognized 9/10 there, up from 0/10. The remaining pair, two presentations of 9₅ on five and eight strands, yielded a separately replayed proof in a subsequent wider search. No geometric recognition routine participates in any of these local decisions.

| Panel | Equivalent pairs certified, previous → updated | Distinct pairs certified, previous → updated |
|---|---:|---:|
| Published and independently derived inputs used during development | 3/22 → 22/22 | 21/33 → 21/33 |
| Fresh nine-crossing presentations, fixed settings | 0/10 → 9/10 | 10/10 → 10/10 |

Each operation had a one-second wall-clock budget after warm imports, with replay in a separate worker. The 33 distinct pairs were deliberately selected to tie on the full Alexander and Jones polynomials. The 10 fresh negative controls differ on both and are easier. The old solver keeps returning the same negative proofs. The 12 unresolved original pairs are distinct according to their reference labels. A timeout or exhausted local search yields `unknown`.

## What supplies the positive proofs

* **Braid conjugacy.** A witness is a word d satisfying u d = d v in the same braid group. The checker verifies that equality from the words by Garside normal form. Raw conjugacy alone covers 8/22. Failure and a strand-count mismatch leave the closure comparison open. [Gebhardt and González-Meneses](https://arxiv.org/abs/0809.0948) · [Braiding software](https://personal.us.es/meneses/software.php)
* **Conjugacy after stabilization.** Cyclic cuts and short conjugations can expose different strands before adding a signed generator and a new strand. At equal height the search compares candidate conjugacy classes. Writhe and two modular traces of the Burau representation reject impossible braid conjugacies, and every accepted candidate must pass an exact final equality. This bounded strategy independently covered 19/22. Additional explicit local braid rewrites, exchange moves, (de)stabilizations and conjugators cover the missing three. The saved witnesses for the union give all 22 a braid-only verification as well. The supplemental discovery procedures were developed on these examples. The 22 proofs were replayed against the original literal inputs. [Shinjo and Stoimenow](https://doi.org/10.1017/nmj.2019.10) · [Birman and Wrinkle](https://www.math.columbia.edu/~jb/trans_simple.pdf)
* **Rerouting an overpass or underpass.** Removing an arc that goes over every strand it meets leaves a directed open diagram. If two such open diagrams agree, reconnecting with an all-over arc gives the same oriented knot. The same rule works when both arcs go under. The verifier checks spherical planarity of each intermediate diagram and compares the directed, signed open diagrams, with their endpoints and crossing roles. The search grows from both ends, retaining a bounded number of low-crossing diagrams per layer. It found a diagram proof for each of the 22 pairs using at most five local comparisons. For knot 5₂ a single comparison suffices: remove an all-under arc visiting two crossings in the first braid diagram and five in the second. The remaining directed diagrams agree. The verifier runs on Python's standard library. [Turaev, Knotoids](https://ir.library.osaka-u.ac.jp/repo/ouka/all/10080/ojm49_01_195.pdf) · [Dunfield, Obeidin and Rudd, strand pickup](https://doi.org/10.1007/s00454-023-00533-w)

These are overlapping methods. A count from an individual stage cannot be added to another stage's coverage. In the timed run, the winning proofs for equivalence were 12 diagram, seven common-stabilization, two earlier move paths and one earlier normal-form proof. There were 19 projective-conjugacy-class certificates and two earlier quandle certificates of distinctness.

## Runtime and independent checks

On the 55 development pairs the previous solver spent 23.00 seconds in total on discovery, and the updated solver spent 11.64 seconds. Median discovery across all attempts, including unresolved ones, was 543 ms and 52 ms respectively. Median fresh replay among successful pairs was 15 ms and 11 ms respectively. The two sets of successful pairs differ. Both used the same warm environment. The updated solver can run two concurrent workers, compared with one worker previously, so these elapsed times do not isolate algorithmic speed or CPU consumption. The 55-pair run excluded 1.17 seconds of shared setup. Repeating with Sage disabled recovered the same 43 answers. In that ablation all 19 added equivalence certificates came from the diagram route. The updated solver also certified and replayed all 85 original regression inputs. The standalone diagram sweep on the 22 positives had a median of 7.0 ms for discovery and 0.11 ms for replay in one warmed Python process.

No new positive proof was accepted on the 33 polynomial-tied negatives or the 10 shifted controls. The orientation controls include a chiral mirror and the reverse of noninvertible 8₁₇. An independent Spherogram traversal agreed on all 110 original braid endpoints. Another audit indexed every single-bridge cut tested on one published representative of each of 2,977 distinct prime knot types through 12 crossings. Across 253,464 cut occurrences no directed open-core key of the same over/under type was shared by different names. This audits single-step matches on these particular presentations. The mathematical justification of replay is the oriented open-diagram closure rule.

The 9₅ follow-up used 10 layers and width 32 in place of the fixed 6 layers and width 16. It took 1.28 s in a separate standalone run. It is excluded from fixed-budget holdout coverage, alongside all subsequent experiments on the same data. Selection rules and outcomes appear in `validation/`.

## Reproduction

Run from the extracted project root containing both `forward/` and `recovery/`. The updated solver is `recovery/portfolio.py`. It preserves the previous algebraic decision search and adds bounded positive routes. A caller can choose `--no-sage` to run on normal Python with the existing local dependencies. For Sage conjugacy use a SageMath 10.10 Python with libbraiding, NumPy and SymPy installed. The tested portfolio uses POSIX fork-based process timeouts. The standalone diagram route requires only Python and has no multiprocessing dependency.

```sh
python recovery/check_witnesses.py
python recovery/diagram_pair.py recovery/validation/example_pair.json --layers 10 --width 32 > proof.json
python recovery/diagram_pair.py recovery/validation/example_pair.json --verify proof.json
python -m pip install -r forward/engine/requirements.txt
python recovery/portfolio.py recovery/example_5_2.json --no-sage --seconds 1 --certificate local.json
python recovery/portfolio.py recovery/example_5_2.json --verify local.json
```

The portfolio uses a fixed search breadth. Use an arbitrary raw pair JSON file in place of the example. To repeat the paired timing in an environment with Sage, run

```sh
python recovery/run_panel.py --compare-local --seconds 1 --out rerun55.jsonl
python recovery/run_panel.py --compare-local --seconds 1 --cases recovery/validation/cases.json --out rerun20.jsonl
```

The main raw logs, timings and contributing proof types are `recovery/portfolio_results.jsonl` and `recovery/portfolio_results.json`. The fresh panel and the later 9₅ probe are recorded separately under `recovery/validation/`. `check_witnesses.py` checks the stored braid and diagram positive witnesses without importing Sage, SnapPy, or the geometric oracle. The `forward/` subtree retains the previous software, original inputs, and prior benchmark for reproducibility. The positive proofs use known mathematical moves. The measurements establish coverage on the tested presentations and do not supply a general worst-case decision bound.
