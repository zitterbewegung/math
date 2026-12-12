# Quantum algorithms for alternating trilinear tensor problems

Research and executable verification, 10 December 2026.

## 1. Results and computational targets

This investigation constructs algorithms whose outputs are algebraic solutions: a tensor radical, an exact representation on a minimum-dimensional quotient, an isotropic subspace, or a planted hidden subspace. The implementation is a classical simulation of the specified quantum operations. Its execution time is not a quantum benchmark.

The principal theorem established below is the following. Let an unknown alternating trilinear form be given through scalar evaluation on binary vectors. Write `n` for its ambient dimension and `k = n - dim(rad(T))` for its active dimension. There is a bounded-error quantum algorithm that discovers the active coordinates and outputs an exact minimum-dimensional representation using O(k^2) queries at constant error, without being supplied k or the coordinates. For n >= k >= 6, the optimal quantum query complexity for this reconstruction task is Theta(k^2), and the optimal classical scalar-query complexity is Theta(nk + k^3). The upper bounds hold without knowing k; lower bounds hold even when it is supplied. Exactness describes the output on a successful run, not zero-error certification.

The second principal construction concerns explicit tensor coefficients. Under a specified contraction-rank promise, a quantum algorithm recovers a planted codimension-r isotropic subspace using O(2^(r/2)) expected rank-predicate calls and polynomial space. This improves the search exponent of a verified classical rank-profile method under the same large-planted-space regime. It does not solve unrestricted maximum isotropic-space search.

| Target | Input | Quantum result | Comparison and status |
|---|---|---|---|
| Entire radical | Coherent scalar evaluation | O(n + log(1/delta)) queries; Theta(n) worst-case at constant error | Classical scalar-query worst case Theta(n^2); proofs below |
| Minimum active-coordinate reconstruction | Same evaluation, no supplied coordinates or k | Theta(k^2) at constant error, for n >= k >= 6 | Classical Theta(nk + k^3); exact full classical output on success |
| Construct an isotropic space | Same evaluation | O(n) queries, dimension at least ceil((sqrt(8n+1)-1)/2) | Classical emulation O(n^2) scalar queries; no matching task lower bound claimed |
| Planted isotropic space | Explicit tensor and rank-gap promise | Expected poly(n) 2^(r/2) time, polynomial space | Compared with an established poly(n) 2^r rank-profile algorithm |
| Alternating trilinear form equivalence | Two explicit tensors over F_q | Published conditional q^(n/3) poly(n,log q) algorithm | Heuristic algebraic subroutines and exponential quantum space [5] |

The first two rows are oracle-query statements. They do not imply a runtime advantage when the full coefficient table is already available to both algorithms.

## 2. Definitions and access model

Let V = F_2^n. An alternating trilinear form T: V x V x V -> F_2 is linear in each argument and vanishes whenever two arguments agree. In characteristic two it is invariant under permutations of its arguments. Its independent coefficients are T(e_i,e_j,e_l), i < j < l. An implementation must include all six distinct permutations when evaluating a nonzero coefficient; substituting T(z,z,z) would always give zero.

For the stated asymptotic confidence bounds take 0 < delta <= 1/3. The code accepts the larger range 0 < delta < 1 and uses the explicit sampling formulas. Zero active dimension is covered by those formulas; Theta(k^2) optimality is stated only for k >= 6.

The quantum evaluation oracle is

\[
U_T|x,y,z,b\rangle=|x,y,z,b\oplus T(x,y,z)\rangle.
\]

A classical scalar query returns one bit T(x,y,z). Both models permit arbitrary vectors as arguments. A classical oracle returning an entire contraction vector would be a stronger classical access model and would remove the scalar-to-vector query advantage used here.

Define

\[
R=\operatorname{rad}(T)=\{v:T(v,x,y)=0\text{ for all }x,y\},\qquad
k=n-\dim R.
\]

An isotropic space W satisfies T|_(W x W x W) = 0. This is weaker than membership in the radical: a radical direction vanishes against all ambient arguments, whereas isotropy only restricts triples inside W.

The required reconstruction output is a classical k-by-n matrix C of full row rank and all independent coefficients of an alternating form tau on F_2^k, such that

\[
T(x,y,z)=\tau(Cx,Cy,Cz).
\tag{1}
\]

