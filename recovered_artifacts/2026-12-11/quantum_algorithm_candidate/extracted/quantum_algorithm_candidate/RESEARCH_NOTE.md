# From algebraic simulation to quantum algorithms

December 10, 2026

## Result and evidence status

The strongest immediate construction is an exact hybrid sampler for a certified family of Boolean-phase IQP circuits. It draws the output labels of an eliminated register classically and executes the remaining interference on a smaller quantum register. The mathematical reduction below follows from the project's conditional Fourier certificate and an established Maiorana–McFarland identity. It is a concrete quantum algorithm, but neither the Fourier identity nor the general idea of hybrid qubit reduction is a new discovery.

The plausible contribution to investigate is the complete pipeline: recover hidden coordinates from a public circuit, verify the full phase identity, synthesize the residual quantum circuit, and retain a proved exact full-output sampling guarantee with all costs included. The supplied prototype validates the reduction and synthesizes residual circuits from a supplied certificate. It does not implement the existing blind recognizer anew, establish a hardware speedup, or certify publication novelty.

The current project reports already provide restricted public-input recognition, including the Pfaffian-square route for a semisimple relative-polar algebra and certain nilpotent/radical routes. Their guarantees have precise promises. The latest conditional extension allows a residual phase of degree greater than two and supplies a classical width-based evaluator. The construction here gives that residual an alternative quantum execution target.

## 1. Exact input and output contract

The original circuit is

\[
U_f=H^{\otimes n}D_fH^{\otimes n},\qquad
D_f|x\rangle=(-1)^{f(x)}|x\rangle,
\]

on input \(|0^n\rangle\), followed by full computational-basis measurement. The explicit source has size \(s\). A verified invertible binary change of variables \(x=Py\) gives

\[
F(c,a,b):=f(P(c,a,b))
=h(c,b)+a^T\bigl(\ell(c)+M(c)b\bigr),
\]

where \(c\in\mathbb F_2^r\), \(a,b\in\mathbb F_2^m\), and \(n=r+2m\). All displayed phase arithmetic is binary. Require \(M(c)\) to be invertible for every control assignment. A certificate must establish this uniformly, not just on sampled assignments.

Write \(B(c)=M(c)^{-1}\). For fixed classical labels \(u,v\in\mathbb F_2^m\), define

\[
b_*(c,u)=B(c)(u+\ell(c)),
\qquad
G_{u,v}(c)=h(c,b_*(c,u))+v^Tb_*(c,u).
\]

The compiler needs a succinct exact representation of this residual phase. An explicit polynomial-size Boolean ANF of bounded degree is sufficient. An exponentially large truth table is not a polynomial compilation procedure.

## 2. The exact sampling reduction

For a phase \(q\) on \(k\) bits, let

\[
W_q(z)=\sum_x(-1)^{q(x)+z\cdot x},\quad
A_q(z)=2^{-k}W_q(z),\quad
p_q(z)=A_q(z)^2.
\]

**Proposition.** Under the verified normal-form and invertibility conditions,

\[
W_F(w,u,v)=2^mW_{G_{u,v}}(w),\qquad
p_F(w,u,v)=2^{-2m}p_{G_{u,v}}(w).
\]

**Proof.** Expand the full Walsh sum. For each fixed \(c,b\), summation over \(a\) gives

\[
\sum_a(-1)^{a^T(\ell(c)+M(c)b+u)}
=2^m\mathbf 1[\ell(c)+M(c)b+u=0].
\]

Invertibility leaves exactly the assignment \(b=b_*(c,u)\). Substitution gives the Walsh identity. Dividing by \(2^{r+2m}\) gives \(A_F=2^{-m}A_G\), and squaring proves the probability identity. Parseval for the residual circuit gives \(\sum_w p_G(w)=1\), so the labels \((u,v)\) are exactly uniform. Finally,

\[
W_F(t)=W_f(P^{-T}t),
\]

which establishes the public-output remapping. This proves the entire distribution, including zero and exponentially small probabilities. No precision approximation or rare-event conditioning is used.

The resulting algorithm is:

1. Discover and independently verify \(P,h,\ell,M,B\) and the residual phase representation.
2. Draw \(2m\) independent fair bits to obtain \(u,v\).
3. Specialize the residual phase to \(G_{u,v}\).
4. On \(r\) quantum data qubits, execute \(H^{\otimes r}D_{G_{u,v}}H^{\otimes r}|0^r\rangle\) and measure \(w\).
5. Return \(P^{-T}(w,u,v)\).

