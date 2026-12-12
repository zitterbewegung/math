# Exact simulation of dense IQP phases with a low-width residual

## Outcome and model

This release adds a certified reduction for one scalar phase sum, an exact selected IQP amplitude, a computational-basis event, and a full output sample. It runs on the public gate list through the existing unified simulator and PennyLane device. For the dense square-grid family below, its asymptotic bound is `poly(s) 2^O(√r)` bit operations for a selected amplitude or event; the implemented conditional sampler has this bound in expectation per full sample. Here s includes the explicit input and declared variable count, and r is the minimum codimension of a linear subspace on which the restricted Boolean polynomial has degree at most two. Arbitrary dense cubic residuals and general circuits retain exponential worst-case behavior. The experiments exercise finite members of the family.

## Removing a global Hamming-weight phase

Set ω = exp(iπ/4). For a squarefree Z8 phase P in m Boolean variables, the scalar is S(P) = Σₓ ω^P(x). In every degree d ≥ 2 with at least four possible monomials, count coefficients over **all** C(m,d) monomials, including implicit zeros. Select a nonzero coefficient c_d only if it has a strict majority. Set g(h) = Σ_d c_d C(h,d) modulo eight and R(x) = P(x) − g(|x|). This identity follows from counting the degree-d squarefree monomials which equal one. As each selected layer has fewer than twice as many possible monomials as present entries, subtracting it requires polynomial bit work in the public ANF. The implementation scans every attainable h to verify g(h) = g(h mod 8). If it fails or no layer qualifies, this particular reduction declines. It does not search over changes of basis or subsets of variables.

For k = 0,…,7 form the four-integer cyclotomic value B_k = Σ_{h=0}^7 ω^{g(h)−kh}. Fourier orthogonality gives

```text
8 S(P) = Σ_k B_k S(R + k|x|).
```

Only nonzero B_k contribute. A sector adds unary phases, so every sector shares the same interaction graph after isolated vertices are included. Integer division by eight in the final cyclotomic basis is exact and is checked in code. The mask-level phase-sum reduction also applies to compiled residuals of general supported circuits when their public phase has this form. The relevant m for an arbitrary compiled circuit counts its path variables, which can exceed its qubit count.

## Computing the width and paying for it

Each monomial is a factor with its variables as scope. The residual primal graph connects each pair of variables in a factor. For a given elimination order, repeatedly form a bucket of factors containing the next variable, multiply them, sum over that bit, and return the resulting factor on its remaining neighbors. The largest number of remaining neighbors at an elimination step is its induced width w. This is an upper bound on treewidth. It is a certificate for a particular contraction, independent of any optimal-width claim. A direct finite-sum rearrangement proves correctness over Z[ω].

One order costs `poly(s) 2^(w+1)` bit operations, including planning/verification polynomial in the explicitly represented graph for a fixed order. Each intermediate table entry sums products of input unit phases over eliminated assignments. These contributions involve disjoint eliminated variable sets when multiplied. Equivalently the entry is a partial assignment sum. Its four integer coefficients have O(m) bits up to constant overhead. Full assignment tables require exponential storage in w, with an additional polynomial factor for live tables. Growing w also requires increasing configured work, table and memory budgets. A fixed-cap executable may decline to the legacy path or exhaust a budget. Finite caps do not constitute an asymptotic guarantee for unbounded families.

## Marginals and sampling

For a literal IQP sandwich U = H^⊗n diag(ω^P) H^⊗n with basis input u, A(y) = 2^(−n) Σₓ ω^{P(x)+4(u⊕y)·x}. For a specified event on k output wires E, introduce x and x′ with xᵢ=x′ᵢ outside E. The sum over every unmeasured output enforces exactly those equalities. The event probability is

```text
2^(−n−k) Σ_{x,x′ with equal unmeasured coordinates}
  ω^[P(x)−P(x′) + 4 Σ_{i∈E}(uᵢ⊕yᵢ)(xᵢ+x′ᵢ)].
```

