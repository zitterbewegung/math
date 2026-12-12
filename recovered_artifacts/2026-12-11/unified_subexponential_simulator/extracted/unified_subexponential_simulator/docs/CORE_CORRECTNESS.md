# Correctness of the unified exact simulator

This document states the implemented semantic contract and explains why its
individual transformations compose. It is a mathematical argument accompanied
by finite implementation checks. It is not a Lean proof, an exhaustive proof
about Python execution, or a claim of independent verification of every theorem
in the historical project.

## 1. Scope and statement

The input is a computational-basis state and a finite gate list on `n` qubits.
Supported operations are `H`, `X`, `Y`, `Z`, `S`, `SDG`, `T`, `TDG`, `CNOT`,
`CZ`, `CCZ`, `CCX`, `SWAP`, and `MCZ`; the frontend accepts documented aliases.
Qubit `q` is bit `q` of an integer input or output. Gates act in list order.
The present API models ideal unitary circuits, followed by terminal queries.
It does not implement arbitrary-angle gates, noise, reset, or intermediate
measurements with feed-forward.

**Claim.** When the public simulator returns successfully, its amplitude is
the exact matrix element of the specified gate circuit on the specified basis
input. Its event probabilities and products of Pauli-Z expectations are exact.
Its sampler draws from the exact terminal computational-basis distribution,
assuming the random-bit generator supplies independent unbiased bits.

The claim uses the local identities below and the mathematical validity of the
retained verified algebraic certificates. A configured resource refusal is an
exception, not an approximate answer. The algorithm has exponential worst-case
cost. No unrestricted polynomial or subexponential simulation theorem follows.

## 2. One representation and its invariant

Let `omega = exp(i*pi/4)`. The compiler maintains path variables
`x in F2^p`, a weighted multilinear Boolean polynomial `P(x)` modulo eight,
affine output bits `w_q(x)`, and an integer normalization exponent `h`.
The state represented by these data is

\[
|\psi\rangle=2^{-h/2}\sum_{x\in\mathbb F_2^p}
 \omega^{P(x)}|w_0(x),\ldots,w_{n-1}(x)\rangle.
\]

Several assignments may have the same output string; their signed or complex
amplitudes add coherently. Path variables are not sampled as probabilities.
Initially there are no path variables, `P=0`, `h=0`, and the wire values equal
the supplied basis input.

The Boolean variables satisfy `x_i^2=x_i`. Integer coefficients of `P` are
reduced modulo eight. For an affine parity, the compiler uses the identity

\[
 x_1\oplus\cdots\oplus x_k
 =\sum_{\varnothing\ne S\subseteq[k]}(-2)^{|S|-1}\prod_{i\in S}x_i.
\]

Modulo eight, terms of degree greater than three vanish in this particular
parity expansion. This does not assert that every compiled phase has degree
at most three: an arbitrary-arity `MCZ` and other substitutions may produce
higher-degree phases.

All amplitude numerators are represented in
`Z[omega] = Z[w]/(w^4+1)` as four integers. Ring reduction is exact; floating
point conversion is a diagnostic or presentation operation only.

## 3. Gate-by-gate preservation

- `X`, `CNOT`, and `SWAP` update affine wire values by a complement, xor, or
  permutation. They introduce no amplitude factor.
- `Z`, `S`, and `T`, and their inverses, add respectively `4*w_q`, `2*w_q`,
  `w_q`, or the corresponding negative coefficient to `P`.
- `CZ`, `CCZ`, and `MCZ` add four times the Boolean product of their control
  values. Boolean ANF multiplication and cancellation preserve that function.
- `Y|b> = i*(-1)^b |b xor 1>` adds a constant phase two and phase `4*b`, then
  complements the wire. This retains the global factor `i`.
- A Hadamard introduces a new output bit `z`, adds phase `4*w_q*z`, replaces
  the wire by `z`, and increments `h`. This is exactly
  `H|b> = 2^(-1/2) sum_z (-1)^(b*z)|z>`.
- `CCX` introduces a new target value `z` and a multiplier `t`. It imposes
  `z xor old_target xor control_1*control_2 = 0` by adding four times `t`
  times that Boolean expression and incrementing `h` by two. The identity
  `delta(e=0) = (1/2) sum_t (-1)^(t*e)` supplies the normalization.

These identities prove the path-sum invariant by induction over uncompressed
gates. Section 7 proves the contract needed for compressed windows.

## 4. Affine endpoint constraints

For a requested complete output `y`, the amplitude sum is restricted by
`w_q(x)=y_q`. Binary Gaussian elimination either proves the system
inconsistent, yielding zero, or writes every solution uniquely as
`x=x0+K*z` with independent free coordinates `z`.

Substituting this affine parameterization into `P` is a bijective change of
summation domain. It introduces no extra normalization or multiplicity.
Unused free variables remain part of the summation count and contribute a
factor of two each. The `constrain` routine retains affine constants and
performs substitutions in the weighted Boolean ring.

