# Quantum simulation aggregation — December 11, 2026

The strongest new sampling result is **1,000 exact full outputs on a fully scrambled 172-wire matrix-module IQP instance**. The measured cold run took **9.023 seconds**, the warm batch **2.851 seconds**, and peak process RSS was **53.2 MiB**. The strongest separate low-width demonstration is an **81-wire dense grid selected signed amplitude** in **1.798 seconds**. The strongest composition result is the cubic-support/quadratic-interface theorem. Its reference code replays exact amplitudes and events and demonstrates a 132-wire rank-one cut. These are three different results, with different input promises and output contracts.

This is a continuation of the Dec. 10 aggregation. It retains the original 127 normalized records and 18 claims, then adds 282 benchmark records and ten claim entries. The 409 rows contain a mix of trial records, benchmark summaries, and failures or budget decisions. They are not 409 new experiments. The eight matrix preparation rows reproduced byte-for-byte in two sources are counted once. The original report, source register and full historical data are included unchanged in the baseline snapshot.

## 1. Exact sampling after hidden private-space discovery

The two scrambled-input benchmark campaigns use different families. The older campaign has coupled GF(4) private blocks. The newer path family has eight-dimensional private modules with full local relative algebra `Mat_8(F2)`, zero cubic radical and no common invariant Lagrangian. Both supply explicit public phases after binary coordinate scrambling. The newer benchmark does not fill the 75- or 100-wire gaps of the old campaign. [`hidden`, `geometry`, `modules`]

### Full matrix-module campaign

Cold includes discovery, verification, preparation and selected probabilities. Warm measures a separately timed batch of 1,000 full draws. The column for peak MiB is process RSS. These are single-fixture runs on the documented Xeon host, with one logical CPU per worker. [`modules`]

| Wires | Controls | Public ANF terms | Cold | Warm 1,000 | Peak MiB |
|---:|---:|---:|---:|---:|---:|
| 10 | 2 | 89 | 14.4 ms | 34.9 ms | 15.2 |
| 19 | 3 | 525 | 58.6 ms | 43.0 ms | 15.3 |
| 28 | 4 | 1,812 | 66.9 ms | 69.0 ms | 15.4 |
| 37 | 5 | 4,197 | 254.7 ms | 195.9 ms | 15.5 |
| 55 | 7 | 13,887 | 336.0 ms | 267.2 ms | 16.5 |
| 82 | 10 | 45,800 | 1.856 s | 1.336 s | 19.0 |
| 118 | 14 | 134,917 | 4.371 s | 1.514 s | 28.1 |
| 172 | 20 | 414,629 | 9.023 s | 2.851 s | 53.2 |

At 19 wires, integer Walsh was the fastest completed backend in both cold and warm times. It took **46.6 ms cold and 4.68 ms warm**. The module plan took **58.6 ms and 43.0 ms**, with lower observed RSS of **15.3 vs 36.1 MiB**. qsim took **190.5 ms cold and 10.8 ms warm**. At 28 and 37 wires the four external configurations reached memory guards, contraction guards or time limits, while the module plan completed. External backends were not run at 55, 82, 118 or 172 wires. A limit or timeout is a recorded outcome, not a mathematical lower bound or a completed speed ratio. [`modules`]

The 19- and 37-wire random controls were declined in **95 ms and 351 ms** by the module route. Across the campaign's audited backends and cases, 16,000 observed draws belonged to exact support. The sampled support test does not determine the distribution. The exact law on the accepted family follows from the signed-fibre reduction. The fresh timed campaign compared five scalar probes per structured fixture, and the separate geometry audit adds 64 independent local-Walsh/pair-gap comparisons each at 10, 37, 82, 118 and 172 wires. There is no full output table at 172 wires. [`modules`, `geometry`]

### The actual preparation advance

In the older same-input preparation comparison, **19 wires: 0.888 s → 27.5 ms (32.3×)**, and **28 wires: 12.519 s → 63.9 ms (196.1×)**. These compare two implementations on identical matrix-module ANFs. They cover the combined preparation change, including contraction-kernel consensus, packed coordinate substitution and the module splitter, and do not isolate a speed ratio for consensus alone. They also do not compare against every faster full-fibre heuristic. [`geometry`]

The mathematical reason this matters is that the proposed private directions can be recovered from the intersections of contraction kernels rather than by enumerating principal Pfaffians. On the stated two-control module promise, the project bounds randomized discovery by \(O(n^3\log^3 n\log\log n)\) binary-field operations at fixed error. Deterministic certification, coordinate transformation and signed Fourier preparation have separate costs. The theorem's conservative sampling schedule was not run at 172 wires. Practical experiments use a smaller schedule, optional dual completion, and verify every accepted candidate. In the separate 172-wire geometry timing, discovery took 2.68 s of the 8.84 s preparation and the verification column took 6.03 s. Useful next speed work targets verification and transformation as well as discovery. [`geometry`]