The unmeasured inputs' signs cancel. Expand the symmetric parts of x and x′ separately. The weights are B_k conjugate(B_l)/64 and the extra phases are unary. There are at most 64 width contractions; Hermitian symmetry can combine paired terms. Normalization produces an exact element of Q(√2). The doubled graph has a vertex for each unmeasured input and two for each measured input. If a verified residual order has width w, eliminating the copies of a vertex adjacently gives width at most 2w+1. One proof replaces every vertex in every filled elimination bag by its at most two copies, with copies made adjacent. The actual doubled factors are subgraphs of that construction. In particular the bound applies to the implementation's adjacent-copy natural order when the original natural order has width w. On other inputs the actual certified doubled order governs the executable.

Querying prefix masses gives an exact full draw with at most n prefix queries for each sample. Existing fair-bit Bernoulli comparisons refine dyadic intervals until decided; their expected random-bit work is polynomial, including for irrational probabilities. This is an expected per-sample bound. Computing a complete distribution still entails writing 2^n numbers. For rotated readout bases, the device invalidates the computational-basis IQP shortcut and uses the valid rotated contraction.

## Dense family and the intrinsic parameter

Let n=L² with L a positive multiple of three. Take the real sign IQP phase (use 4f as the Z8 phase)

```text
f(x) = e₃(x) + D(x) + Q_grid(x)  over F₂,
D(x) = Σ_{j=0}^{n/3−1} x_{3j} x_{3j+1} x_{3j+2}.
```

Here e₃ contains every triple and Q_grid is the sum of pair products over the horizontal and vertical edges of the square in row-major order. Input is just the expanded gate list: a CCZ for each triple left after cancellation and a CZ for each grid edge. There are Θ(n³) gates, the raw primal graph is complete for n≥9, and no grid dimensions, background or tree decomposition are supplied to the simulator. Each pair occurs in n−2 triples before cancellation and loses at most one. The coefficient majority recovers e₃. Its value is C(h,3) mod 2, with period four. The remaining scopes have index span at most L. Eliminating in natural order keeps later neighbors in the next L positions because filling edges inside that interval preserves the bandwidth bound. This proves w≤L; the doubled width is at most 2L+1. A fixed-width strip gives a polynomial-time subfamily.

To check r rather than substituting n for it, let t=n/3. The direct sum D has minimum degree-drop codimension t by Carlet, Feukoua and Sălăgean, Theorem 9. Their statement is for affine spaces; the top homogeneous derivative is translation invariant, so a degree drop on any translate gives the same top-degree drop on its direction. Lower degree Q_grid has no effect on r. In the Boolean ring e₃=e₁e₂: each triple occurs three times and each repeated-index pair twice. Thus e₃ vanishes on the even-parity hyperplane. Intersecting any degree-drop subspace for f with that hyperplane loses at most one dimension and makes it a degree-drop space for D. This shows r(f)≥t−1. Starting instead with a degree-drop space for D gives r(f)≤t+1. Hence r=Θ(n), proving the bound claimed above. Theorems concerned only with small r do not automatically yield this exponent on this family.

Reference: <https://link.springer.com/article/10.1007/s10623-025-01702-z>

## A direct failure of the discovery criterion

For even n≥6, include exactly the CCZ triples {i,j,k} with i+j+k even (zero-based labels). Reversing the labels exchanges even and odd triple sums, so exactly half the cubic coefficients are nonzero. Every pair lies in a present triple: the required parity class has at least three members and the pair excludes at most two. The rule detects no strict majority and the raw graph is K_n with width n−1 for every order. This family itself has a two-class symmetry. It disproves a universal guarantee for this detector and motivates the two-class detector below. It gives no lower bound for other methods.

## Boundary of the result

