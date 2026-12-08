# Finite quandle colorings of knots: separation and minimum witness size

27 November 2026

## The knot conjecture

For a finite quandle \(X\), write \(C_X(K)\) for the number of ordinary arc colorings of a diagram of the oriented tame knot \(K\) in \(S^3\). Write \(J^\dagger\) for the mirror of \(J\) with its knot orientation also reversed.

**Corollary of two October 2026 preprints.** Equality \(C_X(K)=C_X(J)\) for every finite quandle \(X\) holds exactly when \(K\) is oriented-equivalent to \(J\) or \(J^\dagger\).

**Proof.** Let \(G_K\) be the knot group, \(m_K\) a positive meridian, \(\lambda_K\) a preferred longitude, and \(P_K=\langle m_K,\lambda_K\rangle\) the image of the peripheral subgroup. Hats denote profinite completion; subgroup closures are taken inside \(\widehat G_K\). Darné's Theorem A equates equality of all coloring counts with an isomorphism of the completed peripheral systems. For a knot this preserves \(\overline P_K\) and \(m_K\) up to a single conjugation.

The normalized continuous abelianization \(a_K:\widehat G_K\to\widehat{\mathbb Z}\) sends \(m_K\) to \(1\) and \(\lambda_K\) to \(0\). We have
\[
\overline{\langle\lambda_K\rangle}=\overline P_K\cap\ker(a_K).
\]
Indeed, the continuous image of the compact group \(\widehat{\mathbb Z}^{\,2}\) under \((s,t)\mapsto m_K^s\lambda_K^t\) is closed and equals \(\overline P_K\) by density. The abelianization of this element is \(s\). The description also holds for the unknot, whose longitude is trivial. Since the abelianization kernel is characteristic, an equivalence of peripheral systems preserves the exact meridian and closed longitude subgroup under the same conjugation.

This is precisely the reduced marking of Biswas and Singh, Theorem D. It determines \(K\) up to \(K\leftrightarrow K^\dagger\), with the reversal and mirror applied globally in the composite case. Conversely, an oriented equivalence or reversed mirror preserves the meridian and peripheral subgroup up to conjugacy and thus preserves all coloring counts, by Darné. ∎

**Status and implications.** The inference matches the two theorem statements and checks the subgroup identity. The deep inputs are preprints, including Xu's genuineness result used by Biswas and Singh. This note does not independently audit those proofs. The deduction is specific to knots; Theorem D supplies no analogous classification for general multi-component links. Enumerating finite operation tables, checking the quandle axioms and counting arc assignments eventually produces a separator for every pair outside the stated symmetry. This gives no practical runtime estimate.

## Exact target size for a two-strand family

For distinct positive odd integers \(m,n\), put \(K_m=T(2,m)\) and \(K_n=T(2,n)\), allowing \(K_1\) to denote the unknot. Define \(D\) as the smallest positive integer dividing exactly one of \(m,n\).

**Theorem.** The least cardinality of a finite quandle \(X\) with \(C_X(K_m)\ne C_X(K_n)\) is \(D\). A dihedral quandle attains this minimum even when arbitrary finite quandles are allowed in the comparison.

**Lower bound.** Write \(S_y(x)=x\mathbin{\triangleright}y\) and use the two-strand braid switch \(R(x,y)=(y,S_y(x))\). Closed-braid colorings are the fixed pairs of \(R^m\) and \(R^n\). If their counts differ, some pair is fixed by just one power. Its least period \(\ell\) under \(R\) therefore divides exactly one exponent. In particular \(\ell\) is odd and \(\ell\ge D\).

Here is the point that excludes *every* smaller target. Let \(g=S_yS_x\), composing right to left, for the chosen pair. The quandle axioms give \(S_{S_y(x)}=S_yS_xS_y^{-1}\), \(S_x(x)=x\), and \(S_y(y)=y\). Hence \(R^2(x,y)=(g x,g y)\). Since \(g\) is a quandle automorphism, its diagonal action commutes with \(R\); thus \(R^{2i}(x,y)=(g^i x,g^i y)\). For \(i=(\ell+1)/2\), the left side equals \(R(x,y)\), so \(y=g^i x\). Both entries belong to the same cycle of \(g\). The length of that cycle equals the period of the pair under \(R^2\), which is \(\ell\) because \(\ell\) is odd. Consequently \(X\) contains at least \(\ell\) elements and \(|X|\ge D\).

**Upper bound.** On \(X=\mathbb Z/D\mathbb Z\) take \(x\triangleright y=2y-x\). Writing \(d=y-x\), the switch adds \(d\) to both coordinates and preserves \(d\). The pair closes after \(k\) crossings exactly when \(kd=0\bmod D\), giving \(D\gcd(D,k)\) colorings. Since \(D\) divides only one exponent, exactly one of the two counts equals \(D^2\). ∎

| Exponents | Least target size | Counts in the exhibited target |
|---|---:|---:|
| 1 and 11 | 11 | 11 and 121 |
| 3 and 9 | 9 | 27 and 81 |
| 9 and 15 | 5 | 5 and 25 |

The displayed counts were also checked by iterating the crossing on every ordered pair. The lower bound rests on the proof for arbitrary quandles.

**Consequence.** For odd prime \(p\), distinguishing \(T(2,p)\) from the unknot takes at least \(p\) colors and exactly \(p\) suffice. Every fixed finite catalogue therefore misses some nontrivial knots, even among two-strand torus knots. The target here is an ordinary coloring quandle. Its cardinality measures a different resource from the degree of a permutation action detecting the longitude.

**Prior art.** The conjecture and its unknot case appear in Clark–Saito–Vendramin. Darné and Biswas–Singh provide the two inputs to the general corollary. Minimum quandle order for nontrivial colorability, Fox and linear colorings, and torus-knot conjugation-quandle colorings have substantial antecedents. The two-strand lower bound above applies to any finite quandle and any pair of distinct positive odd exponents. Publication priority for the exact pairwise formula remains unverified.

### References

- Clark, Saito and Vendramin, [Quandle coloring and cocycle invariants of composite knots and abelian extensions](https://pmc.ncbi.nlm.nih.gov/articles/PMC4918820/), Conjecture 3.1.
- Jacques Darné, [Profinite rigidity and quandle colourings](https://arxiv.org/abs/2610.06485), Theorem A.
- Indranil Biswas and Shrinit Singh, [Recognizing oriented knots from finite quotients with one marked element](https://arxiv.org/abs/2610.13260), Theorem D and §8.1.
- Xiaoyu Xu, [Profinite rigidity in lattices of PSL(2,C)](https://arxiv.org/abs/2608.07350).
- [On linear n-colorings for knots](https://arxiv.org/abs/1110.3952).
- Filippo Spaggiari, [Coloring torus knots by conjugation quandles](https://arxiv.org/abs/2308.10229).
