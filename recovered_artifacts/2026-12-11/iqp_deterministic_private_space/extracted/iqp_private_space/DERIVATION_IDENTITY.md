# Deterministic extraction using tensor derivations

Let V be an n-dimensional binary vector space. The input consists of the coefficients of an alternating trilinear form T. Assume a hidden decomposition V=C⊕W and W=⊕W_e with

    T = T_C + sum_e (α_e ∧ ω_e + β_e ∧ η_e).

Here each pair (α_e,β_e) is independent in C*, all the covectors together span C*, and the three nonzero binary combinations of ω_e and η_e are nonsingular alternating forms on W_e. Each d_e=dim W_e is at least six. Each term is extended by zero on the complementary summands. These promises allow repeated control planes, arbitrary GL(V) coordinate mixing, nonsimple local pencils, and an arbitrary alternating form T_C. The input does not contain the decomposition, control count or block sizes.

## The Lie bracket algorithm

Calculate the derivation space g consisting of all D with T(Dx,y,z)+T(x,Dy,z)+T(x,y,Dz)=0. This uses one linear equation in n² variables per distinct basis triple. The repeated-index equations cancel by alternation. For subspaces of endomorphisms use [A,B] for the linear span of all XY+YX. Put g₁=[g,g] and g₂=[g₁,g₁]. Then

    W = span { (XY+YX)v : X in g, Y in g₂, v in V }.

Bilinearity allows scanning basis pairs at each of the three steps. The output is a canonical subspace. Different ordered bases can represent it.

**The quotient action.** Let c be the control part of Dz. Take z in W_f and x,y in W_e for e≠f. The derivation identity gives α_e(c)ω_e(x,y)+β_e(c)η_e(x,y)=0, forcing both coefficients to vanish. For x,y,z in W_e the same identity gives ℓ∧ω_e+m∧η_e=0 with ℓ=α_e∘D and m=β_e∘D restricted to W_e. If either covector is nonzero, their common kernel H has dimension at least d_e−2. On evaluating at x,y in H and z outside H one obtains that H is totally isotropic for a nonzero pencil member, which is impossible because d_e−2>d_e/2. Since the controls span C*, D preserves W. Write D̄ for the induced map on V/W. Taking a control c killed by both α_e and β_e and x,y in W_e now shows that both α_e(D̄c) and β_e(D̄c) vanish. Therefore D̄* preserves L_e=span(α_e,β_e). The restrictions to these two-dimensional spaces detect the whole quotient action.

Every matrix commutator has trace zero. The commutator of two traceless 2×2 matrices in characteristic two is scalar. This follows by writing each matrix with equal diagonal entries. It follows that g₂ acts by scalars on each L_e, so [g,g₂] has image in W.

**Block projections.** Write A=ω_e⁻¹η_e in the convention η_e(u,v)=ω_e(Au,v). Then A is self-adjoint relative to ω_e and both A and A+I are invertible. Each cyclic subspace for A is totally isotropic. Indeed ω_e(u,A^j u) vanishes for even j by alternation of ω_e and for odd j by alternation of η_e, moving identical powers to both arguments.

Here is an elementary simultaneous hyperbolic splitting. On the remaining A-module take a vector u whose order polynomial m is the minimal polynomial of A, as supplied by rational canonical form. Let R=F₂[t]/m and let λ(f) be the coefficient of degree deg(m)−1 in its reduced representative. The pairing λ(fg) on R is nonsingular since a nonzero input of degree j pairs nontrivially with t^(deg(m)−1−j). Nonsingularity of ω_e gives a v with ω_e(f(A)u,v)=λ(f). The cyclic spaces of u and v are copies of R, paired by λ(fg). They are totally isotropic, intersect trivially and their direct sum is nondegenerate. Its orthogonal complement is A-stable. Iteration decomposes W_e into summands R⊕R. In each summand A multiplies both components by t, and ω_e pairs the two components by λ. The maps (a,b)↦(b,0) and (a,b)↦(0,a) are self-adjoint for ω_e and commute with A, so they preserve both pencil forms infinitesimally. Extended by zero, they are derivations of T. Their bracket is the identity on the summand. Adding these brackets gives the projection E_e onto W_e in g₁.

