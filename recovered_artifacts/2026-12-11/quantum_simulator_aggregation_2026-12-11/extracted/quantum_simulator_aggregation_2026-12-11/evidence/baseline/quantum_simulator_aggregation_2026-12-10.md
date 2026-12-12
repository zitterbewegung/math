# Quantum simulator results

## Consolidated evidence audit — December 10, 2026

**Main finding.** The project now contains a portfolio of exact simulation algorithms, certificate-discovery algorithms, compiler transformations, and parameter-preserving reductions. Several structured families admit polynomial-time discovery and simulation even when older global parameters grow linearly. The unrestricted end-to-end subexponential target for arbitrary explicit cubic phases remains unresolved by this work.

This aggregation reads the current reports, including **RESEARCH.md version 4**, and reconciles retained benchmark records with their actual outputs, preparation costs, and comparison methods. It supersedes an aggregation that omitted the latest shared-control, higher-degree cut-rank, reusable-sampler, and coherent-reuse results. A result being present in a report does not make it independently refereed or formally verified. Status and scope are stated separately below.

The work in this package is an evidence audit and consolidation. It does not merge the research implementations into one production simulator, change the original source archives, or rerun every historical experiment. Selected proof and code boundaries were inspected; recorded checks are identified as recorded checks. Source keys beginning with S and P resolve in the accompanying source index.

## 1. What we can claim now

1. **Exact evaluation with structure discovery is a real project result.** The factor-space search finds a certificate from explicit factored cubic input. The intrinsic-signature branch finds a constant-factor certificate in single-exponential time in the intrinsic optimum. The shared-control branch recovers its hidden control space from a scrambled explicit polynomial under a precise tensor promise. These are different discovery problems with different costs. [S01, S04, S07]
2. **Small interaction width can replace a large global enumeration parameter.** For an arbitrary-degree Boolean phase given as a sparse algebraic normal form, the current algorithm computes its exact signed gap in O*(2^w) time along a supplied linear order, or O*(4^w) along a supplied binary decomposition. Here w is a specifically defined monomial-coefficient cut rank. The algorithm verifies the supplied layout; it does not discover a minimum-width layout. [S01]
3. **There are reusable exact samplers.** One compilation can serve repeated full-output samples. The signed-path sampler handles hidden cancellations before sampling public outcomes. Its complexity depends on the width W of the joint distribution representation; for the stated IQP construction W ≤ 2w + 2. This preserves a worst-case 4^w dependence on the original phase width, despite the 2^w amplitude bound. [S01]
4. **Some shared controls and later coherent reuse are handled.** The current code recognizes a structured shared-control family and certain raw Fourier windows without a supplied hidden basis or dimension. Recognized windows may be followed by supported real gates, including later Hadamards. Recognition is sound and incomplete, and subsequent computation still depends on the resulting width. [S01, S02]
5. **The practical record contains both wins and losses.** Large synthetic demonstrations, no-hint graph workloads, internal comparisons, and external Aer/Stim comparisons answer different questions. Preparation time, warm sampling, individual amplitudes, selected probabilities, and expectation values must remain separate. [S03, S10–S17]
6. **The general target is still open in this project.** Improved exponential algorithms are not subexponential algorithms. Expected polynomial sampling on a specially constructed family is not polynomial strong simulation on all cubics. The indecomposable extension shows why eliminating obvious tensor decompositions alone cannot resolve the general target. [S03, S05, S06]

## 2. Parameters and output contracts

The same letter was used differently in several source reports. This aggregation uses the following names consistently.

| Symbol | Meaning | Important distinction |
|---|---|---|
| n | Physical qubits for a circuit; variables for a standalone IQP phase | General path lowering can introduce N > n Boolean variables. |
| N, s | Number of lowered variables and explicit input size | Polynomial factors include reading the input and writing an n-bit sample. |
| ρ | Minimum codimension of a subspace on which the relevant cubic/signature tensor vanishes | Intrinsic and basis-independent; for weighted mod-8 phases the tensor includes repeated indices. |
| r_T | Minimum termwise factor-space certificate dimension for the given factorization | Can exceed ρ because the intrinsic tensor allows cancellations between terms. |
| r | Number of recovered shared-control coordinates in the specified family | Not interchangeable with an arbitrary circuit's non-Clifford count. |
| d | Rank of conserved controls visible as translations in the chosen measurement frame | Governs the readout sampler; can be much smaller than total control dimension. |
| t | Global Fourier/interference parameter in older coherent backends | A large t need not force a large chronological width. |
| w | Maximum monomial-coefficient cut rank on a specified layout | Distinct from graph treewidth, total quadratic rank, and truth-table rank over the rationals. |
| W | Width of the joint signed representation used for reusable sampling | For the stated IQP lift, W ≤ 2w + 2; it is not automatically w. |

O*(·) suppresses polynomial factors in explicit input size. A bit-operation bound and an integer/arithmetic-operation bound are distinguished when the source does so. Constants hidden by O*(·) can be substantial, especially for discovery.

**Output contracts.** A selected amplitude is a signed or complex scalar. A probability is the squared magnitude or a specified marginal/event. An expectation value may require only one observable. A full-output sample is one complete bit string with the intended law. A complete output vector contains exponentially many entries. Efficiency for one of these tasks does not automatically establish efficiency for the others.

For a real IQP phase f on n bits, the convention is W_f(a) = Σ_x (−1)^[f(x)+a·x], A_f(a) = 2^(−n) W_f(a), and p_f(a) = A_f(a)^2. The exact campaign methods return rational/integer-derived results; Aer comparisons use double-precision numerical calculations. [S03]

