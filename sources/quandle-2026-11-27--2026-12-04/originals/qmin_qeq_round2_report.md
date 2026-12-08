# QMIN/QEQ: results from the second research round

**Date:** 27 November 2026.

## 1. Main result and its status

The strongest additional result is an algorithm for **free-quandle tree
minimization parameterized above an abelian lower bound**. Let an input value
have canonical form `w^-1 h w`, let `B` be the L1 norm of the exponents of the
non-head generators in `w`, and ask for a tree with at most `m=B+delta`
operations. Then:

\[
\boxed{\text{TREE-QMIN is XP in }\delta.}
\]

\[
\boxed{\text{TREE-QMIN is FPT in }(\delta,r),
\text{ and FPT in }\delta\text{ for each fixed alphabet.}}
\]

Here `r` is the number of essential generators. These statements allow a DAG
input but always count the **output candidate as a tree**. The proof is in
`research/EXCESS_ALGORITHM.md`, the exact prototype in `research/excess.py`,
and two independent reviews in `hardness/WEIGHTED_SATURATION_AUDIT.md` and
`structure/EXCESS_REVIEW.md`.

This is a complete ordinary mathematical argument backed by executable
cross-checks. It is not yet a proof-assistant theorem about the complete
algorithm, and the search does not establish publication priority. The
quandle-specific controller-budget reduction and parameterized classification
are the candidate contribution; the underlying quandle quotient, metrics,
free-group compression and cancellation saturation have established prior art.

The round also delivers sharp structural bounds, a larger exactly solved
class, an exact DAG counterfamily, a fixed-nilpotency promise-hardness theorem,
and a deterministic compressed equality implementation.

## 2. Precise problems and costs

Use the free quandle on a nonempty alphabet, with independent primitive syntax

\[
t ::= x\mid t\triangleright t\mid t\triangleleft t.
\]

The forward and inverse operations satisfy the usual quandle equations. Under
the faithful free-group interpretation,

\[
x\triangleright y=y^{-1}xy,\qquad
x\triangleleft y=yxy^{-1}.
\]

`QEQ(s,t)` asks whether the two terms are equal under those equations.
`QMIN_R(t,k)` asks whether an equivalent term of representation type `R` costs
at most `k` nodes. A tree counts every variable and operation occurrence;
`m` operations therefore mean `2m+1` nodes. A DAG counts each reachable variable
or operation vertex once. The two costs are kept separate throughout.

The canonical pair `(h,w)` denotes `w^-1 h w`, with `w` freely reduced and
with no initial occurrence of `h` or `h^-1`. Write

\[
L=|w|,\qquad E=\{h\}\cup\operatorname{supp}(w),\qquad r=|E|,\qquad
B=\sum_{x\ne h}|\operatorname{exp}_x(w)|.
\]

This is the abelianization of the **conjugator relative to its head**. The
ordinary abelianization of the whole value `w^-1 h w` would only retain `h`
and would not yield this bound.

The project concerns universal equality in the free quandle. It does not
silently add relations of a knot presentation. It also does not equate
expression minimization with shortest equational-proof length.

## 3. Structural results

### 3.1 A lower bound with a complete equality characterization

The vector underlying `B` can be computed syntactically. Follow the output's
left spine. A signed action with right-operand head `x != h` adds `+/- e_x`;
an action whose right head is `h` adds zero. Thus each operation contributes at
most one unit of norm.

Every tree has at least `B` operations, and every DAG has at least `B`
operation vertices plus `r` essential variable vertices. Moreover,

\[
\min\operatorname{ops}_{\rm tree}(q)=B
\quad\Longleftrightarrow\quad L=B
\quad\Longleftrightarrow\quad
\min\operatorname{nodes}_{\rm DAG}(q)=B+r.
\]

The condition `L=B` says that the canonical word contains no head letter and
uses at most one sign of each other generator. For this entire class,

\[
\operatorname{QMIN}_{\rm tree}(q)=2L+1,\qquad
\operatorname{QMIN}_{\rm DAG}(q)=L+r.
\]