## 5. Exact common contraction rules

The engine evaluates the single object

\[
 Z(P)=\sum_{x\in\mathbb F_2^p}\omega^{P(x)}.
\]

Constants multiply the result by a power of `omega`; unused variables multiply
it by two. Polynomials on disjoint variable components factor, so each
component is recursively contracted by the same engine. Residual cache keys
contain the complete compacted nonconstant phase; unused variables and global
phase are handled outside that key.

An isolated linear variable contributes `1+omega^a`. For a variable occurring
only in a linear term and coefficient-four quadratic edges, write
`P = R + a*x + 4*x*L`, where `L` is the parity of its neighbors. The identities
used are

\[
\begin{aligned}
\sum_x(-1)^{xL}&=2[L=0],\\
\sum_x(-1)^{x(1+L)}&=2[L=1],\\
\sum_x\omega^{2x+4xL}&=(1+i)\omega^{-2L},\\
\sum_x\omega^{6x+4xL}&=(1-i)\omega^{2L}.
\end{aligned}
\]

The first two introduce an affine constraint and substitute one pivot
variable. The last two add an exact weighted parity phase. Thus all four
rules return to the same residual representation.

If no selected simplification succeeds, exhaustive branching uses
`Z(P)=Z(P|x=0)+Z(P|x=1)`. Each branch has fewer variables. Branch heuristics
affect cost only. They do not change this identity or certify an optimal
backdoor, width, or variable order.

### 5.1 Cubic radical pinning

For a real phase `P=4*f`, with Boolean degree at most three, let `T_f` be its
cubic polarization. Its radical is
`R={u : T_f(u,v,w)=0 for every v,w}`. For `u in R`, the derivative
`D_u f(x)=f(x+u)+f(x)` is affine in `x`.

Choose an isotropic subspace `U` of `R` for the constant second-derivative
pairing, and a complement `W`. If `u_1,...,u_k` is a basis of `U`, then

\[
\sum_{t\in\mathbb F_2^k}(-1)^{f(w+\sum_i t_i u_i)}
 =2^k(-1)^{f(w)}\prod_i[D_{u_i}f(w)=0].
\]

The right-hand conditions are affine equations on `W`. If inconsistent the
answer is zero. Otherwise their parameterization produces one smaller phase
sum with integer coefficient `2^k`. The implementation retains all lower
degree terms while deriving and solving these equations.

### 5.2 Low-rank quadratic cross cuts

Suppose cubic connected components give a partition with only quadratic terms
crossing it:
`f(x,y)=f_L(x)+f_R(y)+sum_j y_j*l_j(x)`. Choose a basis `b_1,...,b_r` of the
row space spanned by the crossing linear forms. Conditioning on
`s_i=b_i*x` makes the cross term linear in `y`. Therefore

\[
 \operatorname{gap}(f)=\sum_{s\in\mathbb F_2^r}
 \operatorname{gap}(f_L|Bx=s)\,
 \operatorname{gap}(f_R+\ell_s).
\]

Each restricted left phase and shifted right phase is a smaller input to the
same engine. `StructuralRules` produces these sum-of-product expressions;
it does not invoke a retained whole-simulator evaluator. The engine validates
the shape, variable bounds, and strict size reduction of every child.

The current partition is a balanced heuristic over cubic components. The rank
of the chosen cross matrix is computed exactly, and the rule only proceeds
within its configured rank cap. This is not an optimal-cut discovery theorem.

## 6. Exact event probabilities and observables

Let `E` be a terminal computational-basis event. Squaring the path sum gives