Each ideal residual-circuit shot returns one full output of the original distribution. Randomly selecting an input control value would be a different algorithm and would generally destroy interference. Here the controls remain coherent; the classically selected labels are the terminal Fourier outputs of the eliminated private variables.

## 3. Quantum width, gates, and complete cost

Let \(D\) be the largest control-monomial degree after label specialization and \(L\) the number of nonconstant residual monomials. A degree-one monomial is a Z gate, degree two is CZ, and degree three is CCZ. For degree \(d>3\), compute the conjunction of the first \(d-2\) factors using \(d-3\) clean ancillas, apply CCZ to that conjunction and the last two factors, and uncompute. The same ancillas can be reused for every monomial.

Thus a direct exact synthesis uses

\[
Q\le r+\max(D-3,0)
\]

logical qubits and \(O(r+LD)\) H/Z/CZ/Toffoli gates. A CCZ is H–Toffoli–H on its target. These counts precede device routing and fault-tolerant overhead. The all-zero-degree phase is a global sign and may be omitted for this terminal sampling contract.

For the current certified degree-at-most-nine representation, this gives at most \(r+6\) logical qubits. The degree-nine assertion needs the hidden-control condition that the private cubic tensor vanishes: it excludes a pure \(b^3\) term in \(h\). If each substituted \(b\) has total degree at most four, a \(cbb\) term has degree at most nine. An unrestricted cubic \(h(c,b)\) could instead give degree twelve. A robust implementation computes the actual residual degree rather than assuming either number.

Denote discovery, complete verification, and symbolic expansion by \(T_{\rm discover}\), \(T_{\rm verify}\), and \(T_{\rm expand}\). For \(N\) samples the bound has the form

\[
T_{\rm total}=T_{\rm discover}+T_{\rm verify}+T_{\rm expand}
+N\left(T_{\rm specialize}+T_{\rm quantum\ shot}+O(n^2)\right).
\]

The final term performs a dense binary output remapping; a sparse or factored remapping can cost less. Specialization is polynomial in the stored joint ANF, including its bit-mask bookkeeping. The reported \(O(n^8)\) bound is for one recognition calculation, not an established bound on every stage of the whole pipeline. Preprocessing must be included in cold-run comparisons and amortized explicitly in repeated-run comparisons.

The quantum branch is useful only when its actual residual circuit is preferable to the available classical branches. If \(G_{u,v}\) is quadratic, use the classical quadratic sampler. If its verified width is small, compare the existing exact classical width sampler. A large classical upper bound is not a lower bound on every classical method. A smaller logical register can also require more gates or more classical preparation.

## 4. Why the algebra research matters

The algebra generated by relative polar operators can supply invariant spaces, a common Lagrangian, and a description of the control-dependent invertible map. These objects become executable certificates for the reduction.

For example, if \(M(c)=I+N(c)\) and a certificate proves \(N(c)^\nu=0\) identically, then

\[
M(c)^{-1}=I+N(c)+\cdots+N(c)^{\nu-1}.
\]

When \(N(c)\) is affine-linear in the controls and \(\nu\) is fixed, this provides bounded-degree symbolic inversion with polynomial-size expansion. More generally, a verified nilpotent algebra \(J\) with \(J^\nu=0\) guarantees the identity for every \(N(c)\in J\). The exact full-polynomial certificate still has to be checked. Large nilpotency index or an implicit exponentially large expression does not give the same bound.

The concrete quantum goal is therefore to produce a low-cost residual phase circuit, with discovered coordinates and an exact sampling proof. Merely recognizing a matrix-algebra type does not establish a quantum speedup.

## 5. Prior-art comparison

The comparison separates established ingredients from the possible contribution of the full compiler.

| Contribution | Strongest inspected comparison | Verdict |
|---|---|---|
| Private Fourier elimination and its sign | Rötteler, Lemma 4: set the permutation to \(\pi_c(b)=\ell(c)+M(c)b\) for each fixed control | Direct specialization of an established identity. The residual sampling formula follows by normalization and Parseval. |
| Hybrid use of a smaller quantum processor | Bravyi–Smith–Smolin, Theorems 1–3: sparse-circuit tradeoffs and Pauli-based computation on a register governed by T count | Broad approach established. Those theorem statements do not establish the present hidden-control parameter, recognition step, or this exact one-shot full-output reduction. |
| Symbolic elimination and circuit extraction | Amy–Bennett-Gibbs–Ross, Proposition 5.1 and Algorithm 2 | Local Fourier elimination and synthesis are established. The inspected polynomial guarantee is for Clifford path sums; a comparison of general heuristics on these hidden-pencil instances remains needed. |
| Automatic hidden-coordinate recovery followed by this residual compiler | Current project certificate plus the construction above | Potential distinct integrated result; no equivalent end-to-end theorem found in the sources checked. This is a bounded search, not proof of priority. |
| Claimed practical or asymptotic advantage over best classical alternatives | No such benchmark or lower bound in this package | Unestablished. |