The converse for DAGs is substantive: if all operation vertices are needed on
the left spine, then every operation vertex has head `h`. Reusing one as a
right controller would contribute zero to the norm. Equality in the bound
therefore forces every controller to be a variable, with no sign cancellation.

Recognition is polynomial using compressed reduction, because `L` can be read
without expanding `w`. If the condition holds, `L=B` is bounded by the input's
left-spine length, so an optimal explicit witness is also polynomial in input
size.

For example, `b^-N a b^N`, with `N != 0`, has exact tree size `2|N|+1` and exact
DAG size `|N|+2`. A multiplication SLP can describe `b^N` with logarithmic
size, but a quandle term computing this conjugate still requires `|N|` actions.
Consequently the direct positive-word encoding does not preserve shortest
grammar or addition-chain costs. This rules out that reduction attempt, not
all possible reductions from those problems.

### 3.2 A sharp tree excess bound

For a tree candidate with `m` operations, let `delta=m-B`. Then

\[
\boxed{L\le B+2^{\delta+1}-2.}
\]

Equivalently,

\[
m\ge B+\lceil\log_2(L-B+2)\rceil-1.
\]

The underlying exact cost accounting is

\[
m-B=z+2C+R,
\]

where `z` counts left-spine actions with right head `h`, `C` counts pairs of
oppositely signed spine actions in each other coordinate, and `R` is the
total operation count inside the right-operand subtrees. The latter term is
what ordinary unit-cost quandle action metrics do not charge.

For the length bound, write a candidate as signed actions by its right
subtrees. A controller with `a` internal operations has group length at most
`2^(a+1)-1`. The controller budgets sum to `R <= delta`; superadditivity of
`2^(a+1)-2` then gives the displayed inequality.

The bound is sharp for every `B>=1` and `delta>=0`, over three generators. Set
`T_0=b`, `T_(j+1)=a ▷ T_j`, take `c ▷ T_delta`, and append `B-1` actions by
`head(T_delta)`. Its exact minimum is `B+delta` operations and its canonical
tail has length `B+2^(delta+1)-2`.

The implementation takes the maximum with the old support and logarithmic
length bounds. The excess bound is sometimes stronger, but does not dominate
the old length bound for all inputs.

### 3.3 An additional exactly solved class

The following criterion completely solves tree minimization when `L-B<=2`:

| Difference | Exact minimum operations |
|---|---:|
| `L-B=0` | `B` |
| `L-B=1` | `B+1` |
| `L-B=2` and some consecutive triple has inverse outer letters | `B+1` |
| `L-B=2` and no such triple exists | `B+2` |

An inverse-outer-letter triple `p^-epsilon k^sigma p^epsilon` can be replaced
by one action of sign `sigma` using the one-operation controller
`k ▷^epsilon p`. Necessity follows because a one-operation excess leaves
room for exactly one nontrivial controller and permits no cancellation if
the target length is `B+2`.

This gives a linear scan of the explicit canonical word and an optimum
constructor, implemented independently in `structure/structural_bounds.py`.
It also solves the entire decision case `m<=B+1`: larger differences are
excluded by the excess bound. All 641 applicable classes in the two exhaustive
datasets agree with the criterion and the constructed witness cost.

### 3.4 Why the tree argument does not extend to DAG cost

For distinct `a,b,c` and integer `j>=1`, set

\[
A_j=b^{-j}ab^j,\qquad U_j=A_j\triangleright(c\triangleright A_j).
\]

Sharing the already computed `A_j` gives `j+2` operation vertices and three
variable vertices. The canonical tail is

\[
w_j=b^j c b^{-j}a b^j,
\]

so `L=3j+2`, `B=j+1`, and `r=3`. The strict DAG lower bound outside `L=B`
proves the exact optimum `j+5` vertices.

Thus the DAG operation excess is always one while `L-B=2j+1` is unbounded.
There can be no general DAG bound of the form `L <= B+f(delta)` independent
of `B`. The tree excess theorem and resulting algorithm must not be advertised
as a DAG-minimization result.

## 4. The new algorithm

Suppose a tree with at most `m=B+delta` operations exists. Its left spine has
at least `B` actions. The total internal operations of all attached right
subtrees are therefore at most `delta`. Every controller can be drawn from
the finite dictionary of terms with at most `delta` operations over `E`.