The terminal PennyLane portfolio independently implements the **earlier signed-fibre compiler**, and its 28-wire demo draws 200 full samples with zero PennyLane shots after 109 ms of preparation. That is a separate run and release. The 172-wire consensus recognizer is a separate benchmarked backend. The record does not show it merged into the terminal PennyLane portfolio or the coherent unified device. [`fibre`, `modules`, `port`, `width`]

### Original coupled-GF(4) comparison stays in the ledger

The original solver completed the 20/30/40/50-wire structured cases; the 75/100-wire attempts reached their preparation deadlines. The 20-wire three-run medians put original cold/warm at **76.1 / 44.6 ms**, Walsh at **41.6 / 3.0 ms** and qsim at **485.5 / 15.9 ms**. That small-case ranking differs from the first-run cold ranking. The normalized data retains the initial run and both additional repeats, with source rows separated. Do not pool the two campaigns by wire count. [`hidden`]

## 2. Low-width simulation in the unified PennyLane device

Release 0.3.0 adds opt-in detection of periodic Hamming-weight backgrounds and hidden two-class patterns, then jointly uses the recovered Fourier sectors and a verified residual elimination order. The dense grid family has intrinsic degree-drop codimension \(r=\Theta(n)\) and a residual of width \(O(\sqrt n)\), giving a family-specific end-to-end bound \(2^{O(\sqrt r)}\operatorname{poly}(s)\) for a selected amplitude or event and in expectation per exact full sample. The implemented sampling path uses exact prefix probabilities. Toggling this detector does not replace the earlier weighted phase engine. [`width`]

| Experiment | Result | Timing boundary |
|---|---|---|
| 9-wire grid | 17.7 → 6.74 ms | Selected signed amplitude, median of three, same code with extension off/on |
| 12-wire grid | 104.3 → 15.2 ms | Same selected-amplitude comparison |
| 81-wire grid | 1.798 s, width 9, four modes | Selected signed amplitude. Old configuration hit its budget. Supplied-structure row-transfer comparator took about 0.10 s |
| 96-wire hidden two-class | 1.039 s, width 2, six modes | Single selected signed amplitude, supplied gate list only |
| 12-wire sampling validation | 0.400 s for one QNode draw | Prefix masses independently reproduced. Not a 1,000-shot benchmark |
| Six-wire complex two-class audit | 729 exact event checks | Finite correctness verification, not a timing study |

The two-class guarantee covers hidden labels under coordinate permutations, not arbitrary GL scrambling. On 24 unstructured random cubic controls neither Fourier route completed, while the other branch agreed with brute force. Some old fixtures were slower with the new detector enabled. The 0.2.0 port's four analytic-marginal workloads likewise had mixed timings. For example, default.qubit was faster on the port's mixed 8-wire fixture and slower on its 12-wire GHZ fixture. [`width`, `port`]

## 3. The new composition result and the BQP boundary

The structural note gives an algorithm-derived partition of **explicit cubic sign-IQP descriptions and query types**. For the composition theorem, let \(X\) be the variables in cubic terms and \(Y\) the remaining variables, so \(f=p(x)+q(y)+x^TMy\) with \(q\) quadratic. Write \(k=\operatorname{rank}_{\mathbb F_2}M\), and \(b\) for a verified width on the \(X\) graph. Factor \(M=UV\), condition on the \(k\)-bit interface \(Vy\), and evaluate the \(Y\)-sum by quadratic elimination. The only change to the \(X\)-phase is a unary sign. This preserves the original \(X\)-width. [`structural`]

| Output | Verified-plan evaluation bound | What changes the exponent |
|---|---|---|
| Selected amplitude | \(2^{k+b+1}\operatorname{poly}(s)\) | \(2^k\) interface choices and a width-\(b\) contraction |
| Specified computational-basis event | \(2^{2k+2b+2}\operatorname{poly}(s)\) | Bra–ket region and doubled interface, with unobserved variables identified |
| Exact full-output sample | Same exponential bound, with polynomial overhead in expectation | Up to \(N\) exact prefix events and exact conditional draws |

The cut and matrix rank come directly from the public ANF. If a width plan is not supplied, the note's constructive treewidth routine gives \(2^{O(k+w)}\operatorname{poly}(s)\) end to end, where \(w\) is actual treewidth. Its unspecified exponent constant cannot be used to advertise a specific base below two.