The representation need not be an isomorphism canonical form. Choosing C in reduced row-echelon form makes the chosen quotient coordinates deterministic once its row space is known, but does not canonize a tensor under arbitrary changes of ambient basis.

## 3. One quantum query extracts a whole contraction

For fixed classical x,y, write lambda_(x,y) for the n-bit vector representing z -> T(x,y,z). Prepare a uniform superposition of z and a phase-kickback answer qubit. One evaluation query followed by Hadamards gives

\[
2^{-n/2}\sum_z(-1)^{T(x,y,z)}|z\rangle
\xrightarrow{H^{\otimes n}} |\lambda_{x,y}\rangle.
\]

Thus one quantum query returns the entire contraction exactly. This is the established Bernstein-Vazirani finite-field Fourier mechanism [1,2,3]. No new quantum primitive is claimed.

Its role here is to produce information needed by a specific tensor reconstruction algorithm. A direct classical scalar implementation needs n evaluations to obtain the same vector.

## 4. Radical discovery and the escape lemma

Every contraction annihilates R. Their collective span is exactly R-perp: if a vector annihilates every contraction, it belongs to R by definition.

For v not in R, consider B_v(x,y) = T(v,x,y). This is a nonzero alternating bilinear form, so its rank rho is even and at least two. For uniform x,y,

\[
\Pr[B_v(x,y)=1]
=\frac{1-2^{-\rho}}2\ge\frac38.
\tag{2}
\]

To prove the equality, a fraction 2^(-rho) of x lie in the bilinear radical. For every remaining x, the resulting nonzero linear function of y is balanced.

Suppose S is the span of contractions collected so far and S is a proper subspace of R-perp. Choose v in S-perp but outside R. If a new contraction evaluates to one on v, it is outside S. Therefore each independent fresh sample increases the rank with probability at least 3/8 while the span is incomplete.

### 4.1 Supplied exact dimension

If the true k is supplied, collect contractions until their rank reaches k. The expected number is at most 8k/3. Completion then certifies the radical under that promise. A supplied upper bound K > k does not justify waiting for K independent samples.

For a bounded budget of m samples,

\[
\Pr[S\ne R^\perp]\le(2^k-1)(5/8)^m.
\tag{3}
\]

There are 2^k-1 nonzero cosets of R; each false direction survives all samples with probability at most (5/8)^m. This explains the union factor. Taking

\[
m=\left\lceil\frac{k\ln2+\ln(1/\delta)}{\ln(8/5)}\right\rceil
\]

and returning Failure if the observed rank is less than k gives an always-correct-or-fail procedure, assuming the supplied k is correct. Without a dimension promise, replacing k by n in this sampling budget gives a standard bounded-error radical procedure.

### 4.2 No supplied dimension or hidden coordinates

Use cumulative sampling with

\[
L=\left\lceil\frac32\ln(3/\delta)\right\rceil.
\tag{4}
\]

After each contraction sample, let m be the total samples so far and j the rank of their span. Stop when m reaches 8(j+L), or when j=n. Rank increases only raise the stopping threshold, so this rule uses at most 8(k+L) queries on every input of active dimension k.

For the error bound, imagine continuing the sampling process even after a premature stop. Before reaching k, every rank increment has conditional probability at least 3/8. The rank after m samples therefore stochastically dominates min(k,X), where X is Binomial(m,3/8). A false stop at rank j<k occurs at m_j=8(j+L) and implies X<=j. Its mean is 3(j+L), at least 3j, so a standard Chernoff lower-tail bound gives probability at most exp(-2(j+L)/3). Summing over j>=0 yields

\[
\Pr[\text{premature stop}]
\le\frac{e^{-2L/3}}{1-e^{-2/3}}<\delta.
\]

Thus radical discovery uses O(k+log(1/delta)) queries in the worst case, without k. The rank-n shortcut is exact and only reduces its cost. This sharper cumulative rule is the default implementation.

An alternative consecutive-dependence rule is also useful: at rank j, stop after ceil(((j+1)ln2+ln(1/delta))/ln(8/5)) dependent samples. Its error is at most delta by a stagewise union bound; its expected radical cost is O(k+log(1/delta)), but its deterministic bound is larger. The implementation retains it as an optional method.

