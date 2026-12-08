# Two regressions for free-quandle equality

Use a high-effort run to investigate direct parallel equality of root forks with mixed signed right-comb children, or nontriangular finite separators for that family. Reproduce the controls below first. Use explicit unshared signed terms. Work with x ▷ y = y⁻¹xy and x ◁ y = yxy⁻¹. A mismatch in any homomorphic image certifies inequality. Give a completeness proof before using agreement to declare equality.

## Generator identification

On generators a,b,c compare a with

    (((((a ◁ c) ▷ b) ◁ a) ▷ c) ◁ b).

Check all three identifications a=b, b=c and a=c. Compute the unfurled reduced group word. With [x,y]=xyx⁻¹y⁻¹ its conjugator can be taken to be [ab⁻¹,bc⁻¹]. Direct evaluation from the signed instructions uses the conjugator c⁻¹ba⁻¹cb⁻¹; multiplying this on the left by a gives the displayed commutator and preserves the conjugate. Each identification kills the commutator. The pair has one and six leaves, with maximum right depth one.

Reproduce the minimum by enumerating all binary shapes, all labels and both operation signs, or by exact dynamic programming on free-group words of minimum leaf size. No unequal pair of total size below seven agrees in all three folds. Count unordered pairs of distinct values using the sum of their minimum leaf sizes: at total seven the counts for the splits (1,6), (2,5), (3,4) are 12, 12, and 24. Generator identification, deletion, and injective binary recoding are different maps.

For complete three-strand Artin action tuples there is a positive control. Two folds, input identifications a=b and b=c applied to every output coordinate, determine the braid. In the linear Alexander quandle over Z[t,t⁻¹], the switch is (x,y) ↦ (y,t x+(1−t)y). The two tests fix the output on both input planes (x,x,z) and (x,y,y). Together these span the free rank-three module. Hence equality after the two folds implies equality of the unreduced Burau matrices, which implies equality of the braids by classical three-strand Burau faithfulness. This is a braid identity test at three strands. It does not certify link isotopy of closures, faithfulness for higher index, or convenient size bounds on the unfolded query trees.

## Upper-triangular regression

Let C(s;steps) start at s and apply the instructions inside out. The instruction +b sends t to b ▷ t and −b sends t to b ◁ t. Use

    L = C(a; +b,+b,+a) ◁ C(b; +a,+b,−b)
    R = C(a; +b,−b,−a) ▷ C(b; −a,+b,+b).

Compute the six independent upper entries for generic invertible upper-triangular 3×3 matrices A,B. Use six independent diagonal units and six independent upper entries, over the integers. L−R must vanish coefficientwise. Both (1,3) entries have 131 monomials after collection. Retain a nonzero control. Show how the Laurent identity specializes to every field. Treat the result as a failure of simultaneous triangular assignments in this dimension.

Independently evaluate the pair in SL₂(F₅) at A=[[1,2],[0,1]], B=[[1,0],[2,1]]. Verify L=[[0,2],[2,2]], R=[[4,3],[2,3]]. The census over all ordered assignments in SL₂(F_p) separates at 0 of 36 assignments for p=2, 0 of 576 for p=3, and 6240 of 14400 for p=5. Unrestricted free reduction gives distinct words, both of length 31. Each tree has eight leaves.

## Research question

For a general root fork with mixed comb children, work toward a proved upper bound by directly comparing compressed words, or toward a proved bound on the required nontriangular separator. For a separator result specify the family, field sizes, uniformity, and cost of finding or enumerating an assignment. For direct equality specify the encoding and how any exponentially long prefix is compared. Test proposed methods against both regressions wherever their domains apply. Distinguish a sound inequality filter, a finite benchmark, and a complete decision algorithm. Stop with the strongest proved statement and a precise unresolved lemma if necessary. No general polynomial cutoff or unrestricted parallel upper bound follows from these examples.