The earlier project reduced unrestricted signed cubic amplitude evaluation to centroid-indecomposable, zero-radical cubics at cost r→r+1. The new reduction does not guarantee a sparse residual of sublinear width for those inputs. A separate known reduction from sparse #3SAT to cubic phase gaps shows the consequences of a universal algorithm. Conversely, creating an auxiliary for each monomial to apply a general k-CNF counter can increase the variable count to Θ(n³); a subexponential bound in this new count does not give a subexponential bound in r. Neither #P-hardness nor a conjectural ETH/#ETH premise establishes unconditional impossibility.

The Fourier transform, treewidth contraction and general exact-inference treatment of cardinality potentials are prior methods. Our concrete contribution is the representation, certificate discovery, doubled-wire measurement implementation and tested composition in this simulator. The asymptotic family result is a derivation using those methods and the cited degree-drop theorem. See research/PRIOR_ART.md for the comparison with source-level algorithms and current conditional results. No priority claim or machine-checked proof is made.

## Experiments on the installed algorithm

The grid benchmark's input is the expanded native gate list and a fixed selected output on each size. The comparison uses the same source with the extension disabled and enabled. Successful runs include compilation and are the median of three fresh instances. A budget-exceeded configuration stops after its first trial. The two-second limit covers cumulative active contraction cooperatively; compilation, some preprocessing and the interior of an existing Python closure can extend total wall time. A budget exit is censored data, so no finite speedup ratio is inferred for those rows.

| Grid | Gates | Previous end-to-end | New end-to-end | New compile / query medians | Accepted actual width |
|---|---:|---:|---:|---:|---:|
| 3×3 | 111 | 17.7 ms | 6.7 ms | 2.5 / 3.7 ms | 3 |
| 3×4 | 257 | 104.3 ms | 15.2 ms | 9.0 / 6.2 ms | 4 |
| 3×6 | 873 | Budget exceeded | 77.1 ms | 68.1 / 8.8 ms | 4 |
| 4×6 | 2,102 | Budget exceeded | 479 ms | 460.9 / 16.5 ms | 5 |
| 6×6 | 7,260 | Budget exceeded | 92.2 ms | 52.6 / 40.8 ms | 7 |
| 9×6 | 24,987 | Budget exceeded | 265 ms | 183.0 / 81.8 ms | 7 |
| 9×9 | 85,599 | Budget exceeded | 1.80 s | 700.2 / 1,087.0 ms | 9 |

For 81 qubits, removing the weight background reduced 85,437 nonzero terms to 171; each of four nonzero Fourier sectors had feasible width. The planner declined the raw graph. The independent integer row-transfer oracle gave the same signed gap, 468,151,435,264, in about 0.10 s. That oracle takes the grid dimensions and the generating formula directly; its time demonstrates the efficiency available when the structure is already known. Its result is checked for every benchmark row. Timings are single-host observations; separate stage medians need not sum to the median total.

All 11 previous probability fixtures matched with both settings, including the frozen Florentine and karate graph encodings and a previous coherent hidden-window case. Some accelerated executions were slower, including the scrambled GF(4) fixture. The 24 independent random cubic controls (10 or 12 qubits, fair inclusion of each cubic, width cap 3) all matched brute force; zero completed with the Fourier route. In a separate seeded 12-qubit PennyLane full-register sample, an exact enumerated Walsh transform reproduced every measured prefix mass; the last probability was 25/65536. Timing for that one warmed-import QNode call was 0.400 s. Tests include complex phases, every four-wire event for several basis inputs, sampled arrays, rejection and fallback, cyclotomic brute-force comparisons and the previously released integration suite.

## Extension to two hidden classes

One limitation of a single global count is exposed by the even-triple example above. The second opt-in detector searches for a cubic Boolean coefficient pattern

```text
a_ijk = b + c_i + c_j + c_k + error_ijk      (mod 2).
```

