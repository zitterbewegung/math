# Deterministic recovery of the hidden rank-four private space

## Result and scope

From the cubic polarization of a binary IQP phase, the contraction-cover algorithm recovers the entire private space under arbitrary invertible binary changes of variables on the hidden nonsingular two-pencil family. It requires neither the number of controls nor a private basis. The deterministic discovery bound with ordinary elimination is $O(n^4\log^7(2n))$ binary field operations from the explicit tensor. There is also a one-sided randomized discovery algorithm costing $O(n^3\log(n/\delta))$. Both results hold for local private dimensions at least six. At dimension four the space can be intrinsically ambiguous. These are mathematical proofs and executable finite checks. The proofs have not been formalized in a proof assistant.

A separate deterministic checker starts from any candidate basis for the private space, identifies the groups needed to check it, and certifies the canonical low-rank span on acceptance. For control codimension $r$ its conservative bound is $O((r+1)^3n^3)$. The signed Fourier compiler has an additional $O(n(r+1)^6)$ indexed-coefficient bound when its final groups have bounded size. Thus private-space verification and signed preparation are near cubic for polylogarithmic $r$ and bounded final groups. Unrestricted deterministic near-cubic discovery and verification remain open. For the accepted bounded-group family, the combined algorithm is polynomial even when $r$ grows linearly, including signed amplitude evaluation and exact sampling. The cubic geometry by itself guarantees neither acceptance by the signed compiler nor efficient simulation of arbitrary IQP circuits.

## Input model and canonical target

Let $V=C\oplus W$ over $\mathbb F_2$, $W=\bigoplus_e W_e$, with an unknown splitting. The input is the explicit alternating trilinear polarization $T$ or the squarefree Boolean ANF from which it is obtained. Assume

$$T=T_C+\sum_e(\alpha_e\wedge\omega_{e1}+\beta_e\wedge\omega_{e2}).$$

Here $T_C$ is any control-only alternating trilinear form. The covectors $\alpha_e,\beta_e$ form an independent pair on $C$ for each block, and collectively span $C^*$. Each local dimension $d_e$ is even and at least six. All three nonzero binary combinations of the two alternating forms on $W_e$ are nonsingular. The extension by zero specifies the values on complementary summands. The discovery input can consist entirely of cubic data. Lower-degree terms enter only in constructing and verifying a simulator.

Write $T_v=T(v,-,-)$ and $R_4=\operatorname{span}\{v:\operatorname{rank}T_v\le4\}$. For a local private vector the contraction is a sum of two decomposable two-forms. An outsider activates a nonzero pencil member on some $W_e$, so its contraction has rank at least six. Therefore $R_4=W$. The definition concerns a **span**. A sum of private vectors from different blocks can have rank above four.

## A deterministic cover made from ordinary kernels

For a five-dimensional binary subspace $F$, set

$$ U(F)=\sum_{0\ne x\in F}\ker T_x. $$

**Containment for every tensor.** A contraction of rank at most four has nontrivial kernel on any five-plane. Therefore some nonzero $x\in F$ satisfies $T_w x=0$, or equivalently $w\in\ker T_x$. Taking spans proves $R_4\subseteq U(F)$. This uses only rank-nullity and alternation. An intersection of these upper bounds can never lose a vector of $R_4$.

**How a plane removes controls.** Fix $e$. Let $s_e(x)$ be the two local control coordinates and $p_e(x)$ the local private projection. Suppose $s_e(F)=0$ and $p_e|_F$ is injective. For every nonzero $x\in F$ and every $v$ with $s_e(v)\ne0$, testing $T(x,v,-)$ on $W_e$ gives the covector $\omega_e(s_e(v))(p_e(x),-)$. It is nonzero by nonsingularity. Thus $U(F)\subseteq\ker s_e$. One such five-plane for every block implies the intersection of all computed bounds equals $W$.

**Explicit construction.** Fix any five independent coordinate covectors on $W_e$, extended by zero. Together with its two control covectors they define a surjection $V\to\mathbb F_2^7$. Any seven-plane mapping onto that quotient contains a five-plane annihilated by the two controls and projecting injectively into $W_e$. All 2,667 five-planes of a seven-plane can be enumerated without knowing the map. The following deterministic family hits every such rank-seven quotient.