Stopping early can produce an incorrect radical. The procedure is a bounded-error algorithm; it is not a deterministic certificate of completion. The tests independently check the full tensor on small instances, but that exhaustive verification is not hidden inside the advertised query bound.

### 4.3 Relation to existing Fourier methods

For F(x,y,z) = T(x,y,z), a shift (0,0,v) is a zero period exactly when v lies in R. Li-Yang's Fourier-support/linear-structure relation therefore applies [1]. Partial Fourier sampling of z after uniform classical x,y gives the same z-frequency marginal as full Fourier sampling of F. Equation (2) supplies the explicit tensor escape bound. This is a demonstrated specialization, rather than a claim that the Fourier method was invented here.

## 5. Recover the exact minimum-dimensional tensor

After discovering R-perp, put its basis into a k-by-n reduced row-echelon matrix C. Let J = (p_1,...,p_k) be its pivot columns. The coordinate inclusion B: F_2^k -> F_2^n, B e_i = e_(p_i), satisfies CB = I.

Define

\[
\tau(a,b,c)=T(Ba,Bb,Bc).
\]

For every x, x - BCx lies in ker C = R. Expanding by trilinearity and discarding radical terms proves (1).

For each pair i<j, apply the one-query contraction circuit to

\[
c\longmapsto T(e_{p_i},e_{p_j},Bc).
\]

This gives a full k-bit core contraction in one original oracle query. At most binom(k,2) such queries learn every independent core coefficient. The pivot inclusion uses only coordinate wiring; a dense linear embedding circuit is unnecessary.

Minimality follows directly. If another factorization uses a linear map D, then ker D is contained in R. Consequently rank D >= n - dim R = k. The constructed representation attains the minimum.

Combining this core learner with (4) gives

\[
Q\le8(k+L)+\binom{k}{2}
=O(k^2+\log(1/\delta)).
\tag{5}
\]

At constant error this is O(k^2), with no dimension hint. With exact promised k, the always-correct-or-fail version has budget O(k^2 + log(1/delta)); its Las Vegas version has expectation at most 8k/3 + binom(k,2).

### 5.1 Classical comparison

A scalar classical algorithm can obtain each contraction in n queries, discover the same coordinate span, and then query the binom(k,3) core coefficients individually. With cumulative stopping, this uses at most 8n(k+L)+binom(k,3) scalar queries. Thus the worst-case bound is O(nk+k^3) at constant error, without k. With exact k, the Las Vegas version has expectation at most (8/3)nk + binom(k,3). The core is learned directly in its discovered coordinates; it does not pay n queries for every core contraction.

### 5.2 Space and full work

The output contains O(nk+k^3) bits. Merely writing it costs that much classical work, even when the quantum query count is independent of n. Keeping k independent length-n rows requires O(nk) bits. Elementary elimination and coefficient bookkeeping are polynomial; a straightforward implementation can spend O(nk) work processing a sampled row and O(k) per core coefficient extraction, besides oracle compilation.

If an explicit coefficient list is the input, contractions can be computed classically. A dense table has binom(n,3) independent bits, and a straightforward reversible evaluation circuit has polynomial cost in that table size. Therefore (5) is not an unconditional improvement in total runtime for explicit tensors. It is a matched separation in coherent versus scalar evaluation access.

## 6. Matching query lower bounds

These lower bounds apply to returning a complete classical factorization, not merely the active dimension, one isotropic space, or a quantum state.

### 6.1 Counting zero-radical cores

There are 2^binom(k,3) alternating trilinear forms on F_2^k. For a fixed nonzero v, imposing v in the radical sets binom(k-1,2) independent coefficients to zero after changing basis. A union bound gives

\[
\Pr[\operatorname{rad}(\tau)\ne0]
\le(2^k-1)2^{-\binom{k-1}{2}}<\frac12
\]

for k >= 6. Thus at least 2^(binom(k,3)-1) cores have zero radical.

### 6.2 Classical lower bound

The number of possible codimension-k radical spaces is the Gaussian binomial coefficient [n choose k]_2, at least 2^(k(n-k)). For each radical, select fixed quotient coordinates and each zero-radical core above. Distinct choices yield distinct tensors. The number of possible inputs is at least