\[
\Pr(E)=2^{-h}\sum_{x,x'}\omega^{P(x)-P(x')}
 [w(x)=w(x')][w(x)\in E].
\]

The endpoint equality is imposed on every output wire, including unobserved
wires. The additional event constraints may be imposed on the ket alone
because the bra is already equal to it. Affine endpoint elimination then
reduces this doubled expression to the same contraction engine.

For a product of Pauli-Z operators, multiply each term by
`(-1)^(xor of the selected output bits)`. The implementation adds this as a
coefficient-four affine phase before contraction.

A real cyclotomic numerator `(a,b,c,d)` must satisfy `c=0` and `d=-b`; its
value is `a+b*sqrt(2)`. Division by `2^h` gives an exact element of
`Q(sqrt(2))`. The implementation checks exact reality and probability bounds.
These checks are useful invariants, not substitutes for the derivation.

## 7. Verified algebraic certificates and coherent windows

The retained recognizer takes only an explicit cubic Boolean phase and its
dimension. It discovers candidate private coordinates; no control dimension,
hidden basis, matrix pencil, or inverse is supplied by the caller. Acceptance
requires the complete transformed phase and relevant algebraic identities to
pass the retained checks. Discovery is incomplete and explicitly bounded.

In discovered coordinates the accepted form has private pairs `a,b`, controls
`c`, an everywhere-invertible Boolean matrix pencil `M(c)`, and a phase affine
in `a`. Summing the `a` coordinates enforces
`M(c)*b = ell(c)+label_a`. Substitution of the verified inverse yields a
Fourier dual `G(c, private_labels)`. The recognizer checks that, for fixed
private labels, the remaining dependence on `c` is quadratic.

Writing `N=r+2m`, the zero-input IQP amplitude is consequently

\[
 A_f(y)=2^{-(r+m)}\sum_c
 (-1)^{G(c,(P^Ty)_{\rm private})+c\cdot(P^Ty)_{\rm control}}.
\]

At output zero, the scalar rule returns the verified conditional quadratic
`q(c)=G(c,0)` to the common engine, using the identity
`gap(f)=2^m*gap(q)`. Its `CertifiedResidual` therefore contains coefficient
`2^(d/2)`, `r` variables, and phase `4*q`. The common engine validates the
smaller residual and evaluates it with the same cache and budgets. No call
to the retained amplitude or gap evaluator is needed.

For a coherent `H^N D_f H^N` window,
`<y|H^N D_f H^N|x> = A_f(x xor y)`. Accordingly the replacement introduces
outgoing wire variables and controls, substitutes
`labels=P^T(incoming xor outgoing)` into the same dual, and adds `N+r` to
the square-root-of-two normalization exponent. This is a full matrix-element
identity. It permits prior entanglement and later wire reuse; no Fourier label
is measured during compilation.

Per-wire histories ensure that the consumed Hadamards actually bound the
diagonal interval on each participating wire. A shared boundary Hadamard is
consumed at most once. Gates on disjoint spectator wires may commute past the
window boundaries.

The algebraic prerequisite here is the retained invariant-Lagrangian and
Boolean-inverse certificate argument. The present work inspected its relevant
interfaces and checks and performed independent finite comparisons; it does
not claim to have formally verified all historical algebra source code.
Nor does inexpensive local window compilation imply inexpensive contraction
of the surrounding circuit.

## 8. Exact sampling

For each public output bit, compute the exact prefix mass `p` and its zero
child mass `p0`. Choose zero with probability `p0/p`; the one child has mass
`p-p0`. Induction on prefix length proves the resulting joint law equals the
terminal circuit distribution. Zero-mass prefixes are never chosen under
exact probability arithmetic.

The ratio belongs to `Q(sqrt(2))`. To sample it, random bits refine a dyadic
interval containing a uniform point in `[0,1)`. A result is returned only when
the entire interval is on one side of the exact threshold. Comparisons in
`Q(sqrt(2))` use rational squares and signs, without a floating threshold.
The interval width tends to zero; nontermination requires the uniform point
to equal the threshold, a probability-zero event. Thus the sampler terminates
almost surely and has no rounding-induced bias. Hidden signed path weights
are never treated as probabilities.

## 9. Evidence and limitations

The test suite includes exhaustive small phase sums, randomized exact circuit
comparisons, branch and reduction ablations, and independent complete
statevector checks. The coherent integration oracle applies gate matrices
directly using independent integer cyclotomic arithmetic. It checks global
phase and normalization, entangled window inputs, overlapping windows,
nonzero basis inputs, complex phases around windows, exact marginals, and
conditional sampling laws. Statistical sample checks, where present, are
additional finite evidence and are not a proof of the sampling theorem.

Custom `Engine` closure or rewrite callbacks are trusted mathematical hooks:
the engine checks their return format and variable bounds, not their entire
semantic identity. The public simulator uses the supplied documented rules.

Budgets count work or represented sizes and raise explicit exceptions.
Timeouts are cooperative, checked between operations; they cannot forcibly
interrupt arbitrary Python code inside a discovery callback. Discovery,
compilation, and contraction have distinct counters. These are not hard
whole-process memory or real-time guarantees.

## 10. Sources and provenance

- [Project compiler and simulator index](https://chatgpt.com/library?file_id=libfile_fde3_f-cbc38abf3b308191ae445e7fe0b8fd98_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal): historical technique inventory and query-contract distinctions.
- [Hidden IQP recognition through relative polar algebras](https://chatgpt.com/library?file_id=libfile_fde3_f-70cba3dabf688191980407139adad3e0_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal): retained private-coordinate and algebraic certificate guarantees.
- [IQP residual campaign report](https://chatgpt.com/library?file_id=libfile_fde3_f-203147aa334c8191bb60ebdefcdcc61a_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal): exact residual, cut, and sampling arguments with their historical scope.
- [Amy, Bennett-Gibbs, Ross, Symbolic Synthesis of Clifford Circuits and Beyond](https://arxiv.org/abs/2204.14205): primary context for established symbolic path-sum elimination and synthesis; not an assertion of equivalence to this entire implementation.
- `unified_qsim/vendor/PROVENANCE.json`: source archive members, byte counts,
  and SHA-256 hashes for the unchanged retained primitives.
