# Exhaustive oriented Reidemeister search

The default CLI searches one move deep and returns a replayable equivalence certificate on a hit. Exhausting a user-selected depth always returns `unknown`. A separate, explicit `--theoretical-bound` mode implements the universal finite-depth algorithm. The mode has no practical resource limit of its own and can exhaust the machine’s memory almost immediately. The negative conclusion at the theoretical bound was never reached in this study.

## Bound and completeness

For connected oriented knot diagrams $D_1,D_2$ with $n=c(D_1)+c(D_2)$, write $E(t)=2^t$ and $c=10^{1,000,000}$. Coward and Lackenby prove that equivalent diagrams are connected by at most

$$B(n)=E^{\circ(c^n)}(n)$$

Reidemeister moves. The tower has **$c^n=10^{1,000,000n}$ iterations**. The theorem counts plane diagrams up to ambient planar isotopy and explicitly allows oriented links. Our search takes diagrams up to orientation-preserving sphere homeomorphism, retaining the knot orientation. Every plane move projects to such a spherical move, and changing the outer face preserves the oriented knot in the oriented three-sphere. Thus the plane bound suffices for the spherical search. [Coward and Lackenby, Theorem 1.1, p. 1](https://arxiv.org/pdf/1104.1882)

Breadth-first search visits each distinct oriented spherical diagram once. At depth $d$ a diagram has at most $c(D_1)+2d$ crossings, so the set of reachable signed words at each depth is finite. If the entire ball of radius $B(n)$ has been enumerated and the other endpoint is absent, inequivalence follows. This is a completeness statement for the abstract algorithm with unbounded storage. The utility was tested only at small depths. Python or the operating system can run out of resources vastly earlier. The program reports `unknown` for caught capacity failures. An externally killed process may return no result at all.

`at_bound` tests whether the completed breadth-first depth has reached the tower without materializing it. Applying `bit_length() - 1` to a positive integer takes its floor base-two logarithm. For integers $t>0$ and $u\geq 0$, $t\ge 2^u$ exactly when $\lfloor\log_2 t\rfloor\ge u$. The code counts how often that inverse step can be taken while remaining at least $n$, then compares this count to $10^{1,000,000 n}$ by capped exponentiation. For zero total crossings both input diagrams are the unique crossing-free knot. Small analogous towers are checked on both sides of their exact thresholds by `audit.py`.

## Move enumeration

A diagram is one cyclic word of visits, recording each crossing label, its sign and which visit is over. Together these specify the crossing rotations and the oriented strand traversal. Canonicalization changes the starting point and crossing labels. It preserves the forward traversal, over/under roles and signed sphere rotations. `faces` follows the associated half-edge rotations and verifies Euler characteristic two. These routines come from `recovery/diagram/bridge_check.py`.

* **Type I.** Delete the crossing at a monogon face. For the inverse insert two adjacent visits in each gap, with both crossing signs and both over/under orders. The crossing-free circle has one gap.
* **Type II.** A removable bigon is a two-edge face with two distinct crossings of opposite signs. One boundary edge encounters both overpasses, and the other encounters both underpasses. Deletion removes all four visits. To insert a bigon, try every ordered pair of gaps, both possible orders of the undercrossings and both signs for the first new crossing. Relabel the two new crossings in their order along the overpassing arc. If both subarcs use the same original edge, try both block orders. Keep exactly the spherical results in which the two inserted crossings bound a removable bigon. Every admissible result has a local disk move back to the original. Conversely, deleting any Reidemeister-II disk leaves exactly one of these gap patterns.
* **Type III.** Inspect both incident sides of each edge via the face enumeration. A triangular face must have three distinct vertices, three distinct edges and six distinct visits. The three traversing arcs must have zero, one and two over visits respectively, giving the lower, middle and upper strands in the move disk. Swap the two consecutive crossing visits on each of the three boundary arcs. This preserves the crossing signs and roles. Every type-III disk presents such a triangular face, and the inverse appears by the same rule on the other side.

These moves on signed sphere diagrams cover both directions. Positive certificates record all intermediate canonical words. The checker reconstructs both original braid diagrams and verifies that each recorded next diagram is produced by an allowed move from its predecessor. It does not require the BFS parent map or search parameters.

`audit.py` independently compares local neighbors against Regina 7.4. On 78 diagrams, all Regina neighbors were present. The reduced neighbor sets for types I, II removal and III agreed exactly. The Python generator additionally found 1,455 distinct same-arc type-II additions across the tested diagrams. Regina’s upward `withR2` explicitly skips same-arc moves. Each extra was checked in the reverse direction with Regina’s type-II removal. The audit uses classical `withR2` exclusively. The production search uses the Python enumeration and does not depend on Regina integer indexing. The audit also replays examples of all five directed move families and returns `unknown` at depth one on a trefoil and its mirror. [Regina, link Reidemeister moves](https://regina-normal.github.io/engine-docs/classregina_1_1Link.html)

## Relation to the fixed-link result

Lackenby’s 2026 preprint proves that for each fixed link type $K$, a polynomial $p_K(c_1)+p_K(c_2)$ bounds the moves between its diagrams. Theorem 1.4 gives an algorithm for producing $p_K$ from a diagram of $K$. Theorem 1.6 gives the explicit torus-knot choice $p_K(t)=(10^{11}t)^{299666}$. The preprint also places recognition of each fixed link in NP. These results do not give this breadth-first traversal polynomial running time. The uniform search here uses the earlier published bound. [Lackenby, Theorems 1.1, 1.4 and 1.6](https://arxiv.org/html/2602.09923v1)

```sh
python extension13/complete/reidemeister.py pair.json --depth 1
python extension13/complete/reidemeister.py pair.json --verify positive-certificate.json
python extension13/complete/audit.py
```