The procedure is:

1. Compute a compressed canonical form, `B`, `L` and essential support.
2. Reject if a proven lower bound exceeds `m`; in particular reject when
   `L>B+2^(delta+1)-2` before any expansion of the canonical tail.
3. Enumerate controllers of at most `delta` operations and retain their exact
   signed group words with cost `1+controller_operations`.
4. Build a weighted automaton accepting a head power followed by controller
   products. Saturate paths that freely reduce to the identity, using
   min-plus composition and inverse-letter wrapping.
5. Read the surviving target word with weighted dynamic programming. Recover
   a complete tree and verify its cost and value with an independent evaluator.

There are at most `f(delta) r^(delta+1)` dictionary words and automaton states,
up to another factor depending only on `delta`. Saturation is polynomial in
that automaton's size and `m`, with all costs capped at `m`. Also `B<=n`,
`m<=n+delta`, and the length filter ensures `L<=n+2^(delta+1)`. Therefore the
algorithm is XP in `delta` and FPT in `(delta,r)`. With a fixed alphabet, `r`
is fixed, giving FPT in `delta` alone.

In plain terms, the difficult search is controlled by the work permitted
above the lower bound, even when the target already requires a long chain
of unavoidable actions. This is a different parameterization from the
baseline's FPT theorem in the entire requested output size.

The exact prototype has operational work, state and expansion caps. A cap
produces `unknown`, never a spurious NO. It first tries smaller controller
dictionaries, allowing a verified witness to terminate the search early.
The implementation is deliberately straightforward and is not an optimized
industrial minimizer.

For instance, the target `a ▷ (b ▷ (b ▷ a))` has `L=6`, `B=1`, and exact
minimum three operations. The solver reconstructs a verified 7-node tree at
budget three. The target `a ▷ ((b ▷ a) ▷ a)` has `L=3`, `B=1`; all numeric
lower bounds permit budget two, but the complete controller search correctly
rejects it. Its exact minimum is three operations.

## 5. QEQ now has an executable compressed backend

The earlier package cited polynomial compressed free-group algorithms but its
Python evaluator expanded words. `equality/compressed.py` closes that gap:

* Deterministic block/pair recompression decides equality of SLP strings.
* Exact compressed longest-common-prefix queries identify boundary cancellation.
* Bottom-up reduction returns an SLP for the freely reduced group word.
* The faithful quandle translation then decides QEQ for tree or DAG input.

No probabilistic fingerprint is used. Ordinary dictionary hashes only index
objects whose keys are compared exactly. The decision routines do not call
the separately bounded diagnostic expansion method.

The implementation analysis proves polynomial grammar growth: nonterminal
reference occurrences never increase, each exposure phase adds only a constant
number of terminals per occurrence, and a deterministic partition removes at
least one quarter of the weighted adjacent unequal pairs per phase. Free
reduction creates polynomially many shared slices of bounded height.

This is an implementation and written analysis of known methods. Polynomial
compressed equality is not claimed as a new theorem here. Neither the full
backend nor its implementation-specific complexity proof is Lean-certified.

The no-expansion benchmark includes an actual 108-node quandle DAG equality
whose left group word would have length `2^101+3`; it uses 436 SLP vertices
after reduction and ran in approximately 0.13 seconds in the initial run.
Equal and unequal Thue–Morse words of length `2^100` also pass exact checks.
These measurements establish behavior on those cases, not asymptotic bounds.

## 6. Equality remains hard after fixed nilpotent observations disappear

For every fixed nilpotency class `c>=1`, the existing monotone-circuit
reduction can produce a two-generator quandle DAG `T` with head `a` such that

\[
T=a\quad\Longleftrightarrow\quad\text{the circuit evaluates to true},
\]

while simultaneously

\[
G(T)a^{-1}\in\gamma_{c+1}F(a,b).
\]

Thus `T` and `a` agree under every assignment into the conjugation quandle of
every group of nilpotency class at most `c`. Deciding their free-quandle
equality still captures all of P under logspace reductions. The corresponding
threshold-one QMIN question is the same, since a one-node representative must
be the head `a`.

