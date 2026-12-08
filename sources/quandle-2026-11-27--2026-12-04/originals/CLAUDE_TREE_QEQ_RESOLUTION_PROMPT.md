# Resolve TREE-QEQ using the accumulated results and new structural routes

Work on this research problem now. Conduct a prior-art search, audit the inherited results, and attempt original proofs or counterexamples. The main objective is a deterministic logspace-uniform NC² algorithm for unrestricted equality of unshared free-quandle expression trees. Improve to L if possible. A correct P-hardness reduction or a substantial intermediate theorem is also an acceptable research outcome.

The unrestricted problem remains unresolved in the material assembled here. Treat every proposed resolution as requiring an independent proof. Develop alternative approaches when an attempted lemma fails. Prioritize mathematical progress over expanding the manuscript or producing a large software framework.

## 1. Input model and exact target

Use the free quandle Q(a,b), with both operations available and syntax

\[
t ::= a\mid b\mid(t\triangleright t)\mid(t\triangleleft t).
\]

The inputs are two explicit, ordered, unshared trees. Repeated generator labels are permitted. Every repeated compound subtree is written out. Let n=|s|+|t| count all nodes in the two trees. State any change to leaf count, operation count, or bit size explicitly.

Define

\[
G(a)=a,\quad G(b)=b,
\]
\[
G(s\triangleright t)=G(t)^{-1}G(s)G(t),\qquad
G(s\triangleleft t)=G(t)G(s)G(t)^{-1}.
\]

The free quandle embeds faithfully as the conjugates of basis elements in F(a,b). Thus TREE-QEQ asks whether G(s)=G(t) in the free group. Use x^w=w^{-1}xw.

The primary question is whether TREE-QEQ belongs to deterministic logspace-uniform NC². State the exact uniformity and reduction conventions of every result. A logspace algorithm would imply the desired NC² bound. Deterministic LogDCFL membership would also suffice. Keep randomized bounds explicitly identified.

Preserve the distinction among tree equality, shared DAG equality, equality in a finitely presented knot quandle, evaluation in one finite quandle, braid identity, and equivalence of knot closures. Each transfer between these problems requires its own reduction.

## 2. Provenance of this research state

Two earlier working manuscripts were recovered and read while assembling this prompt, quandle_equality_manuscript.pdf and quandle_equality_stoc_full_version.pdf, dated November 28, 2026. Their tree result is conditional on SEP. Their main unconditional classification concerns DAG-QEQ. They contain written proofs and finite computational checks. Machine-checked completion and external peer review were not established.

An earlier research directive, Pasted text.txt, was also recovered. A second recovered text, Pasted text(2).txt, concerns a proposed TREE-QEQ-assisted SAT pipeline for knot distinction. That pipeline is research motivation. Its broad experimental program is outside the immediate classification task here.

A more recent Claude package is called treeqeq_research.zip, with updated claims in §9 of paper.pdf. Its source and §9 were supplied to this conversation only through a summary. All claims specific to that update must be audited from the package if it is available. If it is absent, keep those claims explicitly provisional and continue with the self-contained foundations below. Do not fabricate missing definitions, code, proof details, or experimental data.

The historical record also mentions older Lean work that was uncompiled. Establish build status afresh before describing a theorem as mechanized.

## 3. Baseline results to audit and preserve

The working manuscripts give the following baseline.

| Problem or family | Reported bound | Required qualification |
|---|---|---|
| TREE-QEQ over two generators | In P and NC¹-hard | Hardness uses a specified fixed-block encoding and uniform AC⁰ reductions |
| DAG-QEQ over two generators | P-complete under logspace reductions | Sharing is essential to the given reduction |
| Trees of right depth at most c log n | In L for each fixed c | Uses a polynomial-length virtual expansion |
| Unrestricted TREE-QEQ under SEP | In LogDCFL, hence uniform NC² | SEP remains a conjecture |
| General SLP-compressed free-group word problem | P-complete | Does not transfer hardness to the restricted tree grammar by itself |
| Free-group power word problem | AC⁰-Turing-reducible to ordinary free-group word problem | A low-complexity, polynomial-size translation into this representation is still required |