\[
M\ge2^{k(n-k)+\binom{k}{3}-1}.
\]

A scalar classical query supplies one bit. A depth-q deterministic query tree has at most 2^q leaves and can correctly identify at most that many equiprobable inputs. Averaging also proves the randomized bounded-error lower bound Omega(log M). For n >= k >= 6 this is Omega(nk+k^3), matching the construction.

### 6.3 Quantum lower bound

Restrict to tensors with a known active embedding in the first k coordinates. There are still at least M_0 = 2^(binom(k,3)-1) possible zero-radical cores. An evaluation oracle on their effective 3k-bit domain can be expanded as a linear combination of at most D+1 fixed operators, D=2^(3k), with the input-dependent phase signs as coefficients.

After q queries, all possible final pure states lie in a span of dimension at most (D+1)^q: expand the product of the oracle operators and the intervening input-independent unitaries. Deferred measurements and an arbitrary input-independent workspace do not increase this bound. Ignored ambient coordinates only change fixed operators, not their number.

A measurement distinguishing M_0 equiprobable states in a d-dimensional span has average success at most d/M_0: sum its correct-output probabilities and use that each unit vector projector is bounded by the identity on that span. Therefore constant success requires (D+1)^q >= c M_0, giving q = Omega(k^2). Combined with (5), the bound is Theta(k^2).

Expected-query lower bounds follow by truncating an algorithm at a constant multiple of its worst-case expectation and retaining constant success. The proof uses standard information/dimension methods also underlying polynomial-learning lower bounds [3]; the restricted tensor count is given explicitly here.

### 6.4 Radical-only optimality

For a separate radical-only lower bound, let T = e_0^* wedge B, where B is an alternating bilinear form on an (n-1)-dimensional complementary space, of nonzero even rank approximately half that dimension. Then rad(T)=rad(B). Every subspace of the appropriate dimension occurs as rad(B), giving 2^Omega(n^2) different required outputs. Classical scalar queries require Omega(n^2); the quantum operator-span argument on a 3n-bit domain gives Omega(n). The O(n)-quantum and O(n^2)-classical sampling algorithms match these bounds.

## 7. Constructing isotropic spaces

For an isotropic space W = span(w_1,...,w_j), let

\[
K(W)=\{v:T(v,w_a,w_b)=0\text{ for all }a<b\}.
\]

We have W subset K(W). Any v in K(W) outside W extends W to an isotropic space. Each defining row is a contraction available in one quantum query. Because

\[
\dim K(W)\ge n-\binom j2,
\]

an extension is guaranteed whenever n > j(j+1)/2. This constructs dimension at least

\[
s(n)=\left\lceil\frac{\sqrt{8n+1}-1}{2}\right\rceil.
\]

Stop when this dimension is reached. Caching rows uses at most binom(s(n)-1,2) < n queries for n>0. Continuing until K(W)=W produces an inclusion-maximal space but can require more queries; it does not guarantee maximum dimension.

After radical recovery, the same construction on the k-dimensional quotient and lifting back gives dimension at least n-k+s(k). Quotient contractions can be queried directly without learning the entire cubic core first. This version has worst-case O(k+log(1/delta)) queries using cumulative radical discovery, with correctness probability at least 1-delta.

A concrete obstruction to greedy optimality is

\[
T=z^*\wedge(x_1^*\wedge y_1^*+x_2^*\wedge y_2^*)
\]

on dimension five. The span of z,x_1,x_2 is an inclusion-maximal isotropic space of dimension three; the span of x_1,x_2,y_1,y_2 is isotropic of dimension four. Thus the distinction is necessary, not hypothetical.

## 8. Planted isotropic recovery from explicit coefficients

Suppose h=n-r is supplied and the following exact promise holds:

\[
W=\{v:\operatorname{rank}T(v,\cdot,\cdot)\le2r\}
\tag{6}
\]

is an h-dimensional isotropic subspace. The input is the explicit tensor; W is not supplied.

Maintain a discovered subspace S subset W-perp. At j=dim S<r:

