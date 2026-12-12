# Prior art and precise claims for the structural simulation extension

Research checked 10 December 2026. This document separates established algorithms, direct mathematical consequences, the proposed recognizer, and unverified claims. It compares actual algorithms and theorem statements, including their access models and planning costs. It does not infer redundancy from titles or abstracts.

## 1. Contribution being assessed

The input to the proposed contraction rule is a normalized, explicitly listed multilinear phase

\[
 P(x)=\sum_{S\subseteq[N]}c_S\prod_{i\in S}x_i\pmod 8,
 \qquad c_S\in\mathbb Z_8,
\]

with missing coefficients interpreted as zero. Let \(M\) be its number of nonzero coefficients and \(\omega=e^{i\pi/4}\). The immediate output is the exact scalar \(Z(P)=\sum_x\omega^{P(x)}\), represented in the fixed cyclotomic ring. An IQP basis amplitude additionally has its known normalization and a linear output-dependent phase. General circuit path sums can have more path variables than physical qubits; throughout, \(N\) counts the variables actually summed.

The substantive proposed contributions are distinct:

1. A bounded-width factor-table contraction rule inside the existing exact contractor, composable with conditioning, factorization and Clifford simplification.
2. Automatic discovery of a symmetric-by-Hamming-weight background in an ordinary coefficient list, without a supplied symmetry label or certificate.
3. An exact Fourier rewrite of that background into at most eight residual phase sums, followed by the same contraction rules.
4. An end-to-end tractability statement that charges recognition, plan construction or validation, exact integer arithmetic, and output size.
5. Empirical improvement of the resulting implementation on specified inputs. No empirical conclusion is established by this prior-art search.

The current `by_weight.py` implements a **strict-majority recognizer**, narrower than selecting every modal coefficient: it considers degrees at least two, requires at least four possible monomials, accepts a nonzero coefficient only when it occurs on more than half of that degree's subsets, and checks the resulting weight-phase sequence against period eight on the relevant weight range. This distinction matters for both recognition guarantees and cost.

## 2. Closest sources, with verified boundaries

### 2.1 Bucket elimination and conditioning are established

**Dechter, 1999 [S1].** Section 10, Figure 30 and Theorem 14 explicitly combine a supplied conditioning set with elimination. Their stated example computes a most probable assignment, with time exponential in the adjusted induced width plus conditioning-set size and space exponential only in adjusted width. The subsequent discussion explicitly permits deciding dynamically between conditioning and elimination. The complex sum-product adaptation used here is justified by distributivity, rather than by treating a max-product theorem as an amplitude theorem. The source does not supply a polynomial-time optimal cutset or ordering algorithm; it describes the relevant selection problem as NP-complete.

**Markov–Shi, 2008 [S2].** Proposition 3.5 contracts a circuit's density-operator network to the probability of a specified product measurement scenario, including unobserved outputs represented by identity. Proposition 3.6 charges a supplied contraction order by its maximum intermediate tensor rank. Theorem 4.6 includes constructing the network, obtaining an approximate tree decomposition, converting it to a contraction order, and contraction itself, giving \(T^{O(1)}\exp(O(\operatorname{tw}(G_C)))\) for bounded-arity circuit graphs. Theorem 4.3 supplies the required \(|V|^{O(1)}\exp(O(\operatorname{tw}))\) constant-factor decomposition algorithm. This is an end-to-end structural theorem, not just a certificate-evaluation theorem. Its arbitrary-gate formulation does not itself specify the fixed-cyclotomic bit representation adopted here.

**Boixo–Isakov–Smelyanskiy–Neven, 2018 [S3].** Section IV and Appendix A give quantum-amplitude bucket elimination over complex factors: multiply every factor in a variable's bucket, sum that variable, and insert the resulting factor into a later bucket. Their circuit-to-factor construction exploits diagonal gates without introducing unnecessary variables. Section IV.B obtains an elimination order using QuickBB; Appendix A assumes the order is available. Local observables use an analogous doubled circuit, with cancellations where available. This directly overlaps the phase-sum table kernel. It does not make heuristic plan discovery free or turn floating-point complex contractions into certified exact arithmetic.