1. Take the smallest power $Q=2^m>127(n-1)$. Identify the coordinate vector of any binary linear functional with a polynomial of degree less than $n$ by its coefficients.
2. For each $a\in\mathbb F_Q$, expand the vector $(1,a,\ldots,a^{n-1})$ in a binary basis of the extension field. This gives $m$ binary vectors of length $n$. Output the span of each independent selection of seven.
3. For seven independent binary functionals, their 127 nonempty linear combinations give nonzero polynomials with at most $127(n-1)$ roots in total. At some $a$ the seven evaluations are binary-linearly independent. Consequently seven of the $m$ binary vectors give an invertible restriction and prove the hitting guarantee.

Only $O(n\log^7(2n))$ seven-planes are needed. For each there are at most 127 contraction kernels, a constant number of subspace sums and intersections, and $O(n^3)$ field operations by ordinary elimination. The implementation caches common partial sums of the 31 kernels in neighboring five-planes. It tries two fixed, deterministic seven-planes first. The universal family supplies the worst-case guarantee, including adversarial coordinate systems. Generating the binary extension by scanning monic polynomials and testing irreducibility takes $O(n\,\mathrm{polylog}(n))$ bit operations for these degrees.

**Stopping early.** On the promise, any $U\supseteq W$ with $T|_{U^3}=0$ equals $W$. Otherwise $v\in U$ activates a nonsingular restriction on $W_e\subseteq U$. The implementation uses this test early and on a logarithmic schedule thereafter, with a final check upon exhausting the cover. Directly testing the private cube costs at most $O(n^4)$ field operations, which fits the discovery bound. For off-promise use, the public signed and certified APIs run the independent checker before acceptance. A caller can impose a finite list of probe groups to obtain bounded failure on arbitrary phases.

Using fast linear algebra gives a theoretical improvement. Batch $n$ probe vectors and view the polar tensor as an $n^2$ by $n$ matrix. The contractions in a batch cost at most $n$ square matrix multiplications. Each contraction kernel and each subspace operation then takes $O(n^{\omega+\epsilon})$ field operations for any fixed $\epsilon>0$. A full tensor restriction similarly uses $O(n)$ square products in each of three modes. This gives a deterministic discovery bound $\widetilde O(n^{1+\omega+\epsilon})$ with batching. The shipped Python uses the ordinary elimination bound. Here $\omega$ is the matrix multiplication exponent.

**Fixed higher local control rank.** With $s$ independent local covectors and a nonsingular $s$-dimensional binary pencil, local private contractions have rank at most $2s$. The same proof uses a $(2s+1)$-plane in a $(3s+1)$-plane, provided $d_e>2s$. In the evaluation family replace 127 by $2^{3s+1}-1$. For fixed $s$ the deterministic discovery cost is $O_s(n^4\log^{3s+1}(2n))$. Only $s=2$ is implemented and benchmarked. Recognizing the geometry for higher $s$ does not establish the signed simulator guarantee.

## A smaller randomized schedule and a limit on fixed probes

Seven independent uniform ambient vectors give a linear map $h:\mathbb F_2^7\to V$. Conditional on their two local control labels for a fixed block, select any coefficient five-plane inside $\ker(s_e h)$. Its five private projections on a basis are independent uniform vectors of $W_e$, because the probes' private components are independent of their controls and the five coefficient vectors are independent. They are linearly independent with probability
$$p_d=\prod_{i=0}^4(1-2^{i-d}),\qquad d=\dim W_e.$$
On this event the image five-plane removes the block's two controls. If the seven ambient probes are dependent, the algorithm completes their span to seven dimensions, retaining that five-plane. With $G$ independent groups and a lower bound $d_0$ on local dimension, the probability of an oversized answer is at most $\lfloor n/d_0\rfloor(1-p_{d_0})^G$. Control underestimation is possible only through an oversized private answer. All low-rank directions are retained on every trial.

This fixed-confidence version performs no intermediate private-cube checks. Its $O(n^3\log(n/\delta))$ discovery bound counts scalar operations and excludes subsequent verification. At $n=172$, $d_0=8$, three groups give failure at most $0.0332$; the corresponding sufficient count for $d_0=6$ and target $0.1$ is seven. The 172-qubit timing below used the deterministic algorithm. The probability applies to fresh uniform independent draws and does not assign a success probability to the deterministic prefix.

**Why an oblivious short list can fail.** Take a three-control family with many blocks controlled by $(c_1,c_2)$ and one dimension-eight block controlled by $(c_2,c_3)$, with $T_C=0$. The outsider $c=e_3$ has contraction rank eight. Under a change of basis, any fixed probe pool of span dimension at most $n-8$ can be placed in $\ker T_c$. Then $c$ belongs to every probe kernel and to every upper bound obtained by these sums and intersections. This is a linear lower bound on the probe span of an oblivious universal scheme of this type. It is not a time lower bound for adaptive methods or algorithms reading other tensor data.

