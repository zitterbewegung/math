# Exact certification of the rank-four contraction span

Let $T$ be an alternating trilinear form on an $n$-dimensional binary space and $R_4(T)=\operatorname{span}\{v:\operatorname{rank} T(v,-,-)\le4\}$. The input to the verifier is $T$ and a basis of a candidate $W$, with codimension $r$. Both the tensor and the candidate use ambient coordinates. There is no need for a quadratic reference form.

## Certificate theorem

Suppose a supplied basis of $W$ is partitioned into groups spanning $U_e$, and the following checks pass.

1. $T(W,W,W)=0$.
2. Every supplied private basis vector $w$ satisfies $\operatorname{rank} T(w,-,-)\le4$.
3. On each $U_e$, the map $V/W\to\operatorname{Alt}(U_e)$ given by $c\mapsto T(c,-,-)|_{U_e}$ has rank two as a linear map. Each of its three nonzero values has matrix rank at least six. The intersection of these maps' kernels is zero.

Then $W=R_4(T)$. Condition 2 gives $W\subseteq R_4(T)$. If $v\notin W$, its class is nonzero in $V/W$. Some group detects it by condition 3. Condition 1 identifies the restriction of $T(v,-,-)$ on that group with the detected matrix, so the full contraction has rank at least six. Every vector contributing to $R_4(T)$ lies in $W$.

This criterion accepts arbitrary lower-degree ANF terms. It certifies a geometric property of the cubic polarization. Signed Fourier phases and simulator outputs require their own checks. The criterion even allows noninvertible local restrictions of rank at least six. The completeness assertion below uses invertibility.

## Recovering the checking basis from W

Assume $V=C\oplus\bigoplus_e W_e$ and
$$
T=T_C+\sum_e(\alpha_e\wedge\omega_e+\beta_e\wedge\eta_e).
$$
The two local control forms are independent on each summand. All control forms together span $C^*$. Each of the three nonzero members of each local pencil is nonsingular and $\dim W_e\ge6$.

For every control $c$ in a quotient basis or sum of two distinct basis elements, compute the kernel of the restricted control slice on the current private part. If the current part is a sum of true blocks, its kernel is exactly the sum of blocks annihilated by $c$. The simultaneous orthogonal of this kernel inside the part, taken with respect to *all* control slices, is its direct complementary sum. Indeed cross-block pairings vanish and any individual block is nonsingular for some control. These operations preserve the direct-sum invariant.

A surjective map to $\mathbb F_2^2$ labels each quotient basis element by one of four vectors. Testing singles detects the zero label. Testing pairs detects equality of labels. Two surjections with the same outcomes differ by a permutation of the three nonzero labels, possibly extending a permutation on just two used labels. Every such permutation is induced by an invertible binary two-by-two matrix. Thus two unequal kernels are distinguished. The final parts merge precisely blocks with identical control kernel. Each merged part still has three nonsingular nonzero restrictions. On this part all the contributing control forms lie in a common two-dimensional space. For any $w$ in the merged part, $T(w,-,-)$ is a sum of at most two decomposable alternating two-forms, so its rank is at most four. The recovered basis passes the exact certificate theorem.

Neither splitting nor certification imposes any condition on the pure control cubic $T_C$. Completeness on a candidate equal to $W$ is separate from finding that candidate. The final certificate proves equality for every alternating input on which the checks pass.

## Cost

Row-reduce $W$ to a graph chart. Its $d=n-r$ systematic vectors have the form $e_p+a_p$, with $a_p$ supported on the $r$ complementary coordinate indices. In each of the three tensor modes the chart needs at most $r+1$ scalar contributions per coefficient. Testing the private cube and computing the $r$ control slices therefore takes $O((r+1)n^3)$ binary field operations. After private-cube vanishing, a private contraction is determined by its $r$ control rows. Computing these across all private basis vectors and collecting the local restrictions costs $O((r+1)n^3)$. Each full contraction rank check stops upon encountering five independent rows. Checking the three local matrix ranks and two coordinate signatures per part stays within that bound.

For W-only verification there are $O(r^2)$ splitter probes. Per probe, for a part of dimension $b$, kernel and orthogonal computation costs at most $O((r+1)b n^2+(r+1)b^2n)$ scalar operations, including Gaussian elimination of at most $rb$ equations in $b$ unknowns. Summing $b$ over a partition is at most $n$. A conservative overall bound from the prepared dense tensor is $O((r+1)^3n^3)$. The bound is near cubic when $r$ is polylogarithmic in $n$. The unrestricted near-cubic exponent remains open. A compact list of indexed cubic monomials can populate the dense tensor in $O(n^3)$ field-RAM operations. The compatibility ANF interface instead decodes Python arbitrary-precision integer masks. The log times ANF decoding separately from the prepared-tensor checks.

The timing and independent checks can be reproduced with `python check_extension.py`. Each timing is a single measurement. W-only timings include construction of the checking basis from a scrambled private basis. Input generation, candidate discovery and Fourier compilation are excluded from these timings.