**Verdict for contribution 1:** bounded-width contraction, conditioning plus elimination, and component products are established. Integrating them into the present engine may be useful engineering, but these operations alone are not a new simulation principle.

### 2.2 Conditioning to Clifford leaves has an explicit precedent

**Montanaro, 2017 [S4].** Proposition 13 takes a Boolean cubic polynomial \(f\) and a supplied hitting set \(S\) intersecting every cubic monomial. It branches over \(2^{|S|}\) restrictions; every leaf has degree at most two and its real gap is computed in \(O(N^3)\). Thus the scalar cost is \(O(2^{|S|}\operatorname{poly}(N))\). The following discussion supplies a polynomial-time 3-approximation to the minimum cubic hitting set. This establishes both a certificate-based bound and a discovery option, with the approximation changing the exponent. It concerns \((-1)^{f(x)}\), not arbitrary quadratic phases over \(\mathbb Z_8\).

For the present representation, “degree at most two” is insufficient to conclude Clifford tractability. A safe full-support Clifford phase has an arbitrary constant, even linear coefficients, quadratic coefficients in \(\{0,4\}\), and no higher terms. In particular, an odd linear coefficient remains non-Clifford.

A useful sufficient deletion certificate can be verified directly: for every nonzero coefficient \(c_S\), require

\[
 |S\setminus D|\leq v_2(c_S),
 \qquad v_2(c_S)\in\{0,1,2\}.
\]

After assigning the variables in \(D\), each surviving term has allowed degree and divisibility, so every restriction is a Clifford phase. For pure cubic \(4f\), this reduces to hitting the cubic terms. This is a transparent certificate condition for the present theorem; it is not attributed to Montanaro as a stated general \(\mathbb Z_8\) result.

If a restriction separates into independent components, the sum factors into their product. If a component is Clifford, use its polynomial evaluation cost; otherwise charge its own table width or further branches. The total cost is the sum over branches of the component costs, plus discovery and verification. This composition follows from elementary sum-product identities. An algorithm must still account for how it finds the deletion set and useful decompositions.

### 2.3 Modern quantum work already combines structural and algebraic representations

**de Colnet et al., 2026 [S5].** Theorem 1 evaluates a quadratic SOP with even modulus \(r\), sign-valued pair interactions, and a supplied width-\(k\) rank decomposition. Its residue-count tables have at most \(r2^k\) entries and cost \(O(r^2 4^k\operatorname{poly}(N))\). Section 3.3 combines rank-width tables with constructive stabilizer decompositions; equations (9)–(10) find an optimal one-way switching frontier on the supplied decomposition by a linear postorder optimization. Section 6.1 separates decomposition discovery from evaluation and states fixed-modulus bit complexity. This is a stronger comparator than choosing one whole-circuit backend. Its native representation is quadratic with restricted pair coefficients; transferring its guarantee to cubic ANF needs an explicit encoding and width/size analysis.

**Geerts et al., 2026 [S6].** Corollary 7.3 evaluates Clifford circuit queries with affine-quadratic factor encodings under any elimination order. Theorem 6.10 combines local cut-rank and separator symmetry on a supplied tree-decomposition/layout plan, with bound

\[
 r^{O(1)}2^{O(\rho)}(N+1)^{O(q)}\operatorname{poly}(|C|+\log r).
\]

The text immediately following the proof expressly excludes finding the plan and counts exact real arithmetic and zero tests at unit cost. Lemma 6.7 bounds message rank by products of weight-class sizes. This establishes representation-aware combination and symmetry-sensitive evaluation, but does not establish the proposed majority-layer detector or a native cubic-phase parameter bound. Also, \(N^{O(q)}\) is not an FPT dependence on the joint parameter \((\rho,q)\).