## Independent algebraic recovery and identifiability

The diagonal derivations $\mathfrak g$ of $T$ are found by linear equations in $n^2$ unknowns. With $\mathfrak g'=[\mathfrak g,\mathfrak g]$ and $\mathfrak g''=[\mathfrak g',\mathfrak g']$, a second, probe-free identity is
$$ W=[\mathfrak g,\mathfrak g'']V. $$
Derivations preserve $W$ and preserve the dual two-dimensional local control planes on the quotient. On each such plane, first commutators are traceless and their commutators are scalar in characteristic two. Thus the final bracket has image in $W$. In the other direction, block projections belong to the first derived algebra using the hyperbolic form of an alternating pair. Shears from the controls to a selected private direction survive all three brackets and span each $W_e$. Full details and a separate Cayley-Hamilton identity are in DERIVATION_IDENTITY.md.

A third algorithm takes $J(A)V$, where $A$ is the associative algebra generated by the derivations. This contains $W$ and reduces each surviving local control plane to a line or zero. Removing the radical of the restricted trilinear form and applying the construction once more recovers $W$ after lifting. The characteristic-two radical routine and full proof are in DERIVATION_RADICAL.md. Both algebraic algorithms have conservative $O(n^8)$ field bounds. They provide independent checks and handle arbitrary pure-control cubics. In a 19-variable example a single radical round returned dimension 18 and the second returned the correct 16. A 29-variable example exercised an inactive eight-dimensional block and the quotient lift.

The threshold $d_e\ge6$ is sharp for uniform identification of the originally planted space from $T$. On $\mathbb F_4^3$ viewed as a six-dimensional binary vector space, take the binary trace of the determinant form. Any $\mathbb F_4$-hyperplane is a binary four-dimensional private space; choose a field-line complement as the two controls. Every nonzero control induces a nonsingular binary local alternating form on that hyperplane, and all-private and two-control triples vanish. There are $(4^3-1)/(4-1)=21$ such hyperplanes. All 63 nonzero contractions have rank four. Draisma and Shaw studied this exact tensor and its spread. The ambiguity for the private-space promise is a direct application of their construction.

## Verification, signed simulation and benchmarking

Verification first certifies private-cube vanishing in systematic coordinates. It can discover the detection groups from $W$ using the kernels of single and paired controls and their simultaneous orthogonals. Groups with identical control kernels may merge. It checks the contraction rank of each adapted private basis vector and proves that every control outsider has a restriction of rank at least six. This checker requires no affine reference. GEOMETRIC_VERIFIER.md gives its proof, including a faster check with the groups already supplied.

The signed compiler uses exact first and second Boolean differences in the same chart, verifies all cross-group polar entries, and computes the four local quadratic Fourier duals with their control-dependent Gauss signs. It tests whether the final interpolated phase in the controls has degree at most two. Singular affine fibres, mixed quadratic terms across groups, and higher residual degree can lead to rejection even when discovery is correct. The unchanged prior sampler evaluates the verified conditional quadratic. PHASE_CHART.md gives the coefficient identities and cost model. No common Lagrangian for the full collection of affine polars is required.

The timing table below compares the previous kernel-consensus compiler with the new deterministic cover and signed chart compiler on the same scrambled phase object per trial. Cold time starts with the squarefree ANF and ends with a ready plan. Input generation, module imports and independent output checks are outside both timers. There is one scrambled path fixture per size, generated with seed 77. Only the largest size was repeated three times. Timings are elapsed Python wall time on a shared host.

| Qubits | Controls | Previous cold (s) | Deterministic cold (s) |
|---:|---:|---:|---:|
| 10 | 2 | 0.0120 | 0.0211 |
| 19 | 3 | 0.0570 | 0.0249 |
| 37 | 5 | 0.2600 | 0.1110 |
| 82 | 10 | 1.9774 | 1.3510 |
| 118 | 14 | 3.0015 | 1.4524 |
| 172 | 20 | 9.7252 | 5.5619 |

