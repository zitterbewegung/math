# Build a typed reversible-circuit language with checked braid rewrites

Act as a programming-language researcher and implementer. Develop, implement, and
experimentally validate a small typed reversible-circuit language based on the
exact ordered-quandle construction below. Add knot-coloring fingerprints and a
carefully scoped Regina integration as complementary applications.

Deliver working software and independently replayable certificates. Do the work,
not just a design proposal. Keep mathematical proofs, executed checks, conjectures,
and unfinished work explicitly separate. The specification is self-contained;
earlier code is not required. If earlier code is attached, inspect and preserve it,
and add the new system without deleting unrelated code.

## 1. The exact algebra to preserve

Use RIGHT self-distributivity:

    (a ▷ b) ▷ c = (a ▷ c) ▷ (b ▷ c).

The inverse operation satisfies:

    (a ▷ b) ◁ b = a = (a ◁ b) ▷ b,
    a ▷ a = a.

An inverse operation is different from reversing an SD rewrite. Do not silently
replace right SD with left SD, or assume associativity or involutivity.

The required concrete model is Q = F5 × {0,1}:

    (a,i) ≤ (b,j) iff a=b and i≤j,
    (a,i) ▷ (b,j) = (2a-b mod 5, i),
    (a,i) ◁ (b,j) = (3a-2b mod 5, i).

These are ten labels with a nontrivial partial order and DISTINCT forward/inverse
operations. Verify the poset, quandle, and joint monotonicity axioms exhaustively
and give mathematical proofs. The level bit currently has no established meaning
as crossing number, uncertainty, computational cost, or knot complexity.

Make the algebra backend extensible to other finite quandles. Check every supplied
operation table before using it. A discrete order is acceptable for additional
backends; do not silently change Q to make a desired experiment succeed.

## 2. Types and reversible semantics

Let B[q] denote the actual set {x∈Q : x≤q}; B[q] <: B[r] iff q≤r.
A wire context is a finite ordered vector of these types. Interpret contexts by
Cartesian products. Use typed circuits C : Γ ↔ Δ, with matching wire counts.

The two-wire gate and its inverse are:

    R(a,b) = (b, a ▷ b),
    R^-1(u,v) = (v ◁ u, u).

Their endpoint types are:

    R : (B[q],B[r]) ↔ (B[r],B[q ▷ r]),
    R^-1 : (B[q],B[r]) ↔ (B[r ◁ q],B[q]).

Prove these restrictions are bijections between the indicated product sets, not
merely that the untyped gate is invertible. Show that the product-order maps R
and R^-1 are monotone. Propagate exact endpoint labels through every circuit.

Provide identity, sequential composition, parallel composition, adjacent gates,
and circuit inversion. Core circuits must not discard, duplicate, create, or merge
wires. Do not mistake ordinary lambda abstraction for proof of reversibility.
An optional higher-order host language must be distinct from the reversible core.

Type widening is an inclusion and need not be onto. Keep it outside the ↔ core,
or give it a separate one-way judgment; do not insert arbitrary widening as a
reversible gate. Sequential reversible composition requires matching endpoints.

State the typing judgment, syntax, composition convention, operational semantics,
and denotational semantics precisely. Use a typed AST and a simple versioned JSON
format, plus readable source syntax or an ergonomic Python builder. Use Python
3.11+ with a small dependency footprint and a CLI. Braid generators are one-based;
generator zero is invalid. Make execution order explicit: a word is executed
left-to-right. Handle the empty circuit and zero/one-wire identities explicitly.

## 3. Checked braid rewrites

Prove and implement:

    R_i R_i^-1 ↔ identity,
    R_i^-1 R_i ↔ identity,
    R_i R_j ↔ R_j R_i                    for |i-j|≥2,
    R_i R_(i+1) R_i ↔ R_(i+1) R_i R_(i+1).

Include the inverse braid relation and far commutation for either sign. Any mixed
sign relation must be derived correctly rather than guessed. The checker must
validate every local match, position, width, sign, and typed endpoint.