1. Compute H=S-perp and prepare its uniform superposition.
2. Use the reversible contraction-rank predicate in (6) for standard amplitude amplification [7]. The marked fraction in H is exactly 2^(-(r-j)).
3. Measure the predicate and restart on rejection. Conditional on acceptance, the vector register is exactly uniform on W.
4. Apply n Hadamards, producing the uniform superposition on W-perp. Measure a vector and enlarge S if it is independent.

At rank r return W=S-perp. The amplification step costs O(2^((r-j)/2)) predicate calls with constant expected repetitions. A Fourier sample increases the rank with probability 1-2^(j-r) >= 1/2. Hence

\[
\mathbb E Q=O\left(\sum_{j=0}^{r-1}2^{(r-j)/2}\right)
=O(2^{r/2}).
\tag{7}
\]

Restricting the preparation to H is what avoids an additional factor r. Capping and independently restarting gives O(2^(r/2) log(1/delta)) predicate calls for error delta.

For explicit coefficients, contraction and rank have reversible polynomial-size implementations. Uniform subspace preparation and its reflection are also polynomial-size circuits. The construction needs polynomial space and does not assume QRAM. A safe full bound is poly(n) 2^(r/2) expected time, including polynomial verification work. The supplied code checks the state transformations and rank predicate; it does not synthesize a fault-tolerant reversible Gaussian-elimination circuit or estimate physical hardware costs.

### 8.1 Random planted tensors satisfy the promise in a specified regime

Fix W of dimension h and draw T uniformly among alternating forms vanishing on W^3. For v in W, an adapted basis puts a zero h-by-h block in its contraction, implying rank at most 2r. For a fixed v outside W, planting constrains no coefficient T(v,w_i,w_j); its contraction is 0 direct-sum A for a uniform alternating (n-1)-square matrix A.

Set d=2h-n-1, assuming d>=0. A fixed d-dimensional kernel imposes d(m-d)+binom(d,2) constraints on an alternating m-square matrix. There are at most 4*2^(d(m-d)) candidate subspaces, so the probability of kernel dimension at least d is at most 4*2^(-binom(d,2)). Union over outside vectors gives

\[
\Pr[\text{(6) fails}]\le
\min\left\{1,4\cdot2^{n-\binom{2h-n-1}{2}}\right\}.
\tag{8}
\]

For fixed epsilon>0 and h >= (1/2+epsilon)n, this is 2^(-Omega(n^2)). These rank-profile ingredients are available in the proof of the existing classical method [6]; (8) explicitly strengthens the sampled-direction guarantee to the global promise used by the quantum procedure.

When h <= n/2, the threshold 2r is at least n and accepts all directions. This construction supplies no information in that regime.

### 8.2 Verification is distinct from the promise

A recovered basis can be checked for dimension and isotropy in polynomial time. This check does not establish the global equality in (6). The theorem assumes (6), or uses the random planted distribution and its probability bound. The small-instance test suite exhaustively checks (6) to validate its fixtures; that enumeration is not part of the claimed algorithm.

### 8.3 A matching membership-oracle bound, with scope stated

For an abstract unknown codimension-r subspace accessed only through membership, the exponent in (7) is optimal. For a hidden a in F_2^r, let

\[
W_a=\{(ta,t,z):t\in\mathbb F_2,\ z\in\mathbb F_2^{n-r-1}\}.
\]

Membership with t=1 is equality testing against a; membership with t=0 is a known condition. A basis reveals a. Unstructured-search lower bounds therefore give Omega(2^(r/2)) quantum and Omega(2^r) classical membership queries. This lower bound does not apply automatically to algorithms inspecting the complete explicit tensor.

## 9. Tensor equivalence

Published quantum algorithms directly address alternating trilinear form equivalence, which asks for A in GL(n,q) with T(Ax,Ay,Az)=T'(x,y,z). Narayanan-Qiao-Tang, Section 6, give a q^(n/3) poly(n,log q) quantum-walk approach; their invariant refinement uses q^(a/3) when the relevant rank stratum has size q^a. The stated analyses assume heuristic polynomial-time algebraic relation tests and use exponential quantum space [5]. They are not general polynomial-time quantum algorithms.

Radical recovery also provides a rigorous reduction: two equal-ambient-dimension forms are equivalent exactly when their radical dimensions agree and their nondegenerate quotient cores are equivalent. An ambient equivalence induces the quotient equivalence; conversely, a quotient equivalence and any isomorphism between radicals lift after choosing complements. This preprocessing does not solve the remaining core equivalence problem.