Check the published foundations and the manuscript-specific reductions before using them as lemmas. In particular, NC¹-hardness is compatible with L and NC² membership. It gives no conditional exclusion from NC.

For the P upper bound, construct paired SLP nonterminals P_v,N_v for each input node, generating its group interpretation and inverse. At a positive node v=s▷t use

\[
P_v\to N_tP_sP_t,\qquad N_v\to N_tN_sP_t.
\]

At a negative node use

\[
P_v\to P_tP_sN_t,\qquad N_v\to P_tN_sN_t.
\]

Each node contributes constant size. Apply the established compressed free-group algorithm to P_sN_t. This construction accounts for semantic duplication without establishing a parallel reduction algorithm for the resulting SLPs.

The manuscript's DAG hardness proof uses pairs (p,q) representing a Boolean value by G(p)G(q)^{-1}≠1. For u,v in a free factor H and a fresh generator z, define

\[
O(u,v)=uzvz^{-1},\qquad A(u,v)=[u,zvz^{-1}],
\]

with [u,v]=uvu^{-1}v^{-1}. Free-product normal forms give the OR and AND behavior. A fresh h packages a gate word w into the quandle pair (h^w,h). Input pairs are referenced by the DAG. Growing generators are embedded into F(a,b) using x_i↦b^{-i}ab^i, realized by a shared quandle prefix chain. Unfolding the references can cause exponential growth. Any tree hardness proof must solve that size problem.

Older chats also reported threshold-one QMIN/QEQ equivalences and an obstruction to polynomial-size logarithmic-right-depth balancing. Recover the exact QMIN objective and the exact balancing lower-bound family before relying on either claim. These were not independently reconstructed in this consolidation. Their relevance depends on the precise representation and minimization definition.

### Canonical conjugators

Let h(t) be the leftmost generator and define

\[
G(t)=W(t)^{-1}h(t)W(t),\qquad W(a)=W(b)=1.
\]

The recurrences are

\[
W(s\triangleright t)=W(s)W(t)^{-1}h(t)W(t),
\]
\[
W(s\triangleleft t)=W(s)W(t)^{-1}h(t)^{-1}W(t).
\]

Different heads immediately imply inequality. For a common head h,

\[
s=_Qt\iff W(s)W(t)^{-1}\in\langle h\rangle.
\]

The restricted group-word constructor is uv^{-1}x^{±1}v. Determine whether its duplication and dependency structure permit algorithms unavailable for unrestricted SLPs.

### Expansion mass

Let m(t) be the unreduced expansion length. Then

\[
m(a)=m(b)=1,\qquad m(s\star t)=m(s)+2m(t),
\]
\[
m(t)=\sum_{\ell\text{ leaf}}2^{d_R(\ell)}.
\]

Here d_R counts right-child edges. If r(t)=max d_R, then m(t)≤number_of_leaves(t)·2^{r(t)}.

For each fixed c, the family with m(s)+m(t)≤n^c has a logspace equality algorithm. Saturating counters test this condition. A logspace transducer emits any requested letter by descending through the three expansion blocks, recomputing subtree lengths and recording an orientation sign. Compose with the ordinary free-group word problem in L. The mass is unreduced length, so idempotent expressions may have huge mass while their reduced value is tiny.

## 4. Common-context cancellation and the unresolved fork

In the free quandle, fixing either operand makes the operation injective in the other operand. Fixing the right operand follows from quandle invertibility. For a fixed left operand x, suppose

\[
u^{-1}xu=v^{-1}xv.
\]