**Cheng et al., 2025/2026 [S7].** Theorems 1 and 3 give a decision-diagram construction and evaluation bound \(O(N^2 2^w)\) for a supplied variable order of cut-rank width \(w\) and quadratic sign-edge SOP. Lemma 2 separately charges optimal ordering discovery at \(2^{O(w^2)}N^3\). Theorem 4 handles complex unary weights with two weighted counts on one BDD. These bounds distinguish diagram existence, construction and evaluation. Consequently, a complete or high-treewidth primal graph alone does not establish difficulty for decision diagrams or all compressed tensor methods.

**Verdict:** the broad claim “one representation combining algebra, graph structure and exact contraction” is substantially covered. The narrower recognizer and its native-input cost require their own comparison; none of these verified theorems establishes that detector.

## 3. Symmetric backgrounds and the Fourier rewrite

### 3.1 Prior art on the actual mechanism

**Cai–Green–Thierauf, 1996 [S8].** Theorem 3.1 diagonalizes the cyclic binomial-count recurrence by roots of unity and gives the closed form for sums of Boolean signs depending periodically on Hamming weight. The original PDF's text extraction is corrupted; the theorem and eigenvector proof were inspected in rendered pages 3–5. This establishes the periodic-weight Fourier mechanism for symmetric Boolean signs. Extension to eight-valued phases and insertion of arbitrary residual weights are justified explicitly below; neither step should be presented as a new Fourier identity.

**Kuželka, 2020/2021 [S9].** Section 3.1 derives a count-distribution DFT by multiplying existing model weights by complex characters of the count statistic. It evaluates each mode through a weighted-model-counting oracle without inserting the cardinality constraint into the formula; inverse DFT recovers the distribution. Proposition 1 and Corollary 1 specialize this reduction to two-variable first-order models. Their tractability hypothesis is domain liftability, not bounded treewidth. The underlying weight-shift reduction is nevertheless directly relevant and does not rely on positive intermediate weights.

**Tarlow et al., 2012 [S10].** Sections 5.1–5.2 encode cardinalities with auxiliary count variables and convolution messages. A balanced count tree gives \(O(N\log^2N)\) arithmetic time and \(O(N\log N)\) space; an unbalanced tree can cost \(O(N^2)\). Section 5.4 also combines tree edges with compatible nested cardinality constraints. Thus tractability despite a global factor is established. Their model is probabilistic and requires structural compatibility; it is not a theorem about arbitrary low-treewidth complex residuals or automatic ANF discovery. The sampling claims do not transfer directly to complex signed weights.

**Castro–González–Medina, 2017 [S11].** Equations (2.12)–(2.14) treat a symmetric Boolean polynomial plus a nonsymmetric perturbation on \(j\) specified variables. They express its exponential sum through weight-conditioned sums of the perturbation and symmetric sums on the remaining variables. This is close structural prior art, but an unrestricted perturbation can require \(2^j\) work. It does not give a low-treewidth bound for a perturbation spread across all variables or detect the background from an unsignalled coefficient list.

### 3.2 Direct derivation for the proposed rule

Write

\[
 P(x)=R(x)+g(|x|)\pmod8,
 \qquad
 g(h)=\sum_d a_d {h\choose d}\pmod8.
\]

Assume that \(\omega^{g(h)}\) agrees with a period-eight sequence for every relevant \(0\le h\le N\). Define exact coefficients

\[
 A_k=\sum_{r=0}^{7}\omega^{g(r)-kr},\qquad 0\le k<8.
\]

Character orthogonality gives

\[
 \omega^{g(h)}=\frac18\sum_{k=0}^{7}A_k\omega^{kh}.
\]

Substitution and interchange of two finite sums therefore give

\[
 \boxed{Z(P)=\frac18\sum_{k=0}^{7}A_k
       Z\!\left(R+k\sum_{i=1}^{N}x_i\right).}
\]

Every sector modifies only unary terms. All sectors consequently share the same residual primal graph and can reuse the same verified elimination order. A coefficient that vanishes exactly removes its sector. This is also a rank-at-most-eight decomposition of the global factor into products of unary factors, which explains its relationship to compressed tensor and weighted-counting approaches.