## 3. Algorithm and theorem ledger

### 3.1 Certificate discovery and evaluation

| Method | Discovery or supplied information | Evaluation guarantee | Status and boundary |
|---|---|---|---|
| Factored cubic certificate | O*(7^r_T) deterministic search; factorization is part of the input/compilation | Selected amplitude O*(2^r_T); doubled-path events O*(4^r_T) once certified | Explicit algorithm and proof in the factor-space report. Does not find the intrinsic optimum by this search. |
| Intrinsic symmetric/signature certificate | O*(2^(6ρ)) discovery finds codimension at most 9ρ | Exact weighted phase evaluation at most O*(2^(9ρ)); total 2^O(ρ) | Project proof and finite checks; no formal certification. Approximate certificate size, exact evaluation. |
| Exact minimum signature certificate | 2^O(ρ²) search under T(x,x,y)=T(x,y,y) | Uses the resulting optimum certificate | Exact optimization is stronger than finding a constant-factor certificate; single-exponential exact optimization remains open. |
| Conserved-control readout | On a feasible fixed gate list, find optimal readout rank d* in O*(7^d*) | O*(2^d) time and space per exact shot with a certificate | Polynomial preprocessing plus a 3-approximation also gives O*(8^d*) per shot. Not optimization over every equivalent circuit rewrite. |
| Shared-control Pfaffian recovery | Deterministic polynomial discovery from a scrambled explicit cubic ANF, with no hidden basis/dimension hints | Polynomial exact amplitudes and samples after the full Fourier-family verifier accepts | Conservative recovery bound O(n^8) bit operations; strict tensor and lower-degree promises. |

Sources: [S01, S04, S06, S07]. The discovery costs are part of the end-to-end result. Reporting only the cost of evaluation with a supplied certificate understates the work.

The readout theorem's input is a pure stabilizer state, a fixed Clifford+CCZ gate list, and a full independent commuting Pauli measurement. After pulling the Cliffords to the end, let L_j be each reflection's Pauli-axis span and S their combined span. Feasibility requires every L_j to meet S∩S⊥ nontrivially. The certificate lies in this symplectic radical. This polynomially checkable restriction is part of the theorem; it is not assumed for arbitrary circuits. [S06]

The intrinsic branch proves a symmetric trilinear isotropic-codimension bound of at most 3α in analytic rank α and uses α ≤ 3ρ to obtain the 9ρ certificate. An explicit small-bias search supplies the deterministic algorithm; no maximum-rank oracle is assumed. The weighted mod-8 signature is not just the distinct-index cubic tensor: a single T phase already has a repeated-index contribution. The report also treats exact radical elimination and fixed-order, bounded-arity dyadic phases through a combined higher-angle/signature parameter. These statements concern explicit nonadaptive circuits, not arbitrary noise or continuous-angle dynamics. [S04]

The minimum-certificate result has a different purpose. A 9ρ certificate is enough for a 2^O(ρ) evaluator. It does not identify the true minimum. The source's 2^O(ρ²) algorithm addresses that stronger task for tensors satisfying the signature identity. Keeping those results separate avoids resurrecting an already-solved discovery target or claiming an exact optimizer that the project does not have. [S04]

### 3.2 Width-based evaluation and reusable sampling

For a cut L|R, separate the phase into terms wholly on either side and crossing terms. Write the crossing polynomial as Σ_(A,B) M[A,B] x^A y^B, with nonempty monomial supports A and B. The entries are coefficients over F2. Define the cut rank as rank_F2 M. Sparse elimination computes it from the explicit ANF. [S01]

After fixing one side of the cut, at most 2^w distinct crossing residuals remain. Accumulating assignments with the same residual, with their signs intact, yields these guarantees:

| Task | Precondition | Cost |
|---|---|---|
| Exact signed gap | Supplied binary leaf decomposition, all cut ranks ≤ w | O(4^w poly(s+N)) bit time |
| Exact signed gap | Supplied linear variable order, all cut ranks ≤ w | O(2^w poly(s+N)) bit time |
| Repeated exact samples from a signed representation | Joint phase F(h,y), a layout of width W, and a valid normalized nonnegative public law | Compile O(2^W poly(s+N)); each draw O(N 2^W) integer operations, with polynomial bit overhead |
| IQP sampling via the joint lift | Original phase order has width w | Lifted width W ≤ 2w+2; the worst-case original-width exponent remains 4^w |

The sampler sums hidden variables and signed paths before forming public conditional probabilities. Signed internal weights are not probabilities. Generic public nonnegativity is a mathematical promise; normalization and encountered conditional masses are checked, but the implementation does not certify every possible signed input as a valid probability law. Exact integer rejection incurs expected polynomial random-bit overhead. [S01, local inspection of rankdp.py]

The monomial cut function is **not submodular**. The supplied counterexample has w({0}) = w({1}) = 1 but w({0,1}) = 3 and w(∅) = 0. Consequently, standard layout-discovery theorems for submodular graph cut rank cannot simply be copied into this model. A verified low-width order is an input to the theorem, not a result of an automatic optimum search. [S01]

### 3.3 Shared controls with no supplied hidden basis

The recovery theorem assumes a cubic tensor of the form T = Σ_j α_j ∧ ω_j on V = C ⊕ ⊕_j W_j. The α_j span C*, each private W_j has even dimension at least four, and each ω_j is nonsingular alternating. The polynomial is presented after an unknown invertible linear change of coordinates. Coordinate 4-index Pfaffians of contractions, reduced using Boolean idempotence, recover the whole control covector space. The stated conservative complexity is O(n^8) bit operations with O(n^4) pivot bits. [S01]

