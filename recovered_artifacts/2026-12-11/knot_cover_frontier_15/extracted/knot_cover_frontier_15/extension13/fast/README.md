# Meridional enumeration of connected finite covers

For a signed numerical DT diagram, `spectrum(dt, d)` returns the same multiset format used by the cumulative census. The implementation supports degrees 2–8. It uses Regina to reconstruct the oriented planar diagram and uses no Regina subgroup enumerator, census names, stored polynomial data or hyperbolic structure. It requires Python 3.11+, Regina 7.4.1, python-flint 0.9.0, a C++17 compiler and a Unix-like system. The Linux worker arranges for a timed-out Python supervisor to terminate its native child.

## Exact calculation

Following the oriented diagram, the Python code cuts the component at every undercrossing. The incoming and outgoing under-arcs and over-arc give the usual signed Wirtinger relation. A set of seed arcs is chosen from which all remaining meridians can be expressed by conjugation. Each propagation removes a generator using its single defining relation. Remaining relations are checked as soon as all three of their arc values are known.

Every meridian has the same conjugacy class in the knot group. The C++ program tries every nontrivial permutation conjugacy class in the degree-d symmetric group. It fixes the first seed to the lexicographically least representative. For each following seed, it takes the least permutation in each orbit under the simultaneous conjugation stabilizer of the seeds already assigned. This exhausts the action tuples up to a common relabeling of sheets, exactly once. Under the right-action convention, the conjugation table for a positive relation encodes the function s ↦ a⁻¹(b(a(s))). Negative relations use the inverse of the over-arc permutation. A full assignment is reported only when every crossing relation holds and the generated permutation group acts transitively on the sheets. Trivial meridional images have no transitive action in these degrees.

For each action the Python code constructs the edge and relator matrices of its lifted presentation complex. It collapses a spanning tree of the covering graph, verifies each relator on every sheet and computes the integer Smith normal form using FLINT. The cokernel gives the subgroup abelianization. Identical groups arising from distinct action orbits contribute their multiplicities.

## Usage

From the project root, the following code queries a literal DT diagram.

```python
from extension13.fast.fast import spectrum

dt = [4, 6, 2]
histogram = spectrum(dt, 7)
print(histogram)
```

The program compiles `monodromy.cpp` locally when needed. The degree 6, 7 and 8 precomputed permutation tables occupy approximately 0.14, 5.1 and 256 MiB, respectively. Their input is only the symmetric group, so many processes may share them. Compilation and table generation are serialized using advisory locks and install completed files atomically. Generated tables are checked against their dimensions and, on little-endian platforms, a fixed SHA-256. The calculation can be reproduced from the included source without shipping generated native executables or permutation tables.

```sh
python extension13/fast/bench.py
python extension13/fast/validate.py extension13/census/higher/ties_d6_through14.json 7 /tmp/d7-audit.jsonl
python extension13/fast/check_d8.py
```

The benchmark draws 30 rows with existing degree-six spectra from the fourteen-crossing cohort using seed 948281. It alternates the order of its two methods and compares every spectrum to the stored entry. The degree-seven audit distinguishes the finite-cover methods by reconstructing all 26 spectra used to resolve the through-14 degree-six collisions. The degree-eight smoke check compares three exact spectra with native subgroup enumeration directly on Regina's unrotated Wirtinger groups.

Finite-cover homology and enumerating index-d subgroups by transitive permutation representations are established methods. The implementation uses a generating set of diagram meridians to constrain the assignment alphabet and quotient by relabeling early. [Regina group API](https://regina-normal.github.io/engine-docs/classregina_1_1GroupPresentation.html) · [Gardam, *Profinite Rigidity in the SnapPea Census*](https://doi.org/10.1080/10586458.2019.1577766)

For the follow-up fifteen-crossing tests, `validate15.py` draws fifty entries from the fifteen-crossing knots that remain in non-singleton buckets of the cumulative degree-five partition. It checks their degree-six multisets with both the meridional and native methods. `audit_last_degree.py` separately sends every member of the complete cumulative degree-six collision sets to independent native Regina enumeration at degree seven. It attempts even basepoint rotations first, odd rotations and mirror presentations on timeouts, then fundamental groups of triangulated complements. A successful comparison requires equality of all multiplicities and abelian groups. Each process has a time limit, and the JSONL output records completed comparisons and any timeouts.

```sh
python extension13/fast/validate15.py
python extension13/fast/audit_last_degree.py --workers 5 --seconds 12
```

The optional native replay was frozen after all terminal inequalities had independent evidence in the combined audits. Native Regina completed 140 out of 177 full spectra with zero disagreements. Each of the remaining 37 endpoints had an individual native timeout. All 177 received a first attempt. The frozen per-name outcomes and ledger digest are in `through15_native_d7.json`. Regenerate this summary without starting additional work with `python extension13/fast/freeze_audit.py`.