There is no new lemma needed to justify the Fourier algebra beyond finite cyclic orthogonality. The bounded-width consequence follows by applying existing elimination to each sector. The exact representation and automatically discovered background are the implementation-specific parts.

No floating-point Fourier transform is required. Each \(A_k\) is a four-integer cyclotomic coefficient vector. The numerator of the final sum lies in \(8\mathbb Z[\omega]\), because the original expression lies in \(\mathbb Z[\omega]\). Checking componentwise divisibility by eight is therefore an appropriate implementation invariant.

### 3.3 What the automatic recognizer contributes, and costs

For degree \(d\), let \(C_d={N\choose d}\), and let \(f_{d,c}\) count all coefficients equal to \(c\), including the \(C_d-M_d\) implicit zero coefficients. Choosing a symmetric coefficient \(a_d\) changes exactly \(C_d-f_{d,a_d}\) coefficients into nonzero residual coefficients. A most frequent coefficient therefore minimizes residual support **for that degree**, by direct counting. This does not minimize residual treewidth.

The implemented nonzero strict-majority test makes the choice unique. If it accepts coefficient \(a_d\ne0\), then

\[
 C_d<2f_{d,a_d}\le2M_d.
\]

Enumerating the entire accepted symmetric layer is thus charged to fewer than twice the explicitly present monomials of that degree. No hidden enumeration of an exponentially large absent layer is necessary. The residual support of an accepted layer is smaller than the original support. Histograms, degree computation, mask construction, binomial counts and period checking still carry their ordinary integer/bit costs. A conservative polynomial bound in \(N\) and the explicit input length is enough for the subexponential statement.

A general nonzero plurality recognizer would have a weaker \(C_d\le8M_d\) bound, but that is not the present implementation. The strict test can reject useful backgrounds. Likewise, accepting individual layer majorities need not produce a total phase of period eight; the subsequent exact check is substantive. It is not a complete algorithm for finding any tractable symmetric-plus-residual decomposition.

**Novelty verdict for contributions 2–3:** the Fourier transformation is established mathematics and the low-width sector evaluation is a direct consequence. No equivalent unsignalled strict-majority ANF recognizer with this explicit support-cost accounting was found in the sources inspected. That negative search does not prove novelty, and the counting lemma is elementary. The defensible narrower project claim is an automatic, certified implementation of this recognizable class and its composition with other reductions, not discovery of a new Fourier simulation principle.

## 4. Resource accounting and the precise subexponential claim

### 4.1 A supplied and checked elimination order

Let \(\pi\) be an order on the residual primal graph. Define \(w_\pi\) as the maximum number of remaining neighbors when a variable is eliminated with fill edges. A bucket product then involves at most \(w_\pi+1\) Boolean variables. Building tables and eliminating them takes

\[
 O\!\left((M+N)2^{w_\pi+1}\right)
\]

scalar operations, up to polynomial scope/mask bookkeeping. A conservative memory bound is \(\operatorname{poly}(M,N)2^{w_\pi}\) ring entries. Retaining only a largest-table bound is insufficient if many intermediate tables remain live.

An order is readily checked by replaying fill. This certifies its achieved width; it does **not** certify optimal treewidth. A min-fill or min-degree heuristic supplies an order and an observed bound, with no general optimality or approximation guarantee implied. An end-to-end theorem parameterized by *optimal* treewidth needs a decomposition algorithm with its own bound, as [S2] explicitly includes. Runtime spent on unsuccessful structural attempts must also be charged.

### 4.2 Bit cost for this exact phase model

For roots-of-unity input factors, an intermediate factor entry is a sum over assignments of products of original phase factors. Each coefficient in the basis \(1,\omega,\omega^2,\omega^3\) has \(O(N+1)\) bits; the eight Fourier numerators add only a constant overhead. Let \(\mathsf M(B)\) be the cost of multiplying \(B\)-bit integers. A ring multiplication costs \(O(\mathsf M(B))\) with constant dimension, so an explicit bit-time bound is