Here is the padding step. For the circuit's equal-head pair `(q,r)`, let
`d=G(q)G(r)^-1`. Introduce a fresh generator `p` and replace the pair by

\[
q'=(p\triangleright q)\triangleleft r,\qquad r'=p.
\]

The new difference is `d'=d^-1 p d p^-1`. It is trivial exactly when `d` is
trivial, because `p` lies in a fresh free factor. If `d` is in `gamma_j`, the
new difference lies in `gamma_(j+1)`. Start with `d` in `gamma_2`, use
`max(0,c-2)` wrappers, then the baseline injective two-generator substitution
and equality detector. The final detector adds one more commutator. This is
a constant overhead for each fixed `c` and preserves logspace construction.

All resulting instances have `B=0`. The theorem is about bounded nilpotent
conjugation observations. It does not assert that every knot invariant fails,
or that increasing the quotient class with input size cannot help.

The exact truncated Magnus-series audit checked 32 circuits in classes 1–5,
giving 160 successful checks; 90 were unequal free-quandle cases with matching
truncated observations. This is regression evidence, separate from the written
lower-central-series argument. The full reduction is not machine formalized.

## 7. Prior-art assessment

The search covered exact quandle-term minimization phrases, compressed word
problems, free reductive quandles, quandle metrics, shortest conjugation
expressions, cancellation norms, weighted cancellation automata and proposed
addition-chain/grammar reductions. Search records, access limitations and
source assessments are included in the `hardness`, `equality`, `structure`
and preserved baseline directories.