Then uv^{-1} centralizes x. Since x is conjugate to a free generator, C_F(x)=⟨x⟩, so uv^{-1}=x^k. The homomorphism F(a,b)→Z taking every generator to 1 takes every quandle element to 1. It takes uv^{-1} to 0 and x^k to k. Hence k=0 and u=v. The inverse operation has the analogous proof. Free-quandle left cancellation, also called the semi-latin property, has established prior art.

Consequently every one-hole context C is injective on the free quandle,

\[
C[u]=C[v]\iff u=v.
\]

A separate chat reported a finite check on 150 distinct values through three signed operations on two generators, covering 45,000 signed evaluations. This was supporting evidence for fixed-left injectivity. The centralizer proof above supplies the general argument.

A concrete logspace preprocessing procedure compares same-sign roots. If their left siblings are syntactically equal, descend into the right children. If their right siblings are syntactically equal, descend into the left children. Require matching operation signs in BOTH rules. Otherwise stop and apply the residual mass test. Parenthesized subtree spellings can be compared using position and nesting counters. There are at most linearly many descents.

For example, T_0(x)=x and T_{k+1}(x)=a▷T_k(x) have m(T_k(x))=2^{k+1}−1 for a leaf x. Nevertheless T_k(u)=T_k(v) iff u=v. Thus cancellation gives a strict enlargement of the mass test's coverage.

An additional sound extension allows cancellation when the sibling pair is certified equal by a fixed L-decidable equality subroutine, such as a fixed-cutoff polynomial-mass procedure. Store the current input positions while running that subroutine. Any recursive use of the expanded procedure itself needs an explicit space and time analysis.

The operation-sign guard is necessary. The pair a▷b and a◁b shares its right subtree but is unequal for distinct generators.

When both corresponding children differ, the parents may still agree. A two-generator example from self-distributivity is

\[
(a▷b)▷a=(a▷a)▷(b▷a).
\]

Both corresponding child pairs are unequal. Childwise equality checks cannot characterize parent equality.

There is an exact transport equation. For group interpretations x,u,y,v of quandle elements and signs ε,δ∈{+1,−1},

\[
x^{u^\varepsilon}=y^{v^\delta}
\iff y=x^{u^\varepsilon v^{-\delta}}.
\]

This includes the positive fork criterion y=x^{uv^{-1}}. It relocates the difficulty to a compressed conjugation equation. Its displayed form alone supplies no complexity improvement.

Investigate comparisons C[u]=D[v] with different contexts, partial inverses of injective context maps, and intersections of their images. Look for a representation with polynomially many states and a provable polylogarithmic dependency depth. State the invariant, completeness argument, and total representation size. Heavy-path decomposition gives logarithmically many light edges, while the composition of functions along a heavy path still needs an efficient representation and algorithm.

Cancellation is valid for universal free-quandle equality. A fixed-left operation may collapse values in a finite quotient. Thus stripping a context need not preserve the original pair's least separating prime.

## 5. SEP and the latest provisional results

Use the fixed faithful Sanov representation

\[
A=\begin{pmatrix}1&2\\0&1\end{pmatrix},\qquad
B=\begin{pmatrix}1&0\\2&1\end{pmatrix},\qquad M(t)=\rho(G(t)).
\]

For unequal terms define

\[
q(s,t)=\min\{p\text{ odd prime}:M(s)\not\equiv M(t)\pmod p\}.
\]

SEP asserts the existence of constants C,k with q(s,t)≤Cn^k for every unequal size-n input pair. It concerns algebraically unequal terms, the prime's VALUE, and this fixed matrix assignment.

For D=M(s)−M(t)≠0, define d=gcd(|D_11|,|D_12|,|D_21|,|D_22|). The bad primes divide d. The unconditional row-norm and primorial argument gives q=O(m(s)+m(t)+1), hence at most exponential in n. This does not provide the desired polynomial bound.

Under SEP, a deterministic auxiliary pushdown machine enumerates the polynomially bounded primes and evaluates each tree modulo p. Its work tape holds O(log n) bits. The additional pushdown stores recursion frames. Arithmetic uses determinant-one matrix adjugates. Total time is polynomial, giving LogDCFL⊆NC². Account for the pushdown explicitly when discussing whether this can be improved to L.