The simulator receives neither the labels c_i nor a proposed partition. Let t be the number of disagreements in the cubic coefficient table, with missing Boolean coefficients read as zero. Fix c_0=0, which is possible by swapping all labels and toggling b. For each i≠0 take the majority of a_0uv + a_iuv over pairs {u,v} disjoint from {0,i}. For fixed i the recovery pairs use disjoint coefficient locations, so at most t votes are corrupt. Therefore 2t<C(n−2,2) suffices simultaneously for all labels. A further majority of a_ijk+c_i+c_j+c_k recovers b, since this threshold also implies 2t<C(n,3) for n≥4. Reconstruct the cubic background, count the actual disagreements and check the threshold. Discovery takes O(n³) coefficient probes plus polynomial mask/bit costs; it is deterministic. This is a sufficient recovery guarantee. The implementation obeys explicit scan and planning caps. Label choices related by a global swap represent the same background.

For class-zero and class-one Hamming weights p,q, the recovered Boolean background is b C(p+q,3) + q C(p,2) + C(q,3) mod 2. It is separately periodic modulo four in p and q, so the Fourier expansion on Z₄×Z₄ needs at most 16 terms. A term only shifts a wire's unary phase by twice its class frequency modulo eight. For the specific Boolean cubic background above only six characters survive. For b=0 their indices and unnormalized coefficients are (0,0):8, (0,2):8, (1,1):−4−4i, (1,3):4+4i, (3,1):4−4i, (3,3):−4+4i. For b=1 exchange the two classes, transposing these indices. This table follows by summing the sixteen weight residues and also gives a direct check of the normalization. The global denominator is 16. All lower-degree terms, other retained terms and cubic disagreements pass to the verified residual. The same paired-variable event formula applies, with at most 36 nonzero pairs of modes and denominator 256 before the IQP normalization. The two-class version charges its discovery cost at compilation. Full sampling has the same prefix-width qualification and expected fair-bit bound as the one-class version.

A polynomial-time subfamily takes balanced hidden labels and t=n/3 disjoint triple disagreements. Labels may be permuted arbitrarily. For sufficiently large n the majority condition holds; after recovery the residual consists of disjoint triples and any unary output phases. Its width is at most two regardless of vertex order. The paired residual remains a disjoint union of constant-sized components. Write L₀ and L₁ for the two class parities, and E₂ for the sum of the within-class elementary symmetric quadratics. For b=0 the background is L₁ E₂. The product contributes triples with one class-one variable through the class-zero quadratic and contributes the class-one elementary cubic through e₁e₂=e₃. Exchanging classes gives L₀ E₂ for b=1. Thus one parity hyperplane kills the background. Intersecting degree-drop subspaces in both directions gives n/3−1≤r≤n/3+1. Thus the program covers dense families with linear r even under a hidden permutation of the wires. An arbitrary invertible linear mixing is a stronger change of representation; this discovery guarantee covers coordinate permutations.

The majority step is a decoding rule for an affine Boolean function restricted to the weight-three slice of the cube. The cited prior-art comparison relates it to majority-logic decoding. The small Fourier expansion follows directly from the finite group. The exact recovery-and-contraction composition and the measured implementation are the parts being assessed here.


The scrambled two-class benchmark gave only the phase coefficients to the detector. The independent reference received the generator labels and evaluated a separate recurrence on residue counts over disjoint triples. For 12, 24, 48 and 96 wires the exact signed answers agreed and the recovered class labels agreed up to swapping names. On 96 wires the direct native gate-list path used 71,632 gates and took 1.039 s end-to-end in a single run, including 0.978 s of preparation. Its selected amplitude was −115,964,116,992 / 2^96. There were 32 verified cubic disagreements, six characters, and residual width two. A 12-wire registered PennyLane test also checked a nonzero basis input, a complex phase, full-string probability, three differently positioned events, and a full draw against a statevector oracle. The random controls exercised both opt-in detectors; neither Fourier contraction completed on those 24 trials.

As a separate exhaustive test on six wires, input basis state 37, one cubic defect and odd unary and global phases, the independent eight-residue autocorrelation reference agreed exactly on all 729 computational-basis events. Of the 64 full-string probabilities, 40 had a nonzero irrational part. The maximum number of paired contractions was 36. See experiments/verify_hidden_events.py and results/hidden_events_check.log.