| Primary source | What is established and how it relates |
|---|---|
| Jedlička, Pilitowska, Zamojska-Dzienio, *Free medial quandles*, Prop. 4.4 and Thm. 4.7, [arXiv:1512.06275](https://arxiv.org/pdf/1512.06275) | The free 2-reductive quotient underlying the vector is known. Operand reversal and a coordinate change identify it with this invariant. |
| Kędra, *On the geometry and bounded cohomology of racks and quandles*, [arXiv:2302.02760](https://arxiv.org/pdf/2302.02760), published 2024 | Quandle action metrics, linear generator-power examples and abelianization lower bounds are close antecedents. They do not recursively charge controller construction. |
| Iwamoto, Kai, Kodama, *Metrics for quandles*, [arXiv:2505.07535v2](https://arxiv.org/html/2505.07535v2), August 2026 | Studies inner and displacement Schreier metrics, further context for distinguishing algebraic distance from recursive term cost. |
| Brandenbursky, Gal, Kędra, Marcinkowski, *The cancellation norm and the geometry of bi-invariant word metrics*, [DOI 10.1017/S0017089515000129](https://doi.org/10.1017/S0017089515000129), 2016 | Gives a cubic-time norm algorithm for explicit free-group words. Arbitrary conjugators are uncharged; our controller cost is `1+ops(controller)`. |
| Benois–Sakarovitch, *On the Complexity of Some Extended Word Problems Defined by Cancellation Rules*, [DOI 10.1016/0020-0190(86)90087-6](https://doi.org/10.1016/0020-0190(86)90087-6), 1986 | Classical cancellation saturation. The bounded weighted adaptation is proved explicitly in this package. |
| Reps, Schwoon, Jha, *Weighted Pushdown Systems and their Application to Interprocedural Dataflow Analysis*, [author PDF](https://research.cs.wisc.edu/wpis/papers/sas03.pdf), 2003 | Established weighted path/saturation machinery; no claim of inventing weighted automata is made. |
| Jeż, *Recompression of SLPs*, [CPM 2017](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.CPM.2017.2) | Known compressed-string recompression architecture used by the backend. |
| Schleimer, *Polynomial-time word problems*, [arXiv:math/0608563](https://arxiv.org/html/math/0608563v1), Thms. 2.9, 3.3 and 3.5 | Compressed longest common prefixes and free reduction, attributing the latter to Lohrey. |
| König–Lohrey, *Evaluating Matrix Circuits*, [arXiv:1502.03540](https://arxiv.org/pdf/1502.03540) | Fixed finitely generated nilpotent-group compressed equality is in DET, contained in NC2. Our promise theorem concerns equality in the free quandle after these quotient observations agree. |
| Downey, Leong, Sethi, *Computing Sequences with Addition Chains*, [DOI 10.1137/0210047](https://doi.org/10.1137/0210047), 1981 | The NP-completeness result is for multiple-target addition sequences; it cannot be cited as single-target addition-chain NP-completeness. |

McGrail et al.'s SYNASC 2018 convergent quandle rewriting system is also a
direct predecessor for normalization under the same two-operation signature;
it is discussed in the preserved baseline and hardness report. A canonical
rewrite normal form need not minimize tree or DAG cost.

The exact excess theorem, its controller reduction, sharp bound and
fixed-nilpotency promise formulation were not located as stated. The
appropriate description is **candidate contributions with proved statements
in this report, but novelty unconfirmed**. These results require specialist
review and a fuller bibliographic check before a priority claim.

## 8. Verification record

The complete reproduction run passed on Python 3.12 and Lean 4.19.0:

* **49 Python unittest methods**, including the 25 preserved baseline tests.
* **78 Lean theorem declarations** across three files, including 19 new
  structural declarations. Their axiom audits found no `sorryAx`.
* **2,245** independently brute-checked weighted-language target costs.
* **160** exact truncated-Magnus/circuit checks.
* **16** compressed no-expansion benchmark cases.
* All **40** files covered by the baseline's original manifest remained
  byte-for-byte unchanged.

The backend suite includes all 5,461 signed words of length at most six,
600 random SLPs with 18,000 string and 18,000 group comparisons, 200 random
quandle DAGs, and skew grammar depth 2,500. The structural suite covers 1,042
binary and 1,335 ternary minimum classes, 4,761 small raw DAGs, the sharp
tree family and the DAG counterfamily. The integration suite tests exact
small minima, compressed canonical data and 80 Boolean-circuit reductions.

These counts describe finite checks. They do not convert the written
complexity theorems into machine proofs. The Lean scope is weighted invariance,
syntactic cost/support reasoning, coherent-comb optimality and numerical
length estimates. The free-group completeness bridge, complete QEQ algorithm,
full XP/FPT theorem, DAG characterization and complexity reductions remain
outside the formalized core.

## 9. Result ledger and remaining research

| Claim | Status |
|---|---|
| Free QEQ in P, including DAG input | Established via known compressed methods; now implemented |
| QEQ-DAG P-complete over two generators | Prior-round written reduction retained and tested; novelty not claimed |
| Threshold-one QMIN equivalent to QEQ | Prior-round result retained; syntactic parts formalized |
| Matched-format general QMIN in NP, FPT in total output size | Prior-round written upper bounds retained |
| Exact coherent tree/DAG minima | Written proof; coherent tree sufficiency has Lean support |
| Sharp tree excess inequality | Written proof; numerical/syntactic core checked in Lean |
| Exact tree minimum when L-B<=2 | Written proof and exhaustive finite checks |
| XP in excess; fixed-rank and combined-parameter FPT | Written proof, implementation, independent audits; not fully mechanized |
| DAG extension of the tree length filter | Refuted by an exact infinite counterfamily |
| Fixed-nilpotency promise QEQ/threshold-one hardness | Written proof plus exact regression checks |
| General free-quandle QMIN NP-hardness or NP-completeness | Not established |
| Unrestricted-rank FPT in excess alone | Not established |
| DAG minimization FPT in excess | Not established; the present tree proof fails |
| Universally shortest equational proofs or lambda programs | Not a result of this package |

The earlier NP bound must be read with its encoding condition: input and
candidate formats match, or a polynomial candidate-size cap is justified.
It is not automatically an NP statement for arbitrary binary thresholds with
DAG input and tree output.

The strongest next formal task is to mechanize the controller-budget lemma
together with weighted cancellation-language recognition and the compressed
free-quandle bridge. The strongest next complexity tasks are the growing-rank
excess parameter and a distinct method for shared-candidate minimization.
Any NP-hardness attempt must preserve recursive construction cost in both
directions; the positive-word and repeated-power encodings have now been
ruled out for that purpose. The current evidence does not settle whether
general QMIN is polynomial-time solvable or NP-hard.
