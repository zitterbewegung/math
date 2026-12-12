# Regina knot-filter pilot

This experiment measures discrimination and query cost for exact knot invariants on all 2,977 nontrivial prime knots with 3–12 crossings in Regina's census. It also checks robustness under two seeded diagram perturbations per knot.

## Reproduce

Requires Python 3.12 with the dependencies below.

```bash
python -m pip install -r requirements.txt
python benchmark.py --output results
python recheck.py
```

The program downloads the 56,782-byte 3–12 crossing census archive if missing. The executed run used SHA-256 b15b948460d168a095089c089ac360250663ffd108992fececfacf960d772639. The original archive is not bundled. Every imported knot has a census name, DT name, a lossless Jenkins diagram, exact invariant values and measured times in the results.

A short installation check is available through `python benchmark.py --limit 20 --output smoke`. It has no 12-crossing holdout and cannot assess generalization.

## Computations

- Alexander polynomial with sign normalized by its value at 1 and initial zero coefficients removed.
- Exact Smith normal form of the Fox coloring matrix.
- Dihedral counts at n = 3, 4, 5, 7, 11, 13, 17 derived from the same Smith form.
- Jones and HOMFLY-PT polynomials, each normalized over the original and reflected diagram.
- Two deterministic variants per root, using one R1 insertion and up to two R2 insertions and two R3 rearrangements.
- Replay of every successful local move using exact before/after Jenkins states.
- Recalculation and comparison of every invariant for every variant.
- A diagnostic run of Regina's existing simplifier on each variant.

For Smith diagonal d_1,...,d_r including zero entries, the coloring count is the product of gcd(n,d_i), with gcd(n,0)=n. Thus one decomposition yields every dihedral modulus. Unit factors can be removed from the fingerprint. This handles noncyclic coloring groups. The formula n*gcd(n,D) from the small paper figure needs a cyclic reduced coloring group.

## Evaluation conventions

The census identifies knot types up to reversal and mirror. Each Jones and HOMFLY value is independently minimized over reflection, which is invariant but may lose information relative to a joint reflection normalization. Regina's diagram signatures are used only for exact diagram matching in the simplification diagnostic.

This pilot covers Alexander/coloring stages and added Jones/HOMFLY stages. The classical signature stage from the earlier figure is unmeasured because the installed Regina binding does not provide it. These results therefore do not measure the discrimination of that entire earlier fingerprint.

Singleton counts describe uniqueness within the chosen finite census. They require a census-membership promise for identification. Different invariant values certify distinctness. Equal values return candidate buckets. The program generates certificates only for its known equivalence-preserving perturbations.

The training set consists of root knots through 11 crossings. The 12-crossing roots and every descendant of those roots are held out. The learned policy is the cheapest of 24 global feature orders under measured training costs. It is a simple data-selected order. It does not learn a per-bucket policy or new invariant. The final recheck evaluates both frozen orders against the full 2,977-knot reference index. It performs three repetitions and alternates the policy order across successive queries and repetitions. Timing comparisons describe this local machine and input distribution.

Timings discard Regina's computed-property caches for each feature. They include diagram copies and reflection normalization. Reference-index construction and disk I/O are outside the heldout query timers. The base feature measurements and perturbed query timings refer to different diagram distributions, whose effect is visible in the results.

The generated diagrams are short random inflations. They provide exact equivalence labels and implementation checks. Hard simplification instances require more extensive mixing and a separate benchmark. Regina's simplifier makes internal random choices, so simplifier diagnostic counts can vary on rerun.

## Files

- `benchmark.py` downloads/imports the census, measures invariants, selects and evaluates the test order.
- `coloring.py` implements exact Fox coloring matrices and Smith counts.
- `perturb.py` generates and replays Reidemeister histories.
- `recheck.py` binds every stored history to its final diagram and performs three interleaved heldout query timing passes.
- `results/knots.jsonl` contains root features, diagrams and timings.
- `results/variants.jsonl` contains derived diagrams, all move histories, features and timings.
- `results/simplification.jsonl` contains simplifier diagnostics.
- `results/summary.json` contains collision classes and experiment summaries.
- `REPORT.md` presents the executed results and proposed followup experiments.
- `PRIOR_ART.md` identifies closely related work.

## Extending the experiment

1. Add the published 26-quandle panel and compare its costs with the present stages.
2. Choose a next invariant within each unresolved candidate bucket using separation per measured cost.
3. Use an untouched 13-crossing sample and family-based holdouts after freezing the policy.
4. Build mixed, longer Reidemeister trajectories and train move priorities against Regina's existing simplifier. Require replayed moves for every equivalence claim.
5. Preserve an unresolved output when the invariant panel or search budget cannot decide a case.

This is a reproducible algorithm-engineering experiment. The search and invariant primitives have established prior art.