The following are claims from Claude's newer summary, awaiting source-level audit.

1. If w=G(s)G(t)^{-1} is nontrivial in F/F'', an affine quotient over F_p with p≤100n separates it. Check the generator rank, allowed affine assignments, size convention, signs, finite-field assumptions, and proof of the numerical constant.
2. Of 238 difficult nine-leaf pairs, 174 had such affine witnesses, already at p≤5. Establish whether the other 64 were proven to agree modulo F'', or merely survived a selected search.
3. There are unequal pairs V_d,b of reported size 4^{d+1}−7 that agree in every quotient whose inner group has derived length at most d. Recover the valid starting d, size convention, construction, and proof of inequality.
4. A covering-family counterexample gadget improved from cubic to quadratic dependence on family size. The reported sufficient refutation target is K²σ=m^{o(1)}, where K component trees of size σ cover all odd primes up to m. Recover the exact covering event, gadget, nonidentity proof, and total tree-size bound.
5. Earlier γ_{k+1} pairs always separate in S_3 because one-hole contexts act bijectively on the three-element dihedral quandle. Check the precise construction and interpretation.
6. A reported enumeration examined about 5.2 million distinct values through nine leaves. Among the 167 odd primes up to 1000, the best tree covered 10 versus 11 for comparison random integers. A cover used 52 trees versus 38 for the comparison data. These numbers are experimental reports, with no asymptotic implication established.
7. Among 12 nondegenerate iterated contexts, 11 hit 46–83 primes up to 3000 in 100 steps, while one hit a single prime. An earlier apparent full cover was discarded because its tested coordinate was exactly zero over Z. Audit identities before interpreting modular coverage.
8. Earlier work reported a linear lower bound on the required prime range, including a numerical coefficient around 0.26 under a particular size convention. Recover the proof and convention before citing the coefficient.

The newer summary calls a witness family D_p. Recover its exact definition before identifying it with the fixed Sanov tests. The simplicity of PSL_2(F_p) for p≥5 supplies no polynomial separation bound by itself.

Keep two conjectures explicit. Original SEP uses fixed A,B. An enlarged family may combine affine assignments with Sanov witnesses. An affine witness proves the enlarged statement for that pair. To prove original SEP for it still requires a fixed-matrix witness.

If the affine theorem is valid, an enlarged-family NC² proof could concentrate on nontrivial w∈F''. For two generators there are [p(p−1)]² assignments into Aff(F_p), a polynomial number for polynomial p. A proof must establish uniform enumeration and evaluation of the entire family. Arbitrary finite-quandle tables or arbitrary high-degree permutation representations have different description and evaluation costs.

The derived-length obstruction only defeats each fixed derived-length bound. Free groups are residually finite p-groups, so every nontrivial element has some finite solvable witness. Its size may be too large. The obstruction leaves open solvable families whose derived length grows with n. It does not by itself force every successful proof to use a nonsolvable quotient.

## 6. Primitive-vector formulation to investigate

This formulation was derived and checked while preparing the present prompt. Independently verify it. The vector encoding has prior art in parabolic and symplectic quandles. Assess novelty only for a precisely stated further consequence.

Set

\[
J=\begin{pmatrix}0&1\\-1&0\end{pmatrix},\quad
\eta(a)=1,\quad\eta(b)=-1,\quad
v_a=(1,0)^T,\quad v_b=(0,1)^T.
\]

Choose signed primitive integer vectors recursively so that

\[
M(t)=I+2\eta(h(t))v_tv_t^TJ.
\]

For ε=1 at ▷ and ε=−1 at ◁, the recurrence is

\[
v_{s\star_\varepsilon t}
=v_s-2\varepsilon\eta(h(t))\det(v_t,v_s)v_t.
\]

