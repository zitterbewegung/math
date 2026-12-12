# Cumulative prime knot census through 13 crossings

The input is one conventional table entry for every nontrivial prime knot at crossings 3 through 13, with mirrors and reversals represented according to the knot table convention. The ordered names, signed numerical Dowker–Thistlethwaite diagrams, first listed braids and source digest appear in `manifest.json`. Its source is the `database-knotinfo` 2026.11.2 complete CSV. The parser uses only the name, crossing number, DT notation and braid notation. The 12,965 rows include all 9,988 thirteen-crossing entries. [KnotInfo](https://knotinfo.org/)

For a degree d the invariant is the multiset of integral first homology groups over all connected d-sheeted unbranched covers of the exterior. Multiplicity counts conjugacy classes of index-d subgroups. The primary calculation reconstructs a diagram in Regina from the signed DT data, obtains its Wirtinger group and enumerates these subgroups. The abelianization of each subgroup is stored in invariant-factor form with zero entries denoting free cyclic summands. Changing the chirality convention for a DT representative preserves this invariant.

The cumulative partition starts with every catalog row together. At each next degree, computations are needed only for rows that share all earlier spectra with another row. An earlier singleton stays a singleton at every later stage. The journal `spectra.jsonl` contains the complete tested histograms, and `summary.json` records the partition after each degree. The d≤6 collision was 13a_1461 and 13n_1579. Degree seven distinguished the pair. For a query outside the census, a singleton fingerprint remains a candidate for a separate isotopy verification.

The `audit` mode replays the ledger using each table entry's independent braid field. Through degree six, it reconstructs crossing equations, enumerates all transitive meridional symmetric-group actions up to conjugacy, and computes integer Smith forms of lifted relations. Degree-seven braid replay uses Regina's native subgroup routine on the independently constructed braid presentation. A third skeleton-to-triangulation/low-index comparison on the exceptional pair is recorded in `../higher/census_witness13.json`. All 8,711 available earlier spectra from the original through-12 braid calculation matched the fresh DT calculation.

From the extracted project root, use Python with Regina 7.4.1 and SymPy 1.14.0.

```sh
python extension13/census/run.py extract --csv /path/to/knotinfo_data_complete.csv
python extension13/census/run.py census --workers 3
python extension13/census/run.py audit --workers 4
```

The two journals resume completed work. The last incomplete JSON line of an interrupted run is discarded on restart. For an independent recomputation from scratch, use a clean output folder by copying this project and omitting the two journals in that copy. Timings marked as session times measure newly computed records in that particular invocation.

## Through 14 and 15

The higher-census runner imports the fixed thirteen-crossing spectra and signed diagrams, adds DT codes from the versioned `snappy-15-knots` 1.2.1 SQLite table and keeps every higher spectrum in a resumable SQLite database. The package's precomputed manifold invariants and triangulations are unused. The native computation uses integral group abelianization for each connected cover. The lower-degree batch shares each freshly constructed group across degrees 2, 3 and 4; partitioning at each degree uses only the required spectra. More expensive degrees are computed only inside unresolved groups. [SnapPy census documentation](https://snappy.computop.org/censuses.html) · [Regina group API](https://regina-normal.github.io/engine-docs/classregina_1_1GroupPresentation.html)

```sh
python extension13/census/higher/full.py --max-cross 14 --max-degree 7 --workers 5 --timeout 90
python extension13/census/higher/full.py --max-cross 15 --max-degree 8 --workers 7 --timeout 120
```

The higher journal stores each canonical spectrum once in `sigs`. The `d2` through `d8` columns of `knots` refer to these spectrum IDs. A null means that the individual spectrum was not computed, typically because the knot had already separated. The `data` field holds the exact sorted `[invariant_factors, multiplicity]` pairs.

A reported timeout preserves the full earlier bucket without claiming that the missing spectrum equals anything. In this case a remaining collision count is a conservative upper bound; the per-panel `exact_through_this_degree` flag records whether every earlier distinction in that panel was fully assessed. Increasing the per-job limit and rerunning reuses the successful records.

The fourteen-crossing calculation leaves exactly 13 ties through degree six. Each is a pair. All split by degree seven. The earlier run that hit one timeout is preserved in `higher/cumulative_14_initial.json`. The missing spectrum for 14n_3137 is recorded alongside 14n_3782 in `../higher/census_witness14.json`; both were reconstructed using Regina and triangulated SnapPy covers. `higher/import_witness.py` checks both literal input diagrams and all preexisting spectra before inserting the independently checked missing entry. Rerunning the partition then gives 59,937 singletons. The compiled meridional-action checker in `../fast/` independently reproduced the 26 deepest endpoint spectra.

`higher/double_audit.py` checks every degree-two spectrum directly from the DT traversal using the reduced integral Fox-coloring matrix. A crossing contributes coefficients +2 on its over-arc and −1 on each incident under-arc. Its reduced Smith form gives the double branched cover torsion, and adding a free cyclic factor gives the unbranched double-cover homology. This provides a second calculation independent of group-presentation simplification and low-index enumeration. [Fox coloring and double covers](https://msp.org/agt/2025/25-4/agt-v25-n4-p06-s.pdf)

A separate stratified check in `higher/sample_replay.py` feeds the published HT DT code and its planar embedding bits to Spherogram, builds a PD exterior using SnapPy with hyperbolic structures disabled, enumerates connected covers via low_index, and compares their integer homology groups. Exact results and any wall-time-limited incompletions are reported separately.

## Final cumulative results

| Degrees through | Profiles among 313,230 rows | Singleton names | Tied unordered pairs |
| ---: | ---: | ---: | ---: |
| 2 | 1,101 | 59 | 98,339,226 |
| 3 | 73,025 | 31,684 | 2,624,122 |
| 4 | 168,238 | 133,370 | 1,495,430 |
| 5 | 302,677 | 294,933 | 16,436 |
| 6 | 313,140 | 313,053 | 94 |
| 7 | 313,230 | 313,230 | 0 |

The least sufficient cutoff was seven for each of the cumulative catalogues through 13, 14 and 15 crossings. At 15 crossings the six-degree partition left 85 two-row buckets, one three-row bucket and one four-row bucket. These contained 177 distinct endpoints. Degree-seven cover counts alone separated 89 of their 94 tied pairs. The other five had equal cover counts and different homology groups. The names and counts are in `higher/final_audit.json`.

The frozen primary database contains 1,138,024 exact knot-degree histograms, including 313,230 for each of degrees 2, 3 and 4, 179,860 for degree 5, 18,297 for degree 6 and 177 for degree 7. The default base batch used Regina. The fourteen-crossing prefix used native Regina subgroup enumeration together with the one externally replayed replacement described above. In the fifteen-crossing pass, 15,479 new degree-six rows and 151 new degree-seven rows used the compiled meridional-action enumerator and integral Smith form in `../fast/`. Previously completed results supplied the other deep rows. Datasets, cost settings and backend details appear in `higher/cumulative_15_prefast.json`, `higher/cumulative_15.json` and `higher/imports.jsonl`.

The fifteen-crossing run used 331.26 s for the new joint d2–4 batch and 125.17 s for its new d5 computations. Switching to the compiled backend after saving that checkpoint took 35.78 s for the 15,479 additional d6 rows and 5.78 s for the 151 additional d7 rows on the measured machine. The first pass used seven workers and the deep pass used eight. These are elapsed times for newly computed records in the indicated sessions. Read the early timings in `cumulative_15_prefast.json`: on a resumed run, completed degrees naturally report zero new jobs. Verification, package preparation, and prefix runs have their own timings.

The following commands select the measured fast degree-six backend and verify the archived partitions. The source-only accelerator requires a C++ compiler and python-flint. Its generated binary and lookup caches can be recreated. Degrees seven and eight use the compiled high-degree path when present. With no C++ backend the runner uses native Regina at those degrees.

```sh
python extension13/census/higher/full.py --max-cross 15 --max-degree 8 --workers 8 --timeout 120 --fast-six
python extension13/census/higher/final_audit.py
python extension13/census/higher/double_audit.py --crossings 15
python extension13/census/higher/sample_replay.py --cross 15
```

`final_audit.py` independently traverses the database, checks histogram encoding and invariant-factor divisibility, verifies every required degree and recomputes every published partition on each of the three cumulative scopes. The double-cover audit reconstructed all 313,230 degree-two homologies. For a further check on degree three, transitive three-sheet actions are either cyclic or have dihedral monodromy. Surjective dihedral actions correspond to nonconstant Fox 3-colorings, modulo the six permutations of the sheets. If the reduced double-cover torsion has mod-3 dimension r, there must be exactly 1 + (3ʳ − 1)/2 connected three-sheet covers. The partition audit checks this count for each catalog entry.

Independent corroboration at deeper degrees has different scopes. The entire thirteen-crossing adaptive ledger was replayed from the braid inputs. All 26 fourteen-crossing decision endpoints were also checked by both compiled algebra and a separate PD/triangulation calculation. The fifteen-crossing native and triangulated secondary audits record their per-endpoint outcomes in `../fast/` and `../higher/`, respectively. A structural partition verification or a cover-count agreement alone establishes fewer facts than replaying a complete integral-homology histogram.

The terminal release gate passed at 2026-11-28 05:15:14 UTC. An independent NumPy calculation from literal planar diagrams reproduced all 177 degree-seven cover counts. Those counts independently separated 89 pairs. Independently reproduced full homology spectra on both endpoints separated the five equal-count pairs. The optional frozen full-homology audits corroborated 148 of the 177 terminal endpoint spectra, including both endpoints of 68 pairs. All 94 final distinctions were independently checked, with zero disagreements. `higher/release_gate.json` lists the independent reason and its numerical evidence for every pair; `higher/deep_replay.json` identifies the corroboration routes by endpoint. The audit can be re-run with `python extension13/census/higher/release_gate.py`.