\[
 T_{\rm discover}+T_{\rm plan}+T_{\rm verify}
 +\operatorname{poly}(M,N)2^{w_\pi+1}\mathsf M(O(N)).
\]

The at-most-eight sectors multiply this by a constant. Normalizations must be stored explicitly. This reasoning uses the fixed modulus and unit-root input model; arbitrary real gates or growing cyclotomic modulus require additional arithmetic analysis. Unit-cost real arithmetic is not a substitute for this argument.

### 4.3 Conditioning, components and subexponential families

With a supplied size-\(k\) conditioning set, a safe bound is

\[
 T_{\rm discovery/planning/verification}
 +2^k\operatorname{poly}(M,N)2^{w+1}\mathsf M(O(N)),
\]

when every branch has an accepted order of width at most \(w\). Clifford leaves replace their exponential table term with a polynomial cost; disconnected components contribute a sum of costs inside each branch. An adaptive implementation may do better, but its actual recursion tree and repeated recognition attempts must be counted. Repeating an eight-sector transformation recursively is not globally a factor of eight unless the implementation or theorem bounds the number of expansions.

For polynomial-size IQP input, \(N=n\), so polynomial discovery/planning and \(k+w=o(n)\) imply \(2^{o(n)}\) exact scalar simulation. A width \(O(\sqrt n)\), for example, gives a stretched exponential times polynomial factors. This is a family-specific guarantee. For a general circuit with \(N\) path variables, a bound subexponential in \(N\) is not automatically subexponential in its physical qubit count.

One full-string probability follows by squaring one amplitude. Marginals require their own doubled sum; one cannot infer identical width without examining it. For an IQP residual and its conjugate copy, taking paired bags of one residual tree decomposition gives width at most \(2w+1\), and the two periodic backgrounds yield at most 64 sector pairs. This is a direct construction, before any stronger simplifications. A full probability table still has an exponential output-size cost. Exact sampling uses conditional probability queries and must charge their number and its random-bit model separately.

### 4.4 What a dense example establishes

A symmetric quadratic or cubic layer may make the literal primal graph complete, while the residual has small width. This establishes a separation from **explicit tables on that unreduced representation**. It does not establish a lower bound against all tensor-network encodings, symmetry-aware factors, decision diagrams, or the symmetry-sensitive methods above. A fair evaluation should include the same low-width residual computation with a supplied Fourier background, separating the detector's cost from the benefit of using a better representation.

## 5. Conditional worst-case limits, with current-status qualification

**Dalzell–Harrow–Koh–La Placa, 2020 [S12].** Theorem 2 explicitly derives a deterministic exponential lower bound for cubic NONBALANCED under ETH. Its proof sparsifies SAT, constructs a cubic polynomial using \(O(n+m)\) variables through a circuit/path-gadget reduction, and preserves the relevant zero-versus-nonzero gap test. Section 3.3.1 separately defines the stronger nondeterministic hypothesis poly3-NSETH and the IQP mapping with \(P(0)=\operatorname{gap}(f)^2/4^N\). The paper does not prove that its full nondeterministic conjecture follows from ETH.

The implication needed here is simple: a deterministic \(2^{o(N)}\operatorname{poly}(M)\) exact probability algorithm for every cubic IQP circuit would decide whether that probability is zero and therefore solve cubic NONBALANCED in subexponential time. No recovery of the sign of the gap is needed. Under the historical ETH premise, this contradicts the cited reduction. A polynomial-hierarchy noncollapse assumption alone does not supply such an exponential lower bound. Likewise, a black-box query lower bound does not automatically apply to an explicit coefficient-list algorithm.