**A concrete reduced-exponential guarantee.** On polynomial-size descriptions with a verified width plan supplied, or found cheaply enough, \(k+b\le\alpha N\) with constant \(\alpha<1/2\) gives a \(c^N\) bound with \(c<2\) for exact events and expected exact sampling, absorbing polynomial factors into an arbitrarily small exponent slack. For example, \(k+b\le N/3\) gives an evaluation factor \(2^{2N/3}\) up to polynomial factors. The analogous amplitude condition is \(\alpha<1\). Cold discovery must satisfy its own bound, and a bound in lowered variables must be converted back to the original problem size before making a language-complexity claim. This is a direct consequence of the source inequalities, not a universal simulator or a fresh performance result.

The note also gives a connected family for which both the degree-drop codimension and residual treewidth after **any fixed number of public weight classes** grow linearly, yet \(k=1\) and \(b=2\). This is a reason to keep the width-background and rank-cut approaches separate in an algorithm portfolio. The reference calculation identifies 66 cubic-side variables on a 132-wire fixture and returns all-zero amplitude \(-2^{-77}\). In this aggregation I reran the included reference scripts: 2,670 signed amplitude checks, 1,284 computational-basis event checks, 640 parity and 80 three-linear-readout checks, and 26 counting reductions passed. The 132-wire reference comparisons were selected amplitudes, not a timed sampler. [`structural`]

One exact output parity is polynomial on every explicit cubic sign-IQP phase because its characteristic function is a quadratic derivative. Specifying \(j\) arbitrary linear readouts takes \(2^j\operatorname{poly}(s)\) by Fourier inversion, while an exact all-zero probability is already \(\#\mathrm P\)-hard by the note's counting reduction. The claims concern **exact query contracts**. They do not imply an unconditional P versus BQP separation or a classification of Grover, Simon, QFT, phase estimation, Shor, QAOA and Hamiltonian simulation. The ledger records the general algorithm-family decomposition as unfinished, including oracle semantics and coherent boundary costs. [`structural`, `baseline`]

## 4. Benchmarks and prior art that constrain the claims

- The saved **Apple M5 Pro** experiment measures one selected probability. On the 36-wire coupled rank-one case, Aer MPS took 110 ms in grouped gate order and 911 ms in wire-mask order, an **8.29× same-host order effect**. The simple verified family evaluator took 0.0982 ms on that case. On unstructured 18-wire cubic IQP, Aer statevector took 22.1 ms and Aer MPS 9.52 s. These are useful controls and separate from the Linux exact-sampling campaigns. The archived Linux rows are not counted a second time via the Mac archive's comparison excerpt. [`practical`, `unified`]
- Montanaro's Proposition 13 branches on a supplied hitting set to obtain quadratic residues. It supplies a baseline for signed gap evaluation. The matrix-module and dense-grid claims describe two different mechanisms that remain effective on the stated families with growing degree-drop codimension. This is a parameter comparison, not a speed lower bound on a competing simulator. [Primary paper](https://arxiv.org/pdf/1607.08473)
- De Colnet et al. give quadratic sums-of-powers evaluation based on graph rank-width, with a stabilizer/cut combination in the appendices. The proof note acknowledges overlap in the coarse \(2^{O(k+w)}\) bound, and locates the narrower distinction in the canonical cubic-support cut, explicit event accounting and the connected family separating the parameters. A common-fixture run against their implementation remains missing. [Primary paper](https://arxiv.org/html/2605.29944v2)
- **The strongest practical manuscript candidate is the certified matrix-module pipeline**: it joins no-hint private-space recovery under a meaningful structural promise, a signed reduction without a common Lagrangian, and same-ANF preparation comparisons plus exact large-scale draws. The strongest follow-on theory candidate is the rank-cut composition/obstruction result with output-specific exponents stated separately. Keeping these as separate claims avoids turning any finite benchmark into a general complexity claim.

## 5. How to use the aggregation

The consolidated CSV retains row provenance and the raw source record. A completed cold time, a time-to-rejection and a configured resource guard are distinct. Blank is not zero. A per-draw average does not count as an actual 1,000-draw batch. Peak RSS includes the process and dependencies. Numerical methods agreeing on selected probabilities remain numerical methods. Old timing fields that do not match the new schema are preserved in the original inputs and in the old rows' raw JSON.

The ZIP contains `aggregate.py` for rebuilding the benchmark and claims ledgers from the evidence snapshots, the replay log, the baseline report and dataset, and `sources.json` with exact source IDs, versions, SHA-256 hashes and member paths. Case fingerprints distinguish the two scrambled fixture series. This continuation is an evidence aggregation and reference-code replay. It does not merge the three execution backends or rerun all historical competitors.

**Next decision.** Use the matrix-module family for the sampling paper's main evaluation, add an independently seeded coverage/false-acceptance campaign and a strongest same-host competitor comparison, and put the rank-cut proof and 0.3.0 width results into the shared output-contract ledger. Keep coherent integration of the newest matrix-module finder, full sampling throughput on the grid family and the general BQP algorithm-family decomposition as separate milestones.