It follows because M(t)^{-ε}=I−2εη(h(t))v_tv_t^TJ and conjugation transports v_s by this unimodular matrix. Primitive coordinates are preserved. Although the recurrence chooses a sign, M(t) sees v_t only up to sign.

For equal heads and any odd prime p, the vectors are nonzero modulo p and

\[
M(s)\equiv M(t)\pmod p
\iff v_s\equiv v_t\pmod p\ \text{or}\ v_s\equiv-v_t\pmod p.
\]

For unequal same-head terms define positive integers

\[
c_-=\gcd(|v_{s,1}-v_{t,1}|,|v_{s,2}-v_{t,2}|),
\]
\[
c_+=\gcd(|v_{s,1}+v_{t,1}|,|v_{s,2}+v_{t,2}|).
\]

Then bad odd primes are exactly the prime divisors of c_-c_+, and gcd(c_-,c_+) divides 2. Positivity here uses inequality and the faithful matrix embedding. Equal terms can give one gcd equal to zero.

Different-head terms are always separated modulo 3. Equality of their rank-one matrices would force a square root of −1 in F_3.

A useful special case takes the fixed left term a and v_u=(r,s)^T with head sign η. Then

\[
v_{a▷u}=(1+2\eta rs,\ 2\eta s^2)^T.
\]

If a▷u≠a, comparison with a gives c_-=2|s| and c_+=2. Its bad odd primes are precisely the divisors of the coordinate s. This connects coordinate-covering experiments to the exact matrix event in this special case. For general pairs, testing one coordinate without a proof of equivalence can give spurious coverage.

A deterministic finite check generated 300 recurrence steps and made 5,000 random pair checks over the primes 3,5,7,11,13,17,19,23,29,31, with seed 83251. It checked vector primitivity, the matrix recurrence, the ± criterion, the gcd condition, and different-head separation. These checks supplement the algebraic derivation. They do not prove an asymptotic bound, and their source is not bundled with this prompt.

There is a further context-collision criterion to audit. Suppose u,v have the same head, x is any free-quandle element, and p≡3 mod4. For either common operation sign,

\[
M(x\star u)\equiv M(x\star v)\pmod p
\]

holds exactly when M(u)≡M(v) mod p, or both det(v_u,v_x) and det(v_v,v_x) vanish modulo p. After an SL_2 change of coordinates sending v_x to (1,0), the context sends (r,s) to (1+2εηrs,2εηs²). If the two output vectors have opposite signs, then s²=−t², forcing s=t=0 and the contradiction 1=−1. Equal output signs give input vectors equal up to sign unless both second coordinates vanish. Thus a fixed-left context newly hides a separating prime in this residue class only through simultaneous determinant divisibility. The same-head assumption is essential. A finite check covered all 585,472 input-vector pairs across p=3,7,11,19, both operation signs, and both input head signs, with v_x=(1,0).

Can the tree recurrence force a polynomial bound on the least odd prime missing c_-c_+? Can primitivity, determinant identities, or the distribution of factors across the two gcds control the covered primes? Their coprimality alone supplies no size bound, and their bit lengths may still grow exponentially. Seek a genuine recurrence inequality or construct a family violating a proposed one.

## 7. Prior art and attribution

Search primary literature, references, subsequent work, and alternative terminology. Verify exact hypotheses and representation sizes. Do this before claiming a new complexity classification or structural theorem.

The following are starting points with relevant scope.