Implement a small certificate verifier separately from rewrite search. A
certificate records its format version, source circuit, intended target circuit,
and explicit local steps. The verifier replays the supplied steps and checks
endpoints without calling the optimizer. Hashes may check integrity but do not
replace algebraic evidence. Malformed and unsupported certificates must fail.

Implement cancellation, commutation, and a bounded search that can expose
cancellations using braid moves. All optimizer output must pass the verifier.
Report budgets, explored states, and timeouts. Failure to find a shorter word
means unresolved, not minimal. If expansion is allowed, bound it explicitly.

Required nontrivial example, in signed-generator notation:

    [1,2,1,-2,-1,-2] → []

Use a braid relation followed by cancellations; do not merely compare truth tables.
Exhaustive finite-model equivalence is a separate diagnostic, not a braid proof.

Distinguish all of the following:

1. Equality proved by braid relations: valid in every appropriate quandle model.
2. Equal finite-model functions: may arise from additional kernel relations.
3. Isotopy of closed braids: a different equivalence relation.

Cyclic conjugation and Markov stabilization/destabilization preserve closures but
are NOT general open-circuit equivalences. Never permit them as core optimizer
steps. Strand permutations also affect the boundary interface. Equal behavior in
one finite model does not prove equal braids or equivalent knots.

## 4. Knot-coloring fingerprints

For a braid β on m strands, compute:

    Col_Q(closure(β)) = #{x∈Q^m : F_β(x)=x}.

Use unrestricted colors for this invariant. Arbitrary per-wire subtype restrictions
do not automatically yield closure invariants. Define crossing, orientation, and
closure conventions carefully, and verify component counts from the braid's
strand permutation.

Provide a bounded brute-force counter for general finite quandles. Also implement
an exact finite-field linear-algebra backend for the specified affine model.
Derive and verify the expected formula, where k is the number of link components
and M_β is the color action on F5^m:

    Col_Q(closure(β)) = 2^k * 5^dim ker(M_β-I).

Cross-check it against brute force. Explain what this reveals about the level bit:
for a fixed component count it adds no discrimination beyond the F5 coloring
count. Do not claim the partial order improves the topological invariant without
new evidence.

Add dihedral R3 and R5 backends, x▷y=2y-x mod p, with discrete order. Build vector
fingerprints from several quandles. Different counts refute equivalence under
the stated conventions; equal fingerprints do not establish equivalence or
minimum crossings. Compute collision classes rather than calling them knot classes.

Required knot tests include:

- Unknot: closure of the empty one-strand braid.
- Trefoil: closure of the two-strand braid [1,1,1].
- Figure-eight: closure of the three-strand braid [1,-2,1,-2].
- Our Q gives 10 colorings for each of these; independently reproduce this.
- R3 gives 3 for the unknot and 9 for the trefoil.
- R5 gives 5 for the unknot and 25 for the figure-eight.
- Closure counts survive conjugation and both Markov stabilization signs, although
  these operations remain forbidden as open-circuit equivalences.
- Different presentations of the same knot yield matching fingerprints.

## 5. Regina and the supporting data

Investigate and implement an optional adapter using:

    https://regina-normal.github.io/data.html
    https://regina-normal.github.io/engine-docs/classregina_1_1Link.html
    https://regina-normal.github.io/docs/link-modification.html

Read the current documentation and inspect the installed version. Do not invent
API methods or assume that a knot diagram can be converted to a braid by an
unverified Regina convenience function. If the import path requires PD/Gauss
coloring equations instead, implement and test those equations explicitly.

Start with a deterministic small sample from the 3–12 crossing classical tables;
do not download the entire census. Record source URLs, retrieval dates, file hashes,
row identifiers, and import/conversion conventions. Respect redistribution terms;
ship a downloader rather than copied data if permission is unclear.

Distinguish a diagram signature from a canonical invariant of the knot type.
Regina signatures have reflection/reversal/rotation options, and default settings
can identify distinctions we want to retain. Explicitly document those options
and the census's equivalence convention. A diagram reconstructed from a census
signature does not recover chirality or orientations that the signature omitted.
Do not label mirror-sensitive tests correctly identified using such lost data.