This Pfaffian mechanism also appears in the earlier residual report. It should be counted once in the project history. The current continuation combines it with an independently checked shared-control Fourier family and a polynomial evaluator/sampler. It is not a second discovery of the same recovery theorem. [S01, S05]

The demonstrated simulation family has f = h(c) + Σ_j a_j^T (I + α_j(c) A_j) b_j, where h is quadratic, the private half-widths are at least two, and both A_j and I+A_j are invertible. The implementation checks the full polynomial, private locality, polar invertibility, and that the final control-dependent Fourier phase has degree at most two. Arbitrary cross-private quadratic coupling is not covered merely because the cubic tensor passes recovery. More general overlapping inverse pencils remain outside the theorem. [S01]

The indecomposable example has n = 9r − 4, zero radical, and scalar centroid for r ≥ 2. Thus the earlier center-splitting mechanism does not reveal its controls, while the new recovery and verified simulation do. This is a separation from a particular decomposition/enumeration route, not a lower bound against every classical simulator. [S01]

### 3.4 Raw windows and later coherent reuse

The compiler scans raw supported gate lists for certain first-H/diagonal/next-H windows, commutes only justified disjoint operations, and independently verifies each accepted rewrite. Fresh private wires begin in zero; the live input can be entangled. After a window is recognized, later H, X, Z, CNOT, CZ, CCZ and MCZ gates may reuse the resulting registers coherently. Later Hadamards are not all postponed to measurement. [S01, S02]

Local path lowering introduces fresh variables and constraints to avoid uncontrolled dense substitution. The remaining exact amplitude or full-distribution computation is still bounded by its actual width and state budget. Recognition is sound but incomplete; it is not a recognizer for every equivalent noncommuting hidden-basis circuit. [S01]

For the connected chain family, n = 5r and the older global parameter t = 2r, while the chronological frontier remains bounded. This makes the family polynomial for the new route despite a linearly growing old parameter. A simple chain tensor network can also exploit this family, so the example demonstrates the compiler/backend extension without establishing a competitor lower bound. [S01]

## 4. Other results that belong in the aggregation

### 4.1 Expected polynomial sampling versus hard exact probabilities

The residual report constructs explicit hidden-control families with an arbitrary cubic control phase g, O(r) total qubits, and expected polynomial exact sampling. A leaf measurement reveals parity constraints; the remaining dimension K costs 2^K to resolve. A specified parity-code construction makes E[2^K] bounded. Rare outcomes can still leave a large K, so the guarantee is expected time, not a worst-case polynomial bound for every draw. [S05]

A designated amplitude/event retains an exact cubic-gap counting problem. Efficient sampling on this family therefore coexists with hard strong evaluation. This is a meaningful output-contract separation; it does not turn samples into an exact probability oracle. Recovery of the hidden control space is included under the report's promise. [S05]

### 4.2 Improved exponential algorithms

The frontier report derives a deterministic dense-cubic gap bound O*(2^(0.8726n)), with exponential memory. Its transfer gives expected exact full sampling in O*(2^((5000/5637)n)), approximately O*(2^(0.8870n)). A two-layer explicit-cubic signed-parity estimator has exponent cR with c = 21815000/49594231 ≈ 0.439870, multiplied by ε^(−2) log(1/δ); a polynomial-space alternative uses exponent R/2. [S06]

These are improved exponential upper bounds, not 2^o(n) algorithms. The saved report compares them with external announced bounds whose full proof dependencies were not independently established there. This aggregation does not declare them best known or treat an announcement as a verified competitor theorem. Their scope is explicit polynomial descriptions and the specified observable, not arbitrary black-box signs or complete two-layer sampling. [S06]

### 4.3 Older compiler and algebraic mechanisms

The earlier project index records several useful foundations: quandle-action normalization by permutations and binary parities; cocycle enumeration and degree classification; conditional Clifford simulation under conserved Fourier labels; compiler fusion of controlled translations; observable-specific approximation; dynamic stabilizer-nullity methods; and quartic reductions under supplied product structure. Those are retained as separate branches, not added together into one universal guarantee. [S08]

Concrete examples include reducing a specified 1,024-fiber translation construction from 2,048 to 2 fiber Hadamards, and from 3,072 to 2,049 gates overall. These are circuit-synthesis counts, not measured simulator speedups. The braid-action normal form tests the represented action; it is not a general algorithm for braid equality or closure equivalence. Classical low-space gate evaluation does not imply low-cost quantum simulation once interference-producing gates are admitted. [S08]

The preserved recursive factor-tree result uses O*(4^w_tree + 2^(w_tree+d_leaf)) evaluation for its own decomposition parameters. Those symbols are not the new arbitrary-degree monomial width or the conserved-control readout rank. The 136-variable hidden-leaf demonstrations and the newer shared-control family also have different promises. A larger instance in one family is not a stronger theorem for another. [S08]

## 5. Reductions, counterexamples, and corrections

### 5.1 Indecomposability alone does not resolve the general problem

For any cubic f on n variables, define G(x,y,z) = f(x) + z Σ_i x_i y_i. The campaign proves that G has zero radical, scalar centroid, and intrinsic parameter ρ(G) = ρ(f) + 1. Its signed gap satisfies gap(G) = 2^n [gap(f) + (−1)^f(0)]. The construction uses 2n+1 variables and adds n monomials. [S03]