- Joyce, *An Algebraic Approach to Symmetry* and *A classifying invariant of knots, the knot quandle*. These supply the free-group model and knot-quandle foundations. https://repository.upenn.edu/bitstreams/b4fa6680-35f5-436f-8ae9-3f5714d7255f/download
- Lohrey, *Word Problems and Membership Problems on Compressed Words*, SIAM J. Comput. 35(5), 2006. Theorem 4.9 gives P-completeness for the compressed word problem of F_2. https://doi.org/10.1137/S0097539704445950
- Lohrey and Weiß, *The Power Word Problem*, MFCS 2019. Check the exact AC⁰-Turing reduction and what it permits for a proposed translation. https://arxiv.org/abs/1904.08343
- Ganardi and Lohrey, *A universal tree balancing theorem*. Balancing introduces a derived two-sorted algebra of values and contexts. Complexity of that context algebra remains part of our task. https://arxiv.org/abs/1704.08705
- Kassabov and Matucci, *Bounding the residual finiteness of free groups*. Track expanded word length, finite-group order, and prime size separately. https://arxiv.org/abs/0912.2368
- Bradford and Thom, *Short Laws for Finite Groups and Residual Finiteness Growth*. Published short-law bounds concern expanded words and finite-group orders. Count the cost of expressing a law as an unshared quandle tree. https://arxiv.org/abs/1701.08121
- Bardakov, Singh and Singh, *Free quandles and knot quandles are residually finite*. Qualitative residual finiteness supplies no polynomial tree-size bound for the fixed Sanov assignment. https://arxiv.org/abs/1805.07630
- Bardakov, Passi and Singh, *Zero-divisors and idempotents in quandle rings*. Locate and verify the free-quandle semi-latin result and its conventions. https://ir.library.osaka-u.ac.jp/repo/ouka/all/88489/
- Jo and Kim, *Symplectic quandles and parabolic representations of 2-bridge Knots and Links*. Relevant established vector methods and determinant operations. https://arxiv.org/abs/2002.10792
- Rafe Jones, *The density of prime divisors in the arithmetic dynamics of quadratic polynomials*. Its density-zero results apply to specified quadratic families. Prove that an actual context recurrence satisfies the hypotheses before applying them. https://arxiv.org/abs/math/0612415
- Dehornoy, *Some aspects of the SD-world*. Check the normal-form algorithms and whether their complexity parameter is expanded or tree size. https://dehornoy.lmno.cnrs.fr/Surveys/Diz.pdf
- Belk and McGrail, *The Word Problem for Finitely Presented Quandles is Undecidable*. Its conjugation-based reductions are relevant attribution, with a different presentation model. https://eprints.gla.ac.uk/374034/1/374034.pdf

Also investigate restricted SLPs with inverse duplication, compressed conjugation, free-group equations and centralizers, tree contraction, finite-algebra expression evaluation, parallel recompression, Dyck cancellation, and explicit hitting sets for structured arithmetic computations. Check whether the exact tree grammar has already been studied under another name.

The present searches did not establish an exhaustive novelty assessment or a published resolution. State the scope of your own search accurately.

## 8. Prioritized attacks and falsification requirements

Begin by auditing the foundations needed for your strongest candidate. Then select one main attack and execute it. Keep other directions available when a concrete obstruction appears.

1. **Different-context and fork transport.** Develop a bounded representation for C[u]=D[v], centralizer constraints, or partial context inverses. Test self-distributive equalities, inverse-operation cancellations, same-head forks, and arbitrarily deep right spines. A decomposition needs a polynomial state bound and a deterministic low-depth construction.
2. **Primitive vectors and congruence content.** Derive recurrences for c_±, determinants, and exceptional primes. Try to prove a tree-size bound on prime coverage or construct a counterexample to a proposed bound. Explain exactly where huge integer height enters.
3. **Weaker finite-witness hypotheses.** Original SEP may be stronger than needed. Consider affine plus Sanov tests, or all generator assignments into SL_2(F_p) for polynomially bounded p. There are polynomially many such assignments in fixed rank. Prove soundness, completeness, enumeration cost, and auxiliary-pushdown evaluation cost. Study finite-group laws with unshared quandle-term size as the parameter.
4. **Growing-depth solvable witnesses.** Audit V_d, relate its size to d, and test witnesses in nilpotent or solvable groups whose depth grows with n. A bound on depth alone is insufficient. Bound group-element description size, operation cost, number of tests, and their construction.
5. **Restricted compressed normal forms.** Attempt parallel longest-common-prefix, cancellation, or cyclic-subgroup membership for the exact constructor uv^{-1}x^{±1}v. If tree contraction produces contexts, solve the resulting context operations. A polynomial-time compressed-string subroutine cannot establish the requested NC² bound by itself.
6. **Refutation through covering.** Verify the quadratic gadget and target a sequence of unequal pairs of size n_m=m^{o(1)} that agree modulo every odd prime at most m. Establish nonidentity over Z independently of modular agreement. Include nondegenerate iterates, adversarial contexts, and comparison data with matched height and sampling conventions.
7. **Tree-preserving hardness.** If the structural algorithms encounter substantial barriers, attempt a logspace reduction from a P-complete source problem. Give a recurrence for total unfolded tree size, including fresh-generator encodings. Explicitly solve fan-out or reusable-state extraction. Producing a shared DAG re-establishes the baseline theorem.