## 10. Contribution-by-contribution assessment

| Component | Exact relationship to checked prior art | Assessment |
|---|---|---|
| One-query contraction extraction | BV/Fourier extraction; scalar/matrix-vector conversion [2,3] | Established primitive |
| Period span and null-space recovery | Fourier support characterizes linear structures [1] | Established mechanism; equations (2)-(4) give explicit tensor specialization and adaptive guarantee |
| Discover coordinates, then learn a core | Explicit architecture in sparse-function quantum learning [4] | Architecture established; its sparsity-dependent theorem does not supply the present active-dimension bound |
| Learn the cubic core in O(k^2) queries | Degree-three learning in 3k block variables follows from [3] | Established asymptotic ingredient; direct alternating contraction implementation provided |
| Minimum-coordinate reconstruction with matching bounds | Full factorization target, discovered coordinates, lower bounds in Section 6 | No equivalent result found in the primary sources checked; candidate contribution, not certified historical priority |
| Planted rank predicate | Classical rank-profile method [6] | Established tensor distinguisher |
| Adaptive quantum planted-space recovery | Amplitude amplification plus subspace Fourier sampling, with global promise and sum (7) | Concrete derived algorithm; no equivalent tensor-recovery theorem found in sources checked |
| Polynomial-time unrestricted equivalence or maximum-isotropic solver | Not supplied by these results | No such claim |

The comparisons separate correctness, novelty, and significance. The proofs supply correctness under their stated input models and promises. The literature comparison identifies established components and the precise combined statements not located. Significance differs: the first result is a tight oracle characterization; the second provides a search-exponent improvement for a promised explicit-input family. Neither resolves a complexity-class separation.

## 11. Primary sources inspected

1. Hong-Wei Li and Li Yang, *A quantum algorithm to approximate the linear structures of Boolean functions*, Theorems 1-2 and Algorithm 1. https://arxiv.org/pdf/1404.0611
2. Andrew M. Childs, Shih-Han Hung and Tongyang Li, *Quantum Query Complexity with Matrix-Vector Products*, ICALP 2021, Theorem 11 and Section 4.2. https://drops.dagstuhl.de/storage/00lipics/lipics-vol198-icalp2021/LIPIcs.ICALP.2021.55/LIPIcs.ICALP.2021.55.pdf
3. Ashley Montanaro, *The quantum query complexity of learning multilinear polynomials*, Proposition 1, Theorem 2 and Lemma 3. https://arxiv.org/pdf/1105.3310
4. Srinivasan Arunachalam, Sourav Chakraborty, Troy Lee, Manaswi Paraashar and Ronald de Wolf, *Two new results about quantum exact learning*, Lemma 3, Theorem 6 and Section 3.1. https://homepages.cwi.nl/~rdewolf/publ/qc/qexactlearning_arxivv2.pdf
5. Anand Kumar Narayanan, Youming Qiao and Gang Tang, *Algorithms for Matrix Code and Alternating Trilinear Form Equivalences via New Isomorphism Invariants*, Section 6; full manuscript titled *Finding isomorphisms between trilinear forms, slightly faster*. https://csrc.nist.gov/csrc/media/Events/2024/fifth-pqc-standardization-conference/documents/papers/finding-isomorphisms-between-trilinear-forms.pdf
6. Markus Bläser, Michael Gullans, Dominik Hangleiter, Yuxuan Liu and Youming Qiao, *Verifiable quantum advantage based on polynomials with planted structures*, Theorem 67 and Section 5.1. https://arxiv.org/pdf/2609.39918
7. Gilles Brassard, Peter Høyer, Michele Mosca and Alain Tapp, *Quantum Amplitude Amplification and Estimation*. https://arxiv.org/pdf/quant-ph/0005055

The bibliography records inspected sources, not an exhaustive historical search. A search result referring to a putative future tensor-identification manuscript without an accessible original theorem or proof was excluded from substantive novelty judgments.

## 12. Executable verification and observed results

All recorded checks passed. Full inputs, seeds, transformations, measurements and counters are included in the accompanying JSON files; the implementation and runners are complete, unabridged Python source.