**Shears.** For each u in W_e let S_u kill W and send c in C to α_e(c)u+β_e(c)Au. For two control arguments and one private argument the derivation identity holds by η_e(u,−)=ω_e(Au,−). All remaining cases vanish by the form of T. Thus S_u is a derivation with [E_e,S_u]=S_u. Taking that bracket successively places S_u in g₁, then g₂, then [g,g₂]. Their images span W_e since independent α_e,β_e allow a c with (α_e(c),β_e(c))=(1,0). The inclusion in the other direction follows.

**Cost.** With ordinary binary arithmetic, streaming cubic equations and reducing n²-dimensional rows costs O(n⁷) bit operations. Each of the first two passes has O(n⁴) candidate matrices, O(n³) bit operations per ordinary product, and O(n⁴) bit operations for incremental elimination of a length-n² candidate. The final pass reduces at most O(n⁵) length-n vectors. O(n⁸) bit operations and O(n⁴) bits of working memory suffice including a constant number of matrix-space bases. These are conservative upper bounds. Timings use packed Python integers. This decoder does not give a near-cubic worst-case bound.

## An independent binary matrix identity

An alternative complete extractor spans images of F(D,B)=[D²+D,[D²,B]] with D,B in g. For every binary 2×2 matrix D, Cayley–Hamilton makes either D² or D²+D scalar according as its trace is zero or one. Thus F vanishes on each control plane. Use the block-supported D equal to A on W_e and zero elsewhere. It is a derivation because it is self-adjoint for both alternating forms. Taking B=S_u makes F(D,B)=A³(A+I)S_u as a map into W_e. Its images span W_e by invertibility.

The formula is linear in B. As a function of the binary basis coefficients of D its degree is at most four. Evaluating on all basis sums with at most four nonzero coefficients suffices. Indeed each multilinear coefficient is the binary sum of evaluations at the subsets of its support. Every other evaluation is a sum of these coefficients. This argument gives equality of the spanned column images. Small-support prefixes yield sound partial spaces on the promise. This implementation is an alternative derivation and is slower than the Lie bracket algorithm.

Both extractors concern the cubic tensor alone. An independent certificate check remains necessary for off-promise recognition and for the lower-degree and Fourier phase conditions needed by the simulator.

## The six-dimensional identifiability obstruction

The lower bound d_e≥6 is sharp for unique recovery uniformly over even-dimensional binary two-control modules. To see the obstruction at d=4, regard V=F₄³ as a six-dimensional binary space and let T(x,y,z) be the absolute trace of the determinant over F₄ with these columns. Every two-dimensional F₄-subspace W has a complementary F₄-line C. The form vanishes on three vectors of W and on two vectors of C. For any nonzero c in C and u in W the map w↦det(c,u,w) on W is onto F₄ when u is nonzero. Composing with the nonzero binary trace proves that T(c,−,−)|W is nonsingular. Thus all three nonzero binary controls give nonsingular private slices. There are (4³−1)/(4−1)=21 different choices of the private plane for this identical input. Every nonzero contraction has a two-dimensional binary kernel, the multiples of its vector by F₄, hence rank four. No function of T alone can identify which of the 21 spaces was designated at generation. The accompanying check verifies all 63 ranks and all 21 witnesses.

## Prior-art comparison

Brooksbank, Maglione and Wilson compute tensor derivation algebras by linear equations in Algorithm 1 of *Tensor isomorphism by conjugacy of Lie algebras*. Their inputs are two tensors and their output is a simultaneous change of coordinates. Computing infinitesimal symmetries is an established technique. Their algorithm does not supply the one-tensor identity W=[g,g₂]V proved above. [Author manuscript, Algorithm 1](https://joshmaglione.com/papers/DerDensor.pdf)

The alternating-pair module decomposition used for the block projections is classical. Waterhouse describes both the paired cyclic summands and the special case of alternating pairs at p. 281, following Corollary 7 of *Pairs of symmetric bilinear forms in characteristic 2*. The proof above gives the specialization needed here. [Primary source](https://msp.org/pjm/1977/69-1/pjm-v69-n1-p21-s.pdf)

The six-dimensional obstruction uses the trace construction in equation (14) of Draisma and Shaw's *Some noteworthy alternating trilinear forms*. Their Theorem 7 gives its singular-line spread in even characteristic. The binary tensor and contraction geometry are established. The ambiguity of a private space in this model follows directly by examining its F₄-hyperplanes. [Primary source, §3 and Theorem 7](https://arxiv.org/pdf/1102.4768)
