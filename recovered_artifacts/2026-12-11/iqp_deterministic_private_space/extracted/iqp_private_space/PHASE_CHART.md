# Exact signed Fourier compilation in private graph coordinates

The compiler takes the original Boolean ANF $f$ and a candidate for the private space $W$. The default reconstructs the cubic polarization, certifies $W$, determines coherent private blocks, compiles the signed dual, and constructs the inverse output transformation. Discovery of $W$ is a separate operation. The implementation uses the preceding signed local Fourier routine for each block. The change in this compiler is how it extracts the Boolean fibre data, including every lower-degree correction introduced by a binary change of basis.

## Boolean differences

Write $f=f_0+f_1+f_2+f_3$ in source squarefree coordinates. Let $Q$ be the alternating polar matrix of $f_2$ and $T$ the alternating polarization of $f_3$. For a vector $v$ define a source covector
$$
H_v=\sum_{i<j}v_i v_j T(e_i,e_j,-).
$$
Then $f_3(v)=H_v(v)$, since each squarefree cubic is counted three times in characteristic two. The coefficient of the two distinct variables with columns $v,w$ in the transformed Boolean ANF is
$$
f(v+w)+f(v)+f(w)+f(0)=Q(v,w)+H_v(w)+H_w(v).
$$
This follows by expanding each squarefree cubic at $v+w$. The six mixed terms are exactly the two displayed covector evaluations.

Choose the systematic graph chart of $W$ from the geometry verifier. Its directions are the private vectors $e_p+a_p$ and the complementary coordinate units, with each $a_p$ supported on at most $r$ positions, where $r=\operatorname{codim}W$. Compute $H_v$ on these sparse columns to get all chart linear and quadratic coefficients by the identities above. The control slices of $T$ in that chart are already available from the geometric check. All private-only cubic coefficients vanish.

## Recovering the fibre coefficients

In graph coordinates $c,p$, the control-independent private function is a quadratic $q_0(p)$. The coefficient of $c_a$ on terms involving private variables is a quadratic $q_a(p)$ without constant term. Its private linear coefficients are the mixed chart quadratic entries, and its private quadratic coefficients are the control slice $T(e_a,-,-)|_W$. The coefficient of $c_a c_b$ on private terms is the linear form $T(e_a,e_b,-)|_W$. Thus for any recovered block-basis private column $u$, the coefficient of its single private bit is
$$
q_0(u)+q_0(0)+\sum_a c_a q_a(u)+
\sum_{a<b}c_a c_b T(e_a,e_b,u).
$$
The coefficient on a pair $u,v$ of block-basis private bits is the sum of their $q_0$ polar and their $q_a$ polars weighted by $c_a$. The pure-control phase is the restriction of the original ANF to the complementary coordinate units. These terms determine the transformed ANF completely under private-cube vanishing. Cross-block pair coefficients are tested for every control, including the control-independent case.

For each recovered group the affine polar rank has at most two control labels. The inherited local Fourier routine evaluates all four affine polars, inverts each nonsingular quadratic, retains its signed Gauss sum, and interpolates the Boolean dual. After all signed contributions have been added, the compiler checks the control degree of the resulting polynomial at symbolic private Fourier labels. It accepts only if that degree is at most two. Amplitudes and sampling use the verified dual in precisely this chart, with the inverse output-coordinate transform. The implementation raises an exception for a singular affine fibre, cross-group quadratic phase, or an excessive final control degree. A valid private space can exist in all three cases.

## Complexity and evidence

With an explicit dense polarization, geometry from the supplied $W$ costs $O((r+1)^3 n^3)$ binary field operations as described in the geometric proof. Computing the graph divided-power covectors costs $O((r+1)^2n^2)$ and the chart quadratic coefficients cost $O(n^3)$. All fibre polars can be obtained by at most $r+1$ ordinary matrix congruences, or $O((r+1)n^3)$ binary field operations. The mixed private coefficients with two controls take $O((r+1)^2n^2)$. These bounds count scalar operations on indexed coefficients; Python arbitrary-precision bitmask parsing and dictionary operations are timed as part of the ANF implementation.

For bounded final group size, each signed local quadratic has a bounded number of terms in the two control labels and local private labels. Substitution of up to two linear control forms and up to two private shifts of control degree at most two generates at most $O((r+1)^6)$ candidate monomials per local term, with a bounded number of indices per candidate. Thus a conservative total is $O((r+1)^3n^3+n(r+1)^6)$ field and indexed coefficient operations on a standard indexed monomial representation, allowing routine logarithmic factors for keys. This gives a near-cubic bound for polylogarithmic $r$ and bounded final group size, including the signed fibre phase, with $W$ supplied. Coincident control kernels can produce large merged groups and fall outside the bounded-group cost claim. The compiler can still run in that case. This bound does not cover discovery of $W$ or a general cubic IQP circuit.

The phase log records 10,240 signed comparisons against complete ten-qubit Walsh spectra, 320 independent reference amplitudes on five sizes, and three signed-backend refusals. The large comparisons use the original block coordinates, exact local Walsh tables and a separate quadratic summation algorithm. The 172-variable ANF has 414,629 terms. Timing starts with the scrambled ANF and an arbitrarily mixed basis of the candidate private space already supplied. It includes extraction of the polarization, geometric validation, signed verification and preparation of the inverse output map. It excludes private-space discovery and fixture generation.
