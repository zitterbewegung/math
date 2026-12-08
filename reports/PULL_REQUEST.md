This release integrates the supplied daBook archive into the existing repository,
retaining its Apache-2.0 license, original README snapshot and both Git histories.
It adds a maintained index of 40 stable claims, two written proof manuscripts,
verbatim research sources, correction history and repeatable ingestion guidance.

## Research inventory

| ID | Family |
|---|---|
| F001 | Projected Segre geometry and shifted-hyperbola identities |
| F002 | Convex geometry and marked witness correspondences |
| F003 | Erdős 1061 and fixed-ratio divisor classifications |
| F004 | Erdős 886 and short divisor windows |
| F005 | Erdős 1 historical research |
| F006 | ECDLP, elliptic energy and Coppersmith reductions |
| F007 | Möbius transformations, split quadrics and rational exponential sums |
| F008 | Ulam prime sequences |

## Verification and corrections

The catalogue has 8 PROVED, 14 REPORTED_UNVERIFIED, 14 OPEN_GAP, 2 CONJECTURE,
1 COMPUTATIONAL_EVIDENCE and 1 DISPROVED entry. No FORMALLY_VERIFIED claims exist.
The three supplied mathematical tests and the vertical-section regression test pass, including all 172 subsets over
F_2, F_3, F_5 and F_7. Catalogue, dependency, local link, source hash and common
credential-pattern checks pass locally; the LaTeX overview compiles. CI is added
but has not run remotely. See reports/validation.txt for captured local results.

The singleton disproof of the unrestricted cubic shifted-hyperbola bound is
preserved, as is the distinction between ordered pairs and distinct projected
points. PS-010 now correctly describes the vertical section as a parabola
isomorphic to the affine line. Historical wording remains available.

## Source and proof limitations

The Central Findings Report is verbatim and ends mid-sentence in Section 19.8.
Full historical transcripts, several definitions/proofs and the DV-005 seed
scripts/certificates are missing. Reported results are not promoted by historical
ChatGPT proof labels. External literature reports are attributed and unverified
here; the inherited prior-art audit is dated. No novelty, refereeing, ECDLP speedup
or solution of an Erdős problem is claimed. Lean formalization remains pending.

Future inputs follow source preservation, extraction, deduplication, audit,
dependency registration, prior-art assessment, artifact creation and validation.
Corrections retain prior versions. This PR does not request automatic merging.