These are starting directions. Generate additional approaches when they address a specific unresolved obligation. A proof of TREE-QEQ in NC² need not prove SEP. A counterexample to SEP would leave other routes to NC² open.

For every proposed lemma, first give a precise statement, derive a testable consequence, and search for a small counterexample using independent exact free-group reduction. Then seek a general proof. Preserve failures and use their obstruction to choose the next attack.

For the reported 238 hard pairs, useful first measurements are the residual mass after syntactic and certified-semantic context cancellation, exact F/F'' classification, and least separating primes before and after stripping. This determines whether difficulty comes from the common context, the surviving fork, or a metabelian blind spot. Label the dataset unavailable if its bytes are absent.

## 9. Verification, complexity accounting, and output

For an algorithm, provide its invariant, proof of soundness and completeness, accepted input representations, handling of both operation signs, work and space bounds, circuit depth and processor count where relevant, and uniform construction. Account for output length, integer bit lengths, all preprocessing, and every invoked subroutine.

For a reduction, prove both directions and a polynomial unshared output-size bound. For an obstruction, identify the exact representation or method it defeats and give an explicit infinite family when possible. A failure of a balancing method supplies no lower bound for the decision problem by itself.

P≠NC and P≠NC² are assumptions. If TREE-QEQ is P-hard and SEP holds, then P=NC² under the stated reduction conventions. The currently known NC¹ lower bound does not yield this conclusion.

Implement only experiments that discriminate among the main hypotheses. Use exact arithmetic and an independent small-instance oracle. Record seeds, enumeration rules, definitions of size, full counterexample trees, and raw results. Include one-hole contexts, equal and unequal forks, inverse signs, huge unreduced idempotent expressions, deep-derived examples, and cases surviving metabelian tests. Experimental plateaus and random-map comparisons supply evidence with explicitly bounded scope.

Formalize successful structural lemmas or reduction correctness in Lean 4 when feasible. Report the actual toolchain and build result. Completed formalizations must have no sorry or unreported axioms. Keep written proofs, compiled formal proofs, and finite tests identifiable.

Start your response with the strongest result you actually establish. Give a compact ledger of inherited claims, their audit status, and exact remaining gaps. If a full resolution emerges, present the complete proof and an independent attempt to break it. If it remains open, provide the strongest new proved theorem, explicit counterexamples to failed approaches, and the smallest unresolved lemma your work reaches.

For any delivered code, include complete source files and reproduction instructions. Bundle multiple deliverable files into a ZIP. Preserve available previous results and source when extending a package. If you revise the manuscript, align every theorem and novelty statement with the verified result. Assess future publication venues from the contribution actually obtained, including venues beyond the previously discussed STOC target.

Execute the investigation. Continue through recoverable failures, and replace failed strategies with approaches motivated by their precise obstructions. A correct unresolved outcome with a tighter mathematical frontier is acceptable. A resolution requires every essential proof obligation to be closed.