**Current-status qualification [S13].** The search found a primary October 2026 OpenAI preprint whose stated main theorem claims exact \(\#k\)-SAT counting in

\[
 (n+m)^{O_k(1)}2^{O_k(n\log\log n/\sqrt{\log n})}
\]

bit operations and polynomial bits of space, with a sharper sparse-instance exponent. Its theorem statement and declared reduction direction were inspected; the full proof was **not independently audited in this investigation**. Accordingly, this report neither endorses nor dismisses that claimed refutation. It reports ETH-based consequences as conditional historical results and does not use ETH as an unconditional obstruction to the user's research. Even a SAT improvement would require a controlled reduction in the opposite direction before establishing a universal subexponential quantum simulation bound.

## 6. Contribution-level assessment and evidence that would change it

| Proposed contribution | Assessment | Strongest defensible distinction / next evidence |
|---|---|---|
| Exact bucket elimination on a phase-sum graph | Already established | Engineering compatibility with the present ring, budgets and API can still matter. |
| Conditioning until a leaf is low width or Clifford; multiplying independent components | Established operations and direct composition | A new discovery guarantee or a stronger rigorously bounded adaptive plan would be substantive. |
| Periodic weight factor expanded into at most eight unary shifts | Direct cyclic-Fourier consequence | Preserve exact coefficients and normalization; do not claim the Fourier identity as novel. |
| Discovering strict-majority symmetric layers from explicit ANF, including absent zeros | No equivalent detector found in inspected sources | Prove recognition completeness for the stated promised class and charge support enumeration; compare actual existing symmetry recognizers. |
| Low-width residual despite a complete literal primal graph | Valid representation-level separation | Show a separation from a named compressed comparator before claiming broader superiority. |
| \(2^{o(n)}\) exact simulation for polynomial-size IQP families with certified sublinear effective parameters | Direct consequence once all costs are included | State the family, query, planner guarantee, coefficient model and bit cost. |
| General worst-case \(2^{o(n)}\) exact IQP simulation | Not established by this extension | Requires a new general algorithm and analysis; historical conditional barriers and recent contrary claims both need precise treatment. |
| Empirical benefit of the combined implementation | Not assessed by literature | Use independent same-output references, final-source hashes, all discovery costs, ablations and failure cases. |

The strongest surviving claim at present is an automatically discovered and exactly verified structural rewrite, integrated with a common contractor and accompanied by explicit resource accounting on a stated family. Its usefulness, correctness and novelty must be evaluated separately. An implementation can be useful and correct even where the mathematical transformation is known; a missing equivalent result in this search is not a novelty proof.

## 7. Additional comparison: hidden two-colour cubic backgrounds

This separate prototype proposes recovering bits \(b,c_0,\ldots,c_{N-1}\) from cubic coefficients

\[
 a_{ijk}=b+c_i+c_j+c_k+e_{ijk}\pmod2,
\]

then subtracting the reconstructed background and contracting its residual. Its discovery step takes majorities of \(a_{0uv}+a_{iuv}\), followed by a majority to recover the constant. This is **majority-logic decoding of a particular evaluation code**: the uncorrupted word is the affine function \(b+c\cdot z\) restricted to Boolean vectors \(z\) of weight three. Thus it is a puncturing of the first-order Reed–Muller evaluation code. Because \(\sum_i z_i=1\pmod2\) on this slice, \(b\) and the colours have the gauge freedom \((b,c)\mapsto(b+1,c+\mathbf1)\). A recognizer must only promise the partition up to exchanging its two colours.

**Verified prior-art overlap.** Ly–Soljanin's Theorem 3 explicitly states the classical Reed recovery-set construction: a highest-degree coefficient of an \(\mathrm{RM}(r,m)\) word has \(2^{m-r}\) disjoint recovery sets of size \(2^r\), each summing to that coefficient. Their Section III.D also explains decoding by majority over recovery sets, and why their overlap controls error tolerance. These statements establish the general technique. They do not state the proposed triple-slice recovery algorithm or justify transplanting the full-cube RM error radius to that slice. [S14]

**The required adaptation is elementary and can be checked directly.** Fix the gauge \(c'_0=0\). For \(i\ne0\), each pair \(u<v\) excluding \(0,i\) gives

\[
 a_{0uv}+a_{iuv}=c_0+c_i+e_{0uv}+e_{iuv}.
\]

For this fixed \(i\), the \(\binom{N-2}{2}\) recovery sets use disjoint received coordinates. Consequently, if the total number \(t\) of corrupted triple coefficients obeys \(2t<\binom{N-2}{2}\), every majority recovers \(c'_i=c_0+c_i\). The majority of \(a_{ijk}+c'_i+c'_j+c'_k\) then recovers \(b'=b+c_0\). This sufficient guarantee assumes arbitrary adversarial errors; no independence across votes or vertices is required. It is not an optimal decoding-radius claim. A less restrictive instance-specific sufficient condition is that fewer than half of each vertex's recovery votes are wrong. The naive decoder and full coefficient verification each take \(O(N^3)\) lookups. Outside these guarantees the decoder remains a heuristic, and a claimed small residual must be measured after exact subtraction. Reject ties or account explicitly for their treatment.

**The sixteen-sector evaluation is a direct Fourier consequence.** Let \(p,q\) count selected variables of colours zero and one. The reconstructed Boolean cubic is

\[
 F(p,q)=b'\binom{p+q}{3}+q\binom p2+\binom q3\pmod2.
\]

The second and third terms count triples with an odd number of colour-one variables. Binomial coefficients of degree at most three modulo two depend only on their argument modulo four. Thus \((-1)^{F(p,q)}\) is periodic with period four in each weight. With \(\mathrm i=\omega^2\), define

\[
 B_{k\ell}=\sum_{u,v=0}^{3}(-1)^{F(u,v)}\mathrm i^{-ku-\ell v}.
\]

For a Z8 residual \(R\), the exact sum becomes

\[
 Z\bigl(R+4F(p,q)\bigr)
 =\frac1{16}\sum_{k,\ell=0}^{3}B_{k\ell}
 Z\bigl(R+2k\sum_{i:c'_i=0}x_i+2\ell\sum_{i:c'_i=1}x_i\bigr).
\]

There are at most sixteen sectors, only unary coefficients change, and the same residual elimination order remains valid. This is the product-group version of the periodic symmetric-function Fourier mechanism in [S8] and the count-vector transform in [S9]; it is not a new transform theorem. Exact Gaussian-integer coefficients and division by sixteen fit the existing cyclotomic representation. The residual input size, discovery, verification, planning and all nonzero contractions must still be charged. Direct evaluation of the sixteen entries leaves exactly six nonzero sectors for this Boolean background, as tabulated in RESEARCH.md; pairing ket and bra leaves at most 36 terms for an event.

**Verdict.** Majority recovery and Fourier evaluation are established techniques; the two displayed reductions make their application here explicit. No source checked establishes this exact automatic triple-coefficient recognizer followed by certified low-width residual simulation. That narrower integration therefore remains a candidate contribution, with an elementary recovery lemma. RESEARCH.md and the accompanying executables document its implementation and measured performance. The full-cube Reed–Muller theorem alone does not establish its punctured-code guarantee. Conversely, the fact that the partition was hidden does not make majority decoding or the finite Fourier expansion new. A verified prior algorithm on this triple-incidence code, or a general recognizer whose assumptions directly cover this coefficient-access model, could narrow the surviving distinction further.

## Sources and inspection locations

- **[S1]** Rina Dechter, *Bucket elimination: A unifying framework for reasoning*, Artificial Intelligence 113 (1999), 41–85. [Author-hosted full text](https://ics.uci.edu/~dechter/publications/r76A.pdf). Section 10, Figure 30, Theorem 14, printed pp. 78–80.
- **[S2]** Igor Markov and Yaoyun Shi, *Simulating Quantum Computation by Contracting Tensor Networks*, SIAM Journal on Computing 38 (2008). [Full text](https://arxiv.org/pdf/quant-ph/0511069). Propositions 3.5–3.6 and 4.2; Theorems 4.3–4.6.
- **[S3]** Sergio Boixo, Sergei Isakov, Vadim Smelyanskiy and Hartmut Neven, *Simulation of low-depth quantum circuits as complex undirected graphical models* (2018). [Full text](https://arxiv.org/pdf/1712.05384). Section IV and Appendix A; observable discussion preceding Section IV.
- **[S4]** Ashley Montanaro, *Quantum circuits and low-degree polynomials over F2* (2017). [Full text](https://arxiv.org/pdf/1607.08473). Proposition 13 and following hitting-set discussion.
- **[S5]** Alexis de Colnet et al., *Quadratic Sums-of-Powers for Fixed-Parameter Tractable Quantum-Circuit Simulation*, version 2, August 2026. [Full text](https://arxiv.org/pdf/2605.29944). Theorem 1, Section 3.3 equations (9)–(10), Section 6.1, Appendix F.
- **[S6]** Floris Geerts et al., *Unifying and Extending Strong Simulation of Quantum Circuits*, September 2026. [Full text](https://arxiv.org/html/2610.00547v1). Lemma 6.7, Theorem 6.10 and its explicit cost-model paragraph, Corollary 7.3.
- **[S7]** Bin Cheng et al., *Breaking the Treewidth Barrier in Quantum Circuit Simulation with Decision Diagrams*, version 2, November 2026. [Full text](https://arxiv.org/pdf/2510.06775). Theorems 1, 3–4; Lemma 2; supplementary Algorithm S1.
- **[S8]** Jin-Yi Cai, Frederic Green and Thomas Thierauf, *On the Correlation of Symmetric Functions*, Mathematical Systems Theory 29 (1996), 245–258. [Author-hosted full text](https://mathcs.clarku.edu/~fgreen/papers/correlation.pdf). Original Theorem 3.1 and cyclic eigenvector proof, inspected as rendered pages because text extraction is corrupted. An accessible restatement is Theorem 3.1 of [Castro–Medina, 2011](https://www.combinatorics.org/ojs/index.php/eljc/article/download/v18i2p8/pdf).
- **[S9]** Ondřej Kuželka, *Lifted Inference in 2-Variable Markov Logic Networks with Function and Cardinality Constraints Using DFT*. [Full text](https://arxiv.org/pdf/2006.03432). Section 3.1, equation (3), Proposition 1 and Corollary 1; retrieved PDF dated November 2021.
- **[S10]** Daniel Tarlow et al., *Fast Exact Inference for Recursive Cardinality Models* (UAI 2012). [Full text](https://arxiv.org/pdf/1210.4899). Sections 5.1–5.2, especially 5.2.3, and Section 5.4 equation (8).
- **[S11]** Francis Castro, Oscar González and Luis Medina, *Diophantine equations with binomial coefficients and perturbations of symmetric Boolean functions* (2017). [Full text](https://arxiv.org/pdf/1701.08409). Equations (2.12)–(2.14), Theorem 3.2; fixed-perturbation-variable assumptions.
- **[S12]** Alexander Dalzell, Aram Harrow, Dax Koh and Rolando La Placa, *How many qubits are needed for quantum computational supremacy?*, Quantum 4, 264 (2020). [Full text](https://arxiv.org/pdf/1805.05224). Section 3.3.1, Conjecture 1, Theorem 2 and its complete proof on printed p. 12.
- **[S13]** OpenAI, *The Exponential Time Hypothesis is False*, October 25, 2026 preprint. [Primary theorem/proof source](https://github.com/openai/math/blob/main/preprints/The-Exponential-Time-Hypothesis-is-False-October-25-2026/build/main_full_version.tex). Main theorem statement inspected; full proof not audited here.
- **[S14]** Hoang Ly and Emina Soljanin, *Optimum 1-Step Majority-Logic Decoding of Binary Reed–Muller Codes*, version 3, January 2026. [Full text](https://arxiv.org/pdf/2508.08736v3). Section III.D recovery-set discussion and Section IV Theorem 3, explicitly attributed there to Reed's decoding algorithm. These were read beyond the abstract; the original 1954 paper was located but its full text was not inspected.

Searches also covered symmetric IQP, periodic cardinality factors, Holant/Fourier representations, and quantum weighted d-DNNF. The retrieved weighted d-DNNF state-preparation item addresses a different direction of conversion; no theorem from that item is used to discount this contribution. This is a scoped search, not a claim of exhaustive coverage.