Consequently, an exact evaluator for every radical-free, centroid-indecomposable cubic with a subexponential intrinsic-parameter guarantee would solve arbitrary cubics with essentially the same parameter. The identity is a reduction, not a lower bound. The Fourier calculation overlaps with a known generalized Maiorana–McFarland construction; the combined scalar-centroid, exact-parameter, and counting-transfer statement is the narrower contribution to compare. [S03, P09]

### 5.2 Exact amplitudes, events, and samples have a proved bridge

For an affine event LZ=b, the doubled phase can be written g(x,t) = f(x) + f(x+L^Tt) + b·t. Its intrinsic parameter obeys ρ(g) ≤ min(rank L, 2ρ(f)). The event probability is the normalized signed amplitude of this phase, with the report's normalization. Sequential exact conditionals then produce a full sample, and the dyadic IQP law admits the stated bounded random-ticket construction. [S03]

This transfers a hypothetical general exact-amplitude algorithm to exact events and samples with controlled parameter growth. It does not prove the reverse implication from efficient weak sampling to exact counting. Arbitrary affine events can also destroy a particular block layout; the implemented block sampler charges its event fallback separately. [S03]

### 5.3 Specific failed shortcuts stay failed

- A nonzero auxiliary kernel K2 does not force decomposability; the campaign supplies a seven-variable counterexample. Active dimension and contraction rank are not bounded by ρ alone. [S03]
- The latest note rejects a development proposal based on common contraction kernels, because private orthogonality constraints can remove the intended subspace. This wording does not retract every older hidden-basis theorem or the distinct 136-variable benchmark. [S01, S08]
- An incorrect supplied rank hint can silently produce a wrong answer if not independently checked. The retained six-variable example f=abc+def with rank hint one exposes this. Full cubic restriction verification is essential. [S08]
- A low-degree fast path must validate degree before accepting raw input. A preserved quartic-input audit found a shortcut needing rejection. [S08]
- A fixed reusable physical compression gadget is obstructed by the reported product-resource family. That is a restriction on that model, not an unconditional lower bound on all classical simulation. [S06]

The latest sparse positive-gap reduction establishes a conditional implication: **if ETH holds**, a generic 2^o(w) or 2^o(t) strong evaluator on all relevant inputs would contradict it. The condition must remain explicit. This aggregation neither certifies contemporary claims about ETH itself nor uses them to announce a general quantum-simulation result. [S01]

### 5.4 A small strengthening found during this audit

The current note states weaker linear lower bounds on ρ for two structured examples. Carlet–Feukoua–Sălăgean, Theorem 9, proves that a sum of r disjoint cubic monomials has minimum degree-drop codimension exactly r. [P03]

For the shared-control example, restrict to the coordinate controls and one symplectic pair from each coordinate block, with other private coordinates zero. The restricted cubic is a sum of r disjoint triples. Intersecting any global quadratic-restriction space with that subspace cannot increase codimension. Thus ρ ≥ r; setting the controls to zero gives ρ ≤ r, so **ρ=r**.

For the dense example f = Σ_i a_i b_i c_i + (Σ_i a_i)(Σ_i b_i)(Σ_i c_i), additionally intersect a quadratic-restriction space with Σ_i a_i=0. The product term vanishes at a cost of at most one codimension. The same theorem gives **r−1 ≤ ρ ≤ r**. These are audit corollaries of an established theorem and the displayed families, not claims of a new independent lower-bound technique. The original saved note's weaker bounds are not silently rewritten. [S01, P03]

## 6. Benchmark evidence

### 6.1 Latest structured families

All times in this section are milliseconds unless marked seconds. These three families are synthetic, with no optimized external comparator in their CSVs. Preparation and warm-query measurements answer different questions.

| Family and largest retained input | Discovery / preparation | Warm full sample | Selected amplitude |
|---|---|---|---|
| Shared controls: 68 qubits, 8 controls, 25,975 ANF terms | 13,005.737 ms discovery and verification | 0.197067 ms | 0.088103 ms |
| Local coherent reuse: 640 qubits, 2,175 gates, old global t=256 | 9.231615 ms lowering plus 5,151.141876 ms sampler preparation | 303.423764 ms | Not timed in this CSV |
| Dense structured phase: 60 qubits, 7,980 terms, monomial cut rank 7 | 10,822.707197 ms reusable-sampler preparation | 12.411726 ms | 104.904284 ms |

Sources: [S10–S13]. The dense amplitude timer is a median of three calls and excludes RankIQP construction and the separate width calculation. Its sampler preparation is a different task. The shared-control generation/scrambling is outside the timer; recovery receives no hidden basis, control count or partition. The dense case receives its triple-contiguous variable order, so it does not benchmark optimal-order discovery. Blank comparator cells in the retained data mean unmeasured under script size thresholds, not timeouts.

At the largest sizes, preparation is one timed call. Shared samples and amplitudes are medians of 20 warm calls; coherent and dense samples are medians of eight. Coherent lowering is median three. Smaller sizes have additional preparation repetitions as recorded in the data. The current archive reports Python 3.13.5/GCC 14.2.0/Linux x86-64, but not a CPU model or process peak RSS for these series. Peak retained table states are not bytes of memory. [S13, benchmark.py and benchmark.log]

The dense family has primal graph K_(r,r,r), treewidth 2r, and monomial width at most seven in the stated order. At 60 variables the recorded primal treewidth is 40. This illustrates a useful difference between representations, while its explicit algebraic factorization can also help other simulators. [S01, S12]