The 172-qubit row gives medians. The previous cold range was 9.30–10.10 s; the deterministic cold range was 5.05–7.59 s. The ratio of medians was 1.75. The ANF had 414,629 terms, and all 152 private dimensions were recovered. Trial one generated 1,000 exact samples in 3.161 s after preparation. In that paired trial, ANF loading took 0.719 s, tensor-only discovery 1.313 s, and geometric verification plus signed preparation 3.521 s. The comparison changed both discovery and signed preparation. At 10 qubits the previous compiler was faster. These data measure this family and implementation and do not establish superiority over external simulators.

Reproducible evidence includes the following independent checks. Counts across runs cover overlapping fixtures and should not be added as counts of distinct circuits.

- Six recoveries with the deterministic algebraic cover forced, each compared against an exhaustive rank span. All 255 rank-seven quotient kernels at ambient dimension eight were covered. An adversarial prefix left a control direction alive and the explicit continuation recovered the right space.
- The independent geometry checker compared 12,800 contraction ranks on 20 scrambled tensors and rejected 63 deliberately invalid or degenerate candidates.
- The signed compiler matched 10,240 amplitudes from complete 10-qubit Walsh spectra. Both Gauss signs occurred. It matched another 320 amplitudes against independent local Walsh and quadratic summation, including 64 at 172 qubits. Larger checks use planted-coordinate references, never supplied to discovery.
- The complete comparison checked 1,344 output amplitudes for each of the two compilers. Another 128 signed checks used arbitrary and repeated local control planes. The algebraic decoders were separately exercised on small tensors, including repeated-root pencils.

## Prior art and significance

**Rank preservation and hitting sets.** Forbes and Guruswami, *Dimension Expanders via Rank Condensers*, §2.4, treats families of maps preserving the rank of an unknown subspace. Guo, Raj, Shangguan and Zhang, *Explicit Rank Extractors and Subspace Designs via Function Fields*, Theorem 6.6, gives affine blocking from sufficiently small bias, including binary fields. Our selection of seven vectors hitting a rank-seven quotient serves this established purpose. The additional step here uses a five-plane to retain the entire low-rank span while killing the two controls of a block. The inspected results do not identify that space from a cubic tensor or give the end-to-end compiler. [Forbes and Guruswami](https://www.ias.edu/sites/default/files/math/csdm/14-15/ForbesGur.pdf) · [Guo et al.](https://zeyuguo.bitbucket.io/papers/rank_extractor.pdf)

**Tensor derivations, radicals and alternating pencils.** Brooksbank, Maglione and Wilson's *Tensor Isomorphism by Conjugacy of Lie Algebras*, Algorithm 1, computes derivations of two tensors to seek an isomorphism. Maglione's *Efficient characteristic refinements for finite groups*, §4, explicitly takes the Jacobson radical of the associative envelope of derivations of biadditive maps. Friedl and Rónyai's Theorem 5.7 supplies polynomial-time finite-field radical computation. Brooksbank, Maglione and Wilson's *A fast isomorphism test for groups of genus 2*, Lemma 3.8 and §3.4, treat structure of given alternating pairs. These tools are established. The exact image identity and the guarantee of recovery in two radical rounds from a single hidden-pencil tensor were not found in these sources. Identifying the local shears, detecting the two-dimensional quotient actions, and lifting the inactive blocks provide the additional steps. [Tensor isomorphism](https://arxiv.org/abs/2005.04046) · [Characteristic refinements](https://joshmaglione.com/papers/EfficientFilters.pdf) · [Radical computation](https://www.cs.uoregon.edu/Reports/TR-1985-003.pdf) · [Alternating pairs](https://arxiv.org/abs/1508.03033)

**Singular-line geometry.** Draisma and Shaw's *Singular lines of trilinear forms*, Theorem 1.1, guarantees a singular line under its dimension and field assumptions. Their *Some noteworthy alternating trilinear forms*, §3, equation (14) and Theorem 7, provides the trace tensor underlying the dimension-four obstruction. We credit the construction and its rank geometry to them. The 21 possible private spaces are the field hyperplanes, a short specialization to this identifiability question. [Existence theorem](https://arxiv.org/abs/0909.5676) · [Trace tensor](https://arxiv.org/abs/1102.4768)

**Fourier and empirical claims.** The signed quadratic-fibre dual and the conditional sampler were already in this project's baseline. This work contributes the use of graph coordinates for verified preparation and the sharper bounds and measurements for that stage. No claim of inventing the quadratic Gauss transform is needed. A previous theorem that reconstructs this canonical span from one tensor with the same promise and comparable complexity would change the novelty assessment. The search did not locate such a theorem. Correctness here rests on the proofs and finite checks, independently of that literature judgment.