Rötteler's identity covers the supplied normal form, so it would be inaccurate to claim discovery of a new Fourier transform. Conversely, that lemma does not find an unknown basis from a public cubic polynomial. An equivalence claim for the full recognizer requires an actual recovery algorithm with matching input, promises, and bounds.

Bläser et al. also already study cubic IQP sampling with planted independent spaces as a verifiable-advantage protocol under two explicit conjectures (Theorem 4). Their Theorem 67 gives a classical rank-profile recovery algorithm in its large-independent-space regime, and Appendix A discusses centroid decomposition through the Jacobson radical and semisimple quotient. These are strong reasons to compare specific algorithms. They do not by themselves supply the relative-polar inverse-pencil certificate and terminal sampler specified here. The broad ideas of planted structure and algebraic decomposition should not be claimed as new.

## 6. Two other quantum directions

### Certified search with a smaller exponential base

For the project’s termwise factor-space search, let \(k\) be the optimum dimension for the supplied factorization. It is distinct from intrinsic cubic codimension after cancellation. The search branches over at most seven nonzero vectors in an uncovered three-dimensional factor space. A depth-\(k\) tree has \(O(7^k)\) nodes and polynomial-cost span/intersection predicates.

Montanaro's quantum backtracking theorem yields bounded-error witness discovery in \(O^*(7^{k/2})\) time after reversible predicate costs are included. An accepted witness can be checked classically. This is a direct application of a published quantum theorem; it is a useful implementation target, not a new speedup principle. Subsequent exact amplitude or event evaluation still has its own cost.

Under a stronger exact rank-gap promise, \(W=\{v:\operatorname{rank}T_f(v,\cdot,\cdot)\le2r\}\) is precisely a codimension-\(r\) subspace. Its density is \(2^{-r}\). Amplitude amplification plus subspace sampling gives \(O^*(2^{r/2})\) recovery with polynomial reversible linear algebra. This is again a specialization of known primitives and does not follow for an arbitrary quadratic-restriction space.

### A stronger originality target: quantum learning of a compressed certificate

Specify a coherent value oracle for an unknown cubic, a precise promised hidden-coordinate family, and the required output certificate. Montanaro's full-learning theorem uses \(2n^2+2\) quantum queries for arbitrary cubics, and its unrestricted full-learning lower bound is \(\Omega(n^2)\). A new target is to recover only the structural certificate on the promised family with fewer queries, while charging verification, classical postprocessing, and output size.

Caro–Naik–Slote's Theorem 11 already tests the visible family \(f(x,y)=x\cdot y+h(x)\) from constantly many function-state copies with a fixed distance promise. It does not recover an arbitrary hidden linear basis or an executable relative-polar certificate. Copy access, coherent oracle access, and explicit coefficient access must remain separate models.

No improved hidden-certificate learning theorem is proved here. It is the more ambitious route to a new problem-solving quantum algorithm rather than a compiler resource reduction.

## 7. Why ordinary cubic hidden shift is a weak advantage target

The bent-function hidden-shift quantum algorithm is already established by Rötteler's Theorems 6 and 7. In the explicit cubic setting there is also a direct polynomial classical method, independently derived in this investigation.

Given explicit cubic \(f\) and an oracle \(g(x)=f(x+s)\), the difference \(q=f+g\) is quadratic. Its coefficients require only the values at \(0,e_i,e_i+e_j\), or \(1+n+\binom n2\) classical queries to \(g\). Its polar form obeys

\[
B_q(u,v)=T_f(s,u,v).
\]

Solve this linear system for a representative \(s_0\). The ambiguity is the cubic radical \(R\). For \(t\in R\), \(\Delta_t f\) is affine, and its linear part depends linearly on \(t\). Matching the remaining linear discrepancy is another binary linear system. If \(f\) is bent, every nonzero derivative is balanced, so no nonzero \(t\) has constant derivative. The second system is injective and recovers the unique shift. Thus this particular access model supplies no exponential quantum advantage.