### 6.2 Large historical demonstrations

| Experiment | Retained measurement | Interpretation |
|---|---|---|
| Cached instrument, 1,152 qubits and 13,720 gates | 2,212.196405 ms preparation; 6.058432 ms cached sample; 616.144187 ms uncached sample | 101.700271× internal caching gain; one prep and arithmetic means of ten samples. |
| Separate 1,152-qubit benchmark | 13,635 gates; 2,214.708804 ms preparation; 6.172236 ms/sample | Different retained workload, mean five samples. Do not splice this row into the cache experiment. |
| Hidden-leaf original, 136 variables, 8 controls | 209,636 terms; 13.106 s preprocessing; 4.722 ms amplitude; 13.003 ms sample | Historical index record, different promise from the current shared-control example. |
| Hidden-leaf rerun, 136 variables | 210,020 terms; 7.392 s preprocessing; 2.285 ms amplitude; 6.745 ms sample | Different seed/host context; not an optimization ratio against the original. |

Sources: cache and benchmark members of [S13], standalone [S22, S23], and the separately audited index [S08] for the 136-variable records. The current audit did not independently rerun the latter.

The retained generic negative controls are also informative: unplanted random cubic amplitude fallback grows from 1.225 ms at eight variables to 18.836 ms at twelve, 303.851 ms at sixteen, and 3,655.219 ms at twenty. These are single-instance observations, not an asymptotic fit, but they contradict an interpretation that every cubic automatically receives the structured fast path. [S23]

### 6.3 Internal speedups and their counterexamples

The earlier **42.360–166.338×** star-family improvement is search plus evaluation against an **in-house compact quadratic-SOP reference**, with explicit affine factors available to both. The project total sums separate three-run median search and evaluation times; SOP is a single run. Input generation and shared ANF construction are excluded; SOP gadget compilation and decomposition are included. It is not a timing comparison with the optimized implementations of the cited papers. The evaluator supplied with the intended certificate is faster on every star row. On 18 disjoint qubits, factor search plus evaluation instead takes 252.879869 ms versus compact SOP's 2.423224 ms, a **104.357× loss**. [S16]

The **97.098×** recursive result is 134.5969 ms for global conditioning divided by 1.3862 ms for recursive preprocessing plus evaluation at 37 variables. Against the stronger supplied-minimum-certificate comparator, 101.7022 ms, the ratio is **73.368×**. The source uses three-run medians except the two largest completed baseline cases, including these 37-variable baselines, which use one run. The recursive method loses on the two smallest completed cases. At 385 variables, its 72.2923 ms total consists mostly of 69.8478 ms planning; quoting only 2.4445 ms evaluation would hide that cost. [S17, S18, S25]

### 6.4 No-hint public-graph scalar tasks

The original no-hint comparison uses public Florentine and karate graphs. Every timed call starts from frozen graph JSON and includes construction, lowering, recovery attempts, verification/setup and scalar readout. Imports, fixed-file disk reads, installation, and one-time compilation of the reusable C++ executable are excluded. There is one warmup and seven shuffled timed repetitions. These medians were recomputed from the retained CSV. [S14, S15]

| Task | Graph | Project median | Matched completed comparator | Outcome |
|---|---|---|---|---|
| Quadratic all-zero probability | Florentine, 15 qubits | 0.3581 ms | Stim 0.1637 ms | Project 2.188× slower |
| Quadratic all-zero probability | Karate, 34 qubits | 1.9054 ms | Stim 0.2577 ms | Project 7.395× slower |
| Cubic signed zero amplitude | Florentine | 0.3703 ms, native-then-coordinate | Compiled elimination 0.0588 ms | Project 6.295× slower |
| Cubic signed zero amplitude | Karate | 3.9653 ms, native-then-coordinate | Compiled elimination 0.2200 ms | Project 18.021× slower |
| Fixed depth-one QAOA objective | Florentine | 293.0486 ms, dense fallback | Aer MPS 5.9942 ms | Project 48.888× slower |
| Same QAOA task | Karate | Refused by configured project dense cap | Specialized edge formula 0.0873 ms; Aer lightcone 85.7215 ms | No completed project timing |

The graph/angle-specific QAOA edge formula is faster still on Florentine, 0.0431 ms. The task is one objective at γ=π/4 and β=π/8, not optimization, general-depth QAOA, or full sampling. The cubic exact amplitudes agree at 9/16 and 27/512. Native rank-gap recovery fails within its configured rank-attempt cap; the coordinate fallback finds verified covers of size two and seven, not proved minimum. Its standalone time is lower than native-then-coordinate because the latter includes the failed first attempt. [S14, S15]

These are unplanted public graphs, but the triangle-phase oracle was constructed to exercise cubic simulation; this is not a broad independently authored application-circuit corpus. The C++ comparator also benefits from a different implementation language. Numerical Aer/MPS results and exact integer/fraction results must retain their different arithmetic guarantees. [S14]

### 6.5 Later full-sample campaign

The later campaign changes the output contract to complete samples and uses three fresh-process repetitions. It records compilation, a first sample, 20 subsequent samples, and a selected amplitude where supported. The following medians are taken from the campaign report; this audit did not recompute them from its 195 raw final/comparison records. [S03]