### 12.1 Radical, core and constructive isotropic algorithms

The core suite used seed 20261210 and delta=10^(-4). It exercised 16 tensor instances, including zero tensors, nondegenerate cores, unrestricted random tensors and hidden invertible-coordinate cases with (n,k)=(8,3),(8,5),(9,6),(9,7),(10,8).

| Independent check | Observed result |
|---|---:|
| Complete core reconstructions, known-k and no-hint variants | 32 passed |
| All-ambient coefficient comparisons | 1,182 passed |
| Matrix checks against exhaustive span/kernel enumeration | 160 passed |
| Actual integer Walsh primitive calls | 309 passed |
| Determinant-versus-monomial tensor evaluations | 1,257 passed |
| Standalone constructive isotropic outputs | 16 passed |
| Radical-plus-quotient isotropic outputs | 17 passed |

The main reconstruction runs used 1,750 logical quantum queries and 559,776 ordinary function evaluations to emulate the phase states. Those are distinct costs. No scalar-oracle interface calls were used by the quantum recovery routines. Their ordinary evaluations were not omitted from the simulation records. The proof, rather than these finite samples, establishes the success probability and asymptotic bounds. The conservative no-hint confidence schedule can use more queries than direct coefficient reading on tiny instances; no finite-size performance superiority is inferred from these tests.

### 12.2 Planted rank-gap recovery

The second suite used exact-gap tensors constructed from finite-field multiplication pencils and then transformed by invertible hidden coordinate changes. It independently recomputed all 2,336 direction contractions and their ranks using dense binary arithmetic.

| n | Hidden h | Codimension r | Maximum rank inside W | Minimum rank outside W | Exact hidden-space recovery |
|---:|---:|---:|---:|---:|---:|
| 5 | 4 | 1 | 2 | 4 | 12/12 |
| 8 | 6 | 2 | 4 | 6 | 12/12 |
| 11 | 8 | 3 | 6 | 8 | 12/12 |

The accepted Grover state and its Hadamard transform agreed with the uniform states on W and W-perp, respectively, to maximum amplitude discrepancy 1.11 x 10^(-16). The suite also compared measured acceptance probabilities with the analytic Grover expression. All 36 measured recoveries returned the exact hidden space.

A deliberately invalid rank-gap instance exhausted its budget: a nonzero three-coordinate volume form in ambient dimension four has three-dimensional isotropic spaces, but every contraction has rank at most two. The threshold therefore accepts the whole ambient space and Fourier sampling returns only zero. This confirms that existence of a large isotropic space alone does not supply the promised classifier.

The five-dimensional maximal-but-not-maximum example in Section 7 was also checked, including every outside extension of the smaller space.

These are classical state-vector correctness experiments. They neither execute on quantum hardware nor synthesize a physical reversible rank circuit. The exact-gap fixtures do not sample the random planted distribution, and therefore do not empirically establish equation (8). No formal proof assistant verification is claimed.

## 13. Extension of the reconstruction argument to fixed finite fields

The executable implementation is binary. The radical and minimum-coordinate reconstruction argument extends mathematically to any fixed finite field F_q with coherent field-value evaluation. Replace binary Hadamards by the Fourier transform of the additive group of F_q, using the nondegenerate trace pairing. One query still recovers an entire F_q-linear contraction [2,3]. For v outside the radical, its nonzero alternating contraction has even rank rho>=2, and

\[
\Pr_{x,y}[T(v,x,y)\ne0]
=(1-q^{-\rho})(1-q^{-1})
\ge(1-q^{-2})(1-q^{-1})\ge3/8.
\]

The same cumulative rank-growth argument therefore applies unchanged. Quotient coordinates, pivot inclusion and pair-contraction core learning use field arithmetic. The input count is at least [n choose k]_q q^(binom(k,3)-1), up to a constant factor: the fraction of degenerate cores is at most (q^k-1)q^(-binom(k-1,2)). A classical query returns log_2(q) bits, while the effective quantum oracle has 3k field coordinates; the respective information bounds again give Theta(nk+k^3) and Theta(k^2) field-value queries for n>=k>=6 and constant error. Circuit bit costs must also account for field arithmetic and Fourier transforms. This extension was derived algebraically; it was not included in the binary test suite.