Amy–Stinchcombe also prove polynomial classical simulation for their explicitly defined implemented hidden-shift circuit family. Their theorem should not be extended to all hidden-coordinate controlled families without a reduction. The direct cubic argument above is sufficient for the stated explicit-input hidden-shift task.

## 8. Contract limitations and decision rule

This compiler preserves a terminal output distribution on the stated input. It is not an arbitrary coherent replacement inside a larger entangled computation. A separate channel or isometry theorem is required for such use.

Small control dimension alone does not imply small stabilizer nullity: \(f=a\sum_i x_i y_i\) has a one-control quadratic restriction but no nontrivial Pauli stabilizer in its full-support phase state. Similarly, dephasing the control of \(f=axy\) changes its eventual zero-bit probability from \(3/4\) to \(1/2\). The flat private-transform condition is what licenses the classical label draw.

Use the following decision rule: verify the complete certificate; compute the actual residual degree and size; compare classical quadratic/width methods to residual quantum execution; account for preparation, device routing, and error; choose the least expensive supported contract. The immediate next integration task is to connect the existing blind recognizer to the supplied residual emitter and measure that full pipeline on public inputs.

## 9. Reproducible checks completed in this investigation

The accompanying complete Python compiler accepts a supplied nilpotent-pencil normal-form certificate. It checks the inverse symbolically, verifies a supplied public-coordinate reconstruction, substitutes labels symbolically, and emits the residual quantum gates and OpenQASM. It is not an implementation of blind hidden-basis discovery. The gate-level reference uses NumPy; the Fourier identities use exact integers.

All 32 source cases passed, including random invertible hidden coordinate remappings, with 9,672 exact signed-amplitude comparisons covering their complete distributions. The checks included 1,832 private-label compilations, 64 residual gate programs, and nine additional emitter tests of degree zero through eight. Twelve source cases had a cubic or higher residual. The source dimensions were at most ten; these are correctness checks rather than performance benchmarks.

A nine-variable example produces a three-control cubic residual with no ancillas. A ten-variable example produces a four-control quartic residual with one ancilla. All tested gate states matched the exact target up to the explicitly tracked global sign, with maximum floating-point amplitude discrepancy below 1.6e-15 and zero observed ancilla leakage. The invalid-certificate and dephasing counterexamples also passed. See `results.json` for all cases and the precise scope limitations. The emitter was not run on hardware or passed through an external device compiler.

## 10. Primary sources inspected

1. Martin Rötteler, *Quantum algorithms for highly non-linear Boolean functions*, Lemma 4 and Theorems 6–9. https://arxiv.org/pdf/0811.3208
2. Sergey Bravyi, Graeme Smith, John A. Smolin, *Trading classical and quantum computational resources*, Theorems 1–3. https://arxiv.org/pdf/1506.01396
3. Matthew Amy, Owen Bennett-Gibbs, Neil J. Ross, *Symbolic Synthesis of Clifford Circuits and Beyond*, Proposition 5.1 and Algorithm 2. https://arxiv.org/pdf/2204.14205
4. Ashley Montanaro, *Quantum walk speedup of backtracking algorithms*, Theorems 1–2. https://arxiv.org/pdf/1509.02374
5. Ashley Montanaro, *The quantum query complexity of learning multilinear polynomials*, Proposition 1 and Theorem 2. https://arxiv.org/pdf/1105.3310
6. Matthias C. Caro, Preksha Naik, Joseph Slote, *Testing Classical Properties from Quantum Data*, Theorems 10–11. https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ITCS.2026.34
7. Matthew Amy, Lucas Shigeru Stinchcombe, *Polynomial-Time Classical Simulation of Hidden Shift Circuits via Confluent Rewriting of Symbolic Sums*, Definition 3, Proposition 23, Corollary 24. https://arxiv.org/pdf/2408.02778
8. Markus Bläser et al., *Verifiable quantum advantage based on polynomials with planted structures*, Theorem 67 and its rank-profile recovery algorithm; closely related work on cubic IQP structure and verification. https://arxiv.org/pdf/2609.39918

Project sources read: the current `RESEARCH.md` (version 4, especially the conditional extension), `quantum_simulator_aggregation_2026-12-10.md`, `quantum_compiler_simulator_index.md`, and `iqp_residual_campaign_report.md`. The reports' mathematical and empirical claims were used with their stated scope; this turn does not retrospectively certify every historical proof or benchmark.