| Workload and method | Cold compile | First sample including compile | Warm full sample |
|---|---|---|---|
| Scrambled ρ=1, n=24, new fiber path | 173.067 ms | 288.380 ms | 119.283 ms |
| Complete-graph cubic blocks, n=24, cut-rank path | 9.047 ms | 9.190 ms | 0.11497 ms |
| Same n=24 input, supplied centroid baseline | 16.208 ms | 18.480 ms | 2.44190 ms |
| Complete-graph cubic blocks, n=48, cut-rank path | 70.355 ms | 70.674 ms | 0.29235 ms |

At n=24, the cut-rank warm gain is **21.239×**, while the first-use gain is **2.011×**. At n=48, baseline refusal, the statevector size policy, and the Aer **complete-worker** 15-second timeout are different outcomes. That timer includes compilation, first sample, 20 samples and amplitude extraction; it does not establish that Aer cannot produce a first sample within 15 seconds. [S03]

The same campaign retains losses: at n=12, the new fiber path takes 8.367 ms per warm sample versus 4.472 ms for the baseline. Karate quadratic samples cost about 1.66 microseconds in exact Python versus 0.603 microseconds in Stim's bulk mode. Aer MPS handles karate triangles where the project portfolio refuses, with 56.330 ms first-sample cost and 0.86184 ms per sample averaged over a fresh 20-shot execution that includes state preparation. Those bulk and first-use numbers should not be compared as though they were identical timing contracts. [S03]

### 6.6 What the application demonstrations establish

Bernstein–Vazirani is represented by an explicit Z-gate oracle, so the public circuit description exposes the answer string. This is a valid circuit demonstration but does not test the black-box hidden-string query model. Aer BV64's default target restriction is not a mathematical MPS limitation. [S03]

The Grover subset-sum demonstration visits all 2^n masks each round, with O((k+1)n2^n) classical work. It establishes functional simulation, not an algorithmic speedup for the simulator. The separate 65-qubit, 19,900-gate hidden demo receives codimension hint one and then verifies its certificate. It must not be described as a no-dimension-hint benchmark. [S19]

**Overall empirical assessment:** the project has useful workload-specific exact capabilities and strong internal optimizations. The retained external comparisons do not support “faster than the best classical simulator” as a general claim. The newest discovery/width families need matched optimized external comparisons before assigning practical superiority.

## 7. Prior-art comparison by contribution

The comparison below uses actual theorem/algorithm statements in primary sources. A negative search is not proof of novelty. “No equivalent result found” refers to the sources inspected and does not establish publication priority. The source index provides stable URLs and theorem numbers.

| Exact contribution being compared | Strongest overlap and surviving distinction | Verdict |
|---|---|---|
| Cubic path sums; evaluate after fixing a hitting set | Montanaro, Propositions 6 and 13–14, establishes cubic-gap hardness, supplied hitting-set evaluation, and linear-change invariance. | Established ingredients. This does not itself supply the project's particular factor-space or intrinsic discovery algorithms. |
| Supplied quadratic-restriction subspace; hidden planted-space recovery | Bläser et al., Theorem 41, evaluates with a supplied basis in O(2^(n−h)n³). Theorem 67 recovers a random planted space under a dimension/distribution promise in O(hn³2^(n−h)). | Evaluation already established; distributional recovery does not establish worst-case intrinsic discovery or the current shared-control promise. |
| Hyperplane recovery; disjoint-triple degree-drop bound | Carlet–Feukoua–Sălăgean, Theorems 15 and 9, provide the relevant algebraic characterization and disjoint-monomial result. | Established. The audit's strengthened family bounds are direct consequences with the restrictions shown above. |
| Intrinsic average-rank certificate | Lampert, Theorem 1.2, gives slice rank ≤ 5α + 4 log_q(α+1) + 29 and contraction-derived covectors. The project's symmetric isotropic bound and deterministic 9ρ certificate require their own argument. | Closely related technique. No equivalent full project algorithm found in the checked sources; numerical-refinement priority remains unconfirmed. |
| Arbitrary-degree monomial cut-rank DP | Cheng et al. explicitly permit higher-degree BDD traversal but prove the quoted width bound for quadratic polynomials. De Colnet et al. prove the quadratic supplied-layout 2^w/4^w bounds. | Quadratic specialization already established. The higher-degree sparse-ANF width guarantee is the narrower distinction; optimal-layout discovery is not supplied. |
| Representation-aware contraction and factor rank | Geerts et al., Theorem 6.10, assumes a compatible gate representation and supplied plan. Factor Rank, Proposition 4 and Theorems 18/20, concerns rational truth-table cut rank and supplied tensor representations. | General contraction principles overlap. They do not automatically construct the project's sparse-ANF representation or recover its hidden controls. |
| Pfaffian control-span recovery plus verified shared-control Fourier simulation | Low-rank contraction, Boolean linearization, quadratic Fourier identities, and centroid methods are related ingredients. | No equivalent combined promise-and-discovery theorem found in the checked sources. Novelty remains provisional; full lower-degree verification is part of the claim. |
| Indecomposable extension and exact ρ+1 transfer | The spectrum follows a generalized Maiorana–McFarland calculation; the scalar-centroid and exact-parameter combination needs the project's proof. | Spectrum is a direct specialization; no equivalent combined reduction found in the checked sources. |
| Reusable signed sampler and raw-window compiler | Weighted counting, conditional sampling, path sums, and coherent contraction are established techniques. | Specific implementation/guarantees remain to compare directly; no blanket “new sampling principle” claim. |

Sources: [P01–P10], with project claims in [S01, S03, S04, S07]. Correctness, novelty, and significance are separate: a complete project proof is not evidence that nobody proved the result before, and an overlapping method is not evidence that the exact discovery guarantee was already obtained.

