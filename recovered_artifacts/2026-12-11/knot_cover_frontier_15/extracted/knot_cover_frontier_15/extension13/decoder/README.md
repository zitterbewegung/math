# Decoding a promised torus knot from an arbitrary braid

**Problem.** The input is a single-component braid closure with an explicit word of length n. It is promised to be the unknot or a torus knot of either handedness. The algorithm determines its type in polynomial bit time without evaluating the Alexander or Jones polynomial. It accepts nonstandard diagrams with positive and negative generators. Recognizing the promise on an arbitrary input is a separate problem. In particular, the Kinoshita–Terasaka knot gives the same cyclic-cover orders as the unknot.

## Two informative prime covers suffice

Write the positive parameters as a,b > 1 with gcd(a,b)=1. The mirror has the same cover groups. For a prime r let H(r) be the order of first homology of the r-fold cyclic *branched* cover. The corresponding unbranched exterior cover has one more free integral generator. Here H(r) is finite, and

- H(r)=1 if r divides neither parameter.
- H(r)=b^(r−1) if r divides a.
- H(r)=a^(r−1) if r divides b.

Here is a proof from the standard group presentation G=⟨x,y | x^a=y^b⟩. Its meridional abelianization sends x to b and y to a. If the prime r divides a, the kernel modulo r has Schreier generators X=x^r and Y_i=x^i y x^(−i) for 0≤i<r, with relations X^(a/r)=Y_i^b. Abelianizing gives one infinite cyclic summand, since gcd(a/r,b)=1, and r−1 copies of Z/b from the differences Y_i−Y_0. Interchange the generators if r divides b. If r divides neither parameter, the abelianization of h=x^a=y^b is ab, a unit modulo r. The central h together with the kernel generates G. Hence the kernel's commutator subgroup equals that of G, and its abelianization is infinite cyclic. In all cases the lifted meridian power maps to a generator of the free summand under abelianization divided by r. Filling this curve gives the finite group above. The note in ../torus/ derives the structure at arbitrary cyclic degree. The decoder deliberately requests the cyclic cover; an unmarked multiset of homology groups for all covers at a degree can lose that designation.

Let u=min(a,b) and v=max(a,b). The torus-knot crossing formula gives (u−1)v≤n. Therefore u≤floor((1+sqrt(1+4n))/2) and v≤n. Scan primes through that first bound. For a nontrivial torus knot at least one such prime divides a parameter. The first nonunit order s observed at a prime r reveals the opposite parameter as the integer (r−1)-th root of s. Take any prime divisor of this recovered parameter and query at that prime. The second root reveals the missing parameter. Trial division suffices because v≤n. If no nonunit occurs, the promise certifies the unknot. A classical Goeritz signature distinguishes the two handednesses of every nontrivial torus knot; the code's convention gives negative signatures to positive torus knots.

## Actual computation and complexity

The input to the cover routine is a Wirtinger diagram. Every meridian shifts the sheet index by one. Delete one redundant Wirtinger relation for the connected knot diagram and lift the others on each sheet; collapse a spanning tree consisting of r−1 lifts of one meridian. Adding the meridional filling deletes the remaining lifted edge of that meridian. This gives an integer square presentation for branched-cover H1 with r(m−1) rows and columns when the diagram has m>0 crossings. The absolute determinant is its order. The implementation uses sparse unit elimination and fraction-free integer determinants. All arithmetic is exact; a zero determinant means a free summand. The sign of the original knot signature is computed by a separate exact signed form.

At most O(sqrt(n)) prime tests and one more prime test are needed, all with degree ≤n. The matrices have dimension O(n²); the lifted relators have bounded length. The sparse pivot blocks have determinant ±1, so the remaining entries are signed minors. Minors of the original matrices have polynomial bit length by Hadamard's bound. Unit elimination and Bareiss each use polynomially many operations on polynomially many bits. Integer-root search, trial division and exact signature computation are polynomial for the explicit braid input. This proves a worst-case polynomial bound for the stated promise. It concerns the input diagram size, not a binary-compressed torus exponent or braid.

## Verification and scope

Run from the project root:

```sh
python extension13/decoder/torus_decode.py extension13/decoder/example.json
python extension13/decoder/audit.py
```

The first command assumes the input promise; replace the example with a promised braid for a guaranteed answer. The audit checks mixed-sign Markov presentations and their mirrors, four unknot controls, and a deliberate nonpromised false identification. It compares raw lifted integer determinants against a separate Smith calculation on complete lifted crossing presentations, including composite degrees and non-torus knots. The signature audit is described in handedness.md. This is an alternative algorithm for promised identification. Baldwin and Sivek already give polynomial-time recovery of possible torus parameters using Alexander and signature. Noferini and Williams give a more general formula for cyclic branched-cover homology. No novelty priority or new complexity class for the promise is claimed.

[Baldwin and Sivek, polynomial-time parameter test](https://doi.org/10.1090/tran/7394) · [Noferini and Williams, Corollary D](https://arxiv.org/abs/1908.07331) · [Murasugi crossing formula](https://users.math.msu.edu/users/kalfagia/Londontalk.pdf)
