# Fixed-Sanov prime separation for combs of distinct depths

Consider two-generator free-quandle terms built from C_0=a by repeatedly forming b ▷ C or b ▷⁻¹ C. Use the fixed integral Sanov matrices. The operation signs may be chosen independently in the two terms. For positive depths i<j let d=j-i. Write τ(d) for the number of divisors of d. Let P be the first odd prime distinguishing the two matrices.

**Theorem.** Uniformly over the starting depth and all choices of signs,
P = O((1+τ(d))⁶). In particular P=d^{o(1)} as d tends to infinity, in the sense that P=O_ε(d^ε) for every ε>0. A simpler bound is O((1+d)^(3/2)). Also, for each K there is one odd prime O((1+K)³) separating every two different positive depths at most K, for all sign choices. Constants are asymptotic.

## Proof

Use the manuscript's primitive vector v=(x,y) attached to each conjugate of a generator. The initial vector is (1,0). For positive depth, the head is b, and the upper-right matrix entry is a fixed sign times 2x². One forward or inverse step prepends b, and the transvection formula gives x_new=±2x² (also in the initial step). Therefore |x_k|=2^(2^k−1), and x_k²=2^(2^(k+1)−2). At an odd prime p, equal matrices at depths i and i+d require

    ord_p(2) | 2^(i+1) (2^d−1).                                  (1)

In particular every odd prime q dividing ord_p(2) must divide 2^d−1.

For all large X, let Q(X) consist of the primes q>X^(2/3) dividing ord_p(2) for some odd prime p≤X. We claim

    |Q(X)| ≫ X^0.677 / log X,   and in fact q ≫ X^0.677
    for a subset of this cardinality.                              (2)

Kurlberg and Pomerance, Lemmas 19–20 and the proof of Lemma 20, use Baker and Harman to obtain a positive lower proportion of primes p with a prime q>p^0.677 dividing ord_p(2). A positive lower proportion supplies ≫X/log X such p up to X. Discard p<cX for a sufficiently small fixed c>0 using the prime number theorem. For the rest, q>(cX)^0.677, which exceeds X^(2/3) for large X. Since p≡1 modulo q, the same q can arise for at most X/q=O(X^0.323) primes p. This proves (2).

Suppose all odd p≤X fail on the pair. Every q in (2) divides 2^d−1 by (1), so their log product is at most d log 2. From (2) the log product is ≫X^0.677, and in particular ≫X^(2/3). This already gives P=O((1+d)^(3/2)).

For the stronger result put m=ord_q(2). Necessarily m divides d. For each fixed m, there are at most m possible q because each divides 2^m−1. There are also at most X/m because q≤X and q≡1 modulo m. Hence each m yields at most min(m,X/m)≤√X distinct q. It follows that

    X^0.177 / log X ≪ τ(d).

Since 0.177>1/6, the left side eventually exceeds X^(1/6). Taking X immediately below the first detecting prime proves the divisor bound after adjusting the constant for small X. For completeness, τ(d)=O_ε(d^ε) follows by factoring d: for each sufficiently large prime r, e+1≤2^e≤r^(ε e), and each of the finitely many smaller primes contributes only a constant sup_e (e+1)/r^(ε e). Apply this with ε/6.

For a simultaneous prime up to depth K, suppose every p≤X fails to distinguish some two different depths. The same reasoning forces every q in (2) to divide the product of (2^d−1) over 1≤d≤K. That product has logarithm at most K(K+1)log(2)/2. Take X a sufficiently large constant times (K+1)^3 to contradict the lower bound ≫X^(2/3) for the log product in (2).

## A lower bound on the all-forward family

Let W(N) be the largest first detecting prime of any two distinct positive-depth all-forward combs of total size at most N. Then W(N) is at least a constant times log N for all sufficiently large N. To see this, fix a cutoff B and follow the primitive vector modulo each odd prime p≤B. The map is deterministic on at most p² states, so by index i=ceil(B²)+1 it is on a cycle of length h_p≤p². Let d be the least common multiple of these lengths. Then depths i and i+d collide at every odd p≤B. The integer values differ by their x² coordinates. Since d≤∏_{p≤B}p²=exp(O(B)) by the Chebyshev bound, the total number of tree nodes is exp(O(B)). Choosing B a small constant times log N proves the assertion. Combining the bounds gives Ω(log N) ≤ W(N) ≤ O_ε(N^ε) for every fixed ε>0.

## Equal depths with one or two differing signs

The same comb recurrence also gives y_k=1+μ y_(k−1), x_k=μ x_(k−1) with the same μ at each step. Thus y_k/x_k is the sum of 1/x_t over 1≤t≤k. The sign of x_t depends only on that step’s sign and the fixed convention for its predecessor’s head, since x_t=±2x_(t−1)². Every x_t is invertible at odd primes. At a common positive depth, the matrices determine the slope modulo an odd prime: the upper-right entry determines x² up to a fixed nonzero coefficient, and a diagonal entry determines xy via the same transvection formula. Thus a slope difference suffices.

If the sign strings differ at exactly one step, the slope difference is ±2/|x_t|, nonzero at every odd prime. For two differing steps r<s, a slope collision requires 2^(2^s−2^r)≡±1 (mod p). Squaring gives the same order condition (1), now with starting index r and d=s−r. All the pair-specific upper bounds apply with this d. Three or more differing signs yield a sum that may have more than two terms; this proof does not bound its first detecting prime.

## Equal-depth signed combs yield a linear lower bound

At depth k the 2^k sign choices give 2^k distinct slopes. Indeed the first differing term 1/x_t has magnitude at least four times the next, and each subsequent ratio is at most 1/4. The total absolute contribution of later differences is strictly smaller than the first difference. The sign of x_t can independently take either value by the forward/inverse choice. Thus all the integer matrices are distinct.

In contrast, modulo any odd prime p, x_k² is fixed and x_k is invertible. The slope determines xy and y² through xy=x²(y/x) and y²=x²(y/x)². Since the transvection matrix depends only on these quantities and the fixed head, there are at most p possible matrices. Across all odd primes ≤B there are thus at most ∏_{3≤p≤B}p possibilities. The prime number theorem gives the logarithm of this product as (1+o(1))B. For every fixed c<log 2 and B=floor(ck), two different signed combs therefore agree at every such prime for all sufficiently large k. Each has 2k+1 nodes, so along n=4k+2 this supplies a worst-case lower bound (log 2/4−o(1))n on the first separating prime. This lower bound on unrestricted trees is obtained already by varying signs at a single depth. General equal-depth signed and unrestricted polynomial upper bounds remain unresolved here.

## Scope

Positive depth ensures the same head and matrix coefficient. For arbitrary signs the upper bound applies across distinct depths; at equal depths x² is identical before any reduction, and this coordinate cannot prove separation. The argument does not prove SEP for unrestricted trees, where the x² identity need not hold. For positive-depth all-forward combs equality can already be tested by comparing depths. The conclusion concerns the size of a prime witness in the fixed representation.

## Primary number theory references

- P. Kurlberg and C. Pomerance, *On the periods of the linear congruential and power generators*, Lemmas 19 and 20, especially the proof of Lemma 20. https://math.dartmouth.edu/~carlp/PDF/par11.pdf
- R. C. Baker and G. Harman, *Shifted primes without large prime factors*, §7, equation (7.1). https://bibliotekanauki.pl/articles/1390777.pdf

The proof applies existing order-distribution results. No priority claim is made.