The sign truth-table matrix has rational rank at most 2^w because there are at most 2^w residual signatures up to an overall row sign. This gives a representation relationship. It does not turn existence of a small tensor representation into an algorithm that constructs it from sparse ANF in the claimed time. That missing construction is precisely why matrix names or shared terminology cannot establish equivalence. [S01, P08]

## 8. Implementation and validation status

The newest archive exposes SharedPlan, LocalCircuit, RankIQP and compile_iqp_sampler. The core uses standard-library exact arithmetic; NumPy is used for independent finite verification. Input polynomials are bit-mask ANFs, and bit ordering and amplitude normalizations are documented. Unsupported certificates raise ValueError; configured state-budget exhaustion raises OverflowError. These are explicit refusals, not hidden approximation. [S02]

The latest recorded verification log reports 240 arbitrary-degree gap cases, 552 IQP amplitude/full-probability checks, 112 marginal checks, 16 scrambled shared-control recognitions, 768 shared Walsh amplitudes, 48 cross-basis amplitudes, 630 raw-circuit probability/statevector-amplitude checks, and 64 coherent-reuse amplitude comparisons. It also records unsupported-input rejections, the non-submodularity counterexample, and 20 sparse #3SAT gap reductions. The 1,500 statistical shots are explicitly labeled statistical, not a proof of exactness. These categories must not be summed into a count of independent theorem validations. [S09]

The broader campaign includes exhaustive small cubic tensors, conditional laws, extension spectra, and an independent Aer lowering comparison. Its recorded 18,640 amplitudes and 37,264 prefix probabilities use a declared absolute tolerance, while exact project fractions and exact conditional-law checks supply different evidence. The observed numerical errors are finite-test measurements, not all-input total-variation guarantees. [S03]

This audit inspected safeguards in the latest signed automaton and shared-control verifier, reconciled benchmark units and records, and checked primary prior-art theorem statements. It did not run a Lean kernel on these theorems or rerun all simulator suites. No formal certification, external peer review, GPU competition, or production PennyLane compatibility is claimed.

## 9. Current limits and next dependencies

**Unrestricted subexponential intrinsic simulation.** The missing result is an exact evaluator for every explicit cubic phase with total lowering, discovery, verification, preparation and query cost 2^o(ρ) poly(s). The indecomposable reduction and event bridge precisely constrain what would be sufficient. A special polynomial family with ρ=Θ(n) does not resolve the arbitrary-instance problem. [S03]

**Layout discovery.** The arbitrary-degree DP needs a good supplied order or tree. Its non-submodular cut function blocks an immediate transfer of standard graph-layout machinery. A useful next theorem must include the cost and guarantee of actually finding an order, or state a narrower recognizable family. [S01]

**Broader hidden-control structure.** The current polynomial solver verifies a particular Fourier family. Arbitrary overlapping inverse pencils, cross-private couplings, and unrestricted hidden-basis noncommuting circuits still require new arguments. The rejected kernel shortcut cannot substitute for such an argument. [S01]

**Exact optimum versus usable certificate.** Single-exponential discovery of a constant-factor intrinsic certificate is already in the project. Improving exact minimum-certificate search from 2^O(ρ²) to 2^O(ρ) is a different remaining target. [S04]

**Practical integration and application coverage.** A common interface can dispatch among these exact methods, but preparation, fallback budgets, output contracts and certificate verification must remain visible. The newest synthetic families still need direct comparisons with optimized external engines on matched outputs. The graph QAOA and IQP results do not establish broad performance on larger-depth QAOA, chemistry VQE, Shor, noisy dynamics, or arbitrary circuits. [S01–S03, S14]

## 10. How to use this package

The PDF and Markdown contain the same consolidated findings. The benchmark CSV preserves individual methods and measurement scopes; it is not a ranking across unrelated tasks. The claims CSV separates input promises, discovery, evaluation, validation, and current status. The source index records exact source identities and versions so repeated filenames cannot silently substitute a different experiment.

The current implementation archive is iqp_recursive.zip [S13]. The broader public-input comparison and reduction campaign is iqp_residual_campaign.zip [S21]. Earlier branches are retained as evidence and separate implementations. This aggregation is the map across them; it is not an assertion that all their capabilities are already integrated in one package.

### Evidence statement

Prepared from current source reads, retained logs and CSVs, targeted code/proof inspection, and a bounded primary-source prior-art comparison on December 10, 2026. Arithmetic comparisons in this aggregation are recomputed from the retained measurements. The original benchmark runs and mathematical derivations retain their original evidentiary status.


## 11. Sources

The source index and sources.json preserve exact IDs, versions, and archive members. The following links identify every source key used above.