Regina can supply topology computations, examples, and cross-checks. Its returned
answer is not automatically an independently verified certificate. Record which
parts are trusted library computations and which are checked by our kernel.
If Regina is unavailable, deliver the complete working core, mark integration as
unexecuted, and supply an executable adapter with documented installation steps.
Never report skipped integration tests as passed. Do not call a heuristic
simplification result a proof of minimum crossing number.

## 6. Proofs, prior art, and research claims

Before novelty claims, search primary literature and official documentation. Start
with, but do not restrict the review to:

- Alagic, Jeffery, Jordan, Circuit Obfuscation Using Braids:
  https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.TQC.2014.141
- Clark, Elhamdadi, Saito, Yeatman, Quandle colorings of knots and applications:
  https://pmc.ncbi.nlm.nih.gov/articles/PMC4610146/
- Carmi and Moskovich, Tangle Machines:
  https://arxiv.org/abs/1404.2862
- Burton, The Next 350 Million Knots:
  https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.SoCG.2020.25
- Relevant work on rack/quandle braid actions, typed reversible languages,
  braided monoidal categories, and proof-producing circuit rewriting.

Give complete mathematical arguments for gate inversion, typed bijectivity,
Yang–Baxter/braid soundness, circuit composition and inversion, certificate
soundness, and the affine fingerprint formula. Distinguish claims for arbitrary
ordered quandles from claims specific to our finite model. The finite connected
quandle obstruction means a nontrivial invariant partial order cannot simply be
assumed for every backend.

Attempt machine-checked proofs of the central algebraic and certificate lemmas
in Lean or another clearly identified proof assistant. Run the checker if available.
No admitted theorem, sorry, axiom encoding the desired conclusion, or unexecuted
proof file counts as a verified result. If incomplete or blocked, report the exact
gap without blocking the executable core or inflating the claim.

Do not claim computational universality: the present color gates are linear over
F5 and the level coordinates only permute. Do not transfer universality or security
results for other braid representations to this model. Do not claim novelty for
quandles, braid actions, coloring invariants, or the existing Regina census.
Assess whether the specific typed integration and certificate design offers a
useful contribution. Consider future venues appropriate to actual results, without
restricting the work to a previously discussed submission venue.

## 7. Execution and acceptance criteria

Use deterministic exhaustive checks where feasible, plus seeded larger tests.
At minimum:

- All ten-label algebra axioms and all 100 gate input pairs.
- Braid relation on all 1,000 triples and type preservation across rewrites.
- Typed bijections on the actual downset products, including both levels.
- Circuit inversion and parallel/sequential composition.
- Invalid indices, mismatched interfaces, and attempted irreversible widening.
- Tampered certificates, especially attempts to substitute closure-only moves.
- A real rewrite exposing cancellation, with verified before/after gate counts.
- Brute-force/linear-algebra fingerprint agreement and the required knot tests.
- Exact-function equality without an accepted braid certificate, if such an
  example can be found within the declared search budget.
- Regina differential tests and fingerprint collision measurements when available.

The primary correctness question is:

    Whenever the verifier accepts C → D : Γ ↔ Δ,
    do C and D denote the same bijection from [[Γ]] to [[Δ]]?

Prove the local cases and composition argument. Tests support implementation
correctness; they do not replace that theorem. Record runtime and memory for
experiments; use modest CPU resources, bounded searches, and no paid compute.

Deliver the formal specification, complete runnable source tree, CLI examples,
certificate schema, tests, raw results, prior-art comparison, proof status, and
an honest assessment of usefulness and limitations. Include a README with exact
reproduction commands and a final ZIP containing every required project file.
Do not provide patches or partial code in place of complete files. Do not leave
mandatory core functionality as TODOs. Clearly label any optional unfinished
formalization or integration. No fabricated results and no general canonical-knot
or minimum-crossing claim without the corresponding complete algorithm and proof.