- **P01** — [Quantum circuits and low-degree polynomials over F2](https://arxiv.org/pdf/1607.08473); Montanaro; Propositions 6, 13, 14; Corollary 15.
- **P02** — [Verifiable quantum advantage based on polynomials with planted structures](https://arxiv.org/html/2609.39918v1); Bläser et al.; Theorems 41, 67; Appendix A.
- **P03** — [The stability of the algebraic degree of Boolean functions when restricted to affine spaces](https://link.springer.com/article/10.1007/s10623-025-01702-z); Carlet, Feukoua and Sălăgean; Theorems 9 and 15.
- **P04** — [Slice Rank and Analytic Rank for Trilinear Forms](https://arxiv.org/html/2404.19704v2); Lampert; Theorem 1.2 and rank-drop lemmas.
- **P05** — [Breaking the Treewidth Barrier in Quantum Circuit Simulation with Decision Diagrams](https://arxiv.org/html/2510.06775v2); Cheng et al.; Theorems 3–4; supplementary Proposition S1.
- **P06** — [Quadratic Sums-of-Powers for Fixed-Parameter Tractable Quantum-Circuit Simulation](https://arxiv.org/html/2605.29944v2); de Colnet et al.; Theorems 2–3; Appendix D.
- **P07** — [Unifying and Extending Strong Simulation of Quantum Circuits](https://arxiv.org/html/2610.00547v1); Geerts et al.; Theorem 6.10.
- **P08** — [Factor Rank: A Canonical Algebraic Generalization of Tree Decision Diagrams](https://arxiv.org/html/2611.10842v1); de Colnet and Szeider; Proposition 4; Theorems 18 and 20.
- **P09** — [Quantum algorithms for highly non-linear Boolean functions](https://arxiv.org/pdf/0811.3208); Rötteler; Corollary 3 and Lemma 4, including the Fourier proof.
- **P10** — [Finding isomorphisms between trilinear forms, slightly faster](https://csrc.nist.gov/csrc/media/Events/2024/fifth-pqc-standardization-conference/documents/papers/finding-isomorphisms-between-trilinear-forms.pdf); Narayanan, Qiao and Tang; Section 5.2, low-rank isomorphism invariants and heuristic costs.
- **S01** — [RESEARCH.md](https://chatgpt.com/library?file_id=libfile_fde3_f-b25cece4c24481918ff72793a6911ced_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 4.
- **S02** — [README(20261210-211821).md](https://chatgpt.com/library?file_id=libfile_fde3_f-59902a033c048191b60c47c0d628384d_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S03** — [iqp_residual_campaign_report.md](https://chatgpt.com/library?file_id=libfile_fde3_f-203147aa334c8191bb60ebdefcdcc61a_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S04** — [REPORT(20261210-052911).md](https://chatgpt.com/library?file_id=libfile_fde3_f-6166265225a8819194fb88085fdd4227_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S05** — [iqp_residual_report.pdf](https://chatgpt.com/library?file_id=libfile_fde3_f-d5884f9fea508191bdef387d2e8f4f2f_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S06** — [quantum_research_frontier.pdf](https://chatgpt.com/library?file_id=libfile_fde3_f-47bf08c6bb288191857a04915ad2c08e_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S07** — [REPORT(7).md](https://chatgpt.com/library?file_id=libfile_fde3_f-c7fb8b6547f08191b911ade099b67472_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S08** — [quantum_compiler_simulator_index.md](https://chatgpt.com/library?file_id=libfile_fde3_f-cbc38abf3b308191ae445e7fe0b8fd98_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 1.
- **S09** — [verify.log](https://chatgpt.com/library?file_id=libfile_fde3_f-71659dcb8f088191b48785e05893dda9_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 2.
- **S10** — [shared_benchmark.csv](https://chatgpt.com/library?file_id=libfile_fde3_f-48db6624c2108191a3109ef2700cd028_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 1.
- **S11** — [coherent_benchmark.csv](https://chatgpt.com/library?file_id=libfile_fde3_f-2834e207759c8191a3865b87ffd30f90_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 2.
- **S12** — [dense_benchmark.csv](https://chatgpt.com/library?file_id=libfile_fde3_f-c28b8a08cad48191a0066e1f0ce2a45d_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 1.
- **S13** — [iqp_recursive.zip](https://chatgpt.com/library?file_id=libfile_fde3_f-ece47ca73f2881919e32a8d4cfa0d2b1_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S14** — [REPORT(20261210-172510).md](https://chatgpt.com/library?file_id=libfile_fde3_f-25400308e4208191bfaac48ce5f289c4_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S15** — [timings.csv](https://chatgpt.com/library?file_id=libfile_fde3_f-6dd763d67bac819184e244f1846da534_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S16** — [quantum_simulator_comparison.zip](https://chatgpt.com/library?file_id=libfile_fde3_f-b4e46d3779cc8191a6459b065f370ad8_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S17** — [run.log](https://chatgpt.com/library?file_id=libfile_fde3_f-342bc597a4c4819192cd0359b3ad368b_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 3.
- **S18** — [results.csv](https://chatgpt.com/library?file_id=libfile_fde3_f-30e8f2299288819181a4d872d908255b_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 2.
- **S19** — [README(20261210-171640).md](https://chatgpt.com/library?file_id=libfile_fde3_f-87f699b7d274819187b740fb01f6735f_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S20** — [nohint_quantum_benchmark.zip](https://chatgpt.com/library?file_id=libfile_fde3_f-cf6eb548399c8191b9fde3edb7dd375a_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); associated archive.
- **S21** — [iqp_residual_campaign.zip](https://chatgpt.com/library?file_id=libfile_fde3_f-b7ad690549f8819183a99b77ac7c4e4c_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); associated archive.
- **S22** — [cache_comparison.csv](https://chatgpt.com/library?file_id=libfile_fde3_f-7feec7a12f7c81918446f113fbcf8d34_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S23** — [benchmark.csv](https://chatgpt.com/library?file_id=libfile_fde3_f-cfeee0441c848191ade2b12211f34400_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S24** — [hidden_benchmark.csv](https://chatgpt.com/library?file_id=libfile_fde3_f-9337e6fd2228819180e371d3c62612ff_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
- **S25** — [README(20261210-144434).md](https://chatgpt.com/library?file_id=libfile_fde3_f-53d70e3bf620819198da9e2d9b941808_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal); version 0.
