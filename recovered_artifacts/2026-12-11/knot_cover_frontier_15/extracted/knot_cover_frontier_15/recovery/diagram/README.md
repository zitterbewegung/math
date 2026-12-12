# Oriented diagram certificates by strand pickup

The checker proved equivalence for all 22 positive pairs in the original 55-pair external panel. The proofs start from the literal input braids. The search returned unknown for all 33 negative pairs. A failed bridge search gives no evidence of inequivalence.

## A one-step witness

The two published presentations in the `pos-5_2` row give knot diagrams with six and nine crossings. Remove the initial two undercrossings of the canonical directed traversal of the first and the initial five undercrossings of the second. Renumbering the surviving crossings in the order of first encounter gives the following directed open diagram on both sides.

```text
O+1 U+2 U+3 O+4 U+1 O+2 U+4 O+3
```

Here O and U identify the over- and underpassing strand. Each sign is the oriented crossing sign. Closing this open diagram by an embedded underpassing arc gives one oriented knot, whichever of the two deleted arcs is used.

## Proof and proof format

1. Trace the braid from top to bottom, switching strand positions at each generator. Join each bottom position to the corresponding top position. A positive generator has the right-hand incoming strand over in the Spherogram braid view. Record both visits to each crossing, the over/under role, and the positive or negative sign. Require exactly one cycle of strand endpoints.
2. A closed code may start at any point. Its canonical form takes the lexicographically least cyclic rotation after relabeling crossings in first-visit order. The open code starts at its designated initial endpoint. Both comparisons retain traversal direction, crossing signs and over/under roles.
3. The code supplies a rotation system. With `Oo` and `Oi` denoting the outgoing and incoming overstrand darts and `Uo` and `Ui` their understrand counterparts, the counterclockwise order is `Oo Uo Oi Ui` at a positive crossing and `Oo Ui Oi Uo` at a negative crossing. The directed traversal connects the darts. The checker requires one over and one under visit per crossing with a common sign. It follows the face walks and requires Euler characteristic two for the connected closed map. A crossing-free circle represents the unknot. This also prevents a proposed virtual intermediate from linking two classical inputs.
4. Each bridge step supplies two cuts and one shared role. A cut specifies a start and number of consecutive visits of the indicated role. Delete that interval and the opposite visits to its crossings, and scan the directed remainder from the end of the cut. The checker requires identical renumbered open codes. Each open code fixes the connected, oriented ribbon graph on the sphere including both endpoints. Disk faces fill its boundary circles, so agreement gives an orientation-preserving sphere homeomorphism matching the open diagrams.
5. The erased segment projects to an embedded arc. A self-crossing would supply both an over and an under visit within it. Both sides therefore give the same overclosure or the same underclosure of the common spherical knotoid. The oriented knot is independent of the route of the closing arc. This follows by lifting the connecting arc entirely above or below the diagram and isotoping one embedded shortcut to the other with endpoints fixed. This is the standard knotoid closure construction. [Turaev, *Knotoids*, Osaka Journal of Mathematics 49 (2012), §1](https://ir.library.osaka-u.ac.jp/repo/ouka/all/10080/ojm49_01_195.pdf) · [Barbensi et al., *Double branched covers of knotoids*, §2](https://people.maths.ox.ac.uk/lackenby/1811.09121v2.pdf)

A certificate records intermediate closed Gauss words and a list of cuts between successive diagrams. The endpoints are rebuilt from the supplied braids. A visit is stored as `4*crossing_id + 2*is_over + is_positive`, with IDs starting at zero. Each move is `[[source_start, source_length], [target_start, target_length], is_over]`. All positions start at zero. A null move compares full canonical diagrams. Replay checks each step directly and does no search.

## Discovery and prior work

The search removes each maximal overpass and underpass, constructs the planar dual graph of the directed open core, and finds simple routes between the endpoint faces. It tests shortest paths and routes up to one edge longer. A bidirectional search matches the resulting closed diagrams or the open cores formed by cutting subarcs from the two frontiers. Defaults allow six search layers, sixteen new states per side per layer, and growth by at most one crossing per move. Smaller diagrams are visited first. The search is incomplete and claims only verified positive answers.

Strand pickup using shortest paths through the dual graph is established prior work. The contribution here is replay from oriented braid inputs, with explicit cut locations and full intermediate spherical diagrams for each pair. [Dunfield, Obeidin and Rudd, *Computing a Link Diagram from Its Exterior*, §8](https://doi.org/10.1007/s00454-023-00533-w) · [Spherogram pickup documentation](https://snappy.computop.org/spherogram.html)

## Results and checks

| Test | Result |
|---|---|
| Independent positive braids | 10/10 verified |
| Published four-braid positives | 12/12 verified |
| Distinct knots with tied Alexander and Jones polynomials | 0/33 obtained an equivalence witness |
| Chiral 5₂ versus its mirror and noninvertible 8₁₇ versus its reverse | Both unknown |
| Invertible 5₂ versus its reverse and amphicheiral 4₁ versus its mirror | Both verified |
| Separate Spherogram traversal of all original braid endpoints | Signed, oriented codes matched on 110/110 presentations |
| Separate reconstruction of all intermediate diagrams | Spherogram planarity, directed traversal and full knot Floer rank checks passed for all 43 |
| Tampering, input and local-move unit tests | Nine tests passed |

The 22 saved certificates contain 63 strand replacements and two direct diagram equalities. The longest has five steps. Median discovery in the single positive sweep took 7.0 ms and median immediate replay took 0.11 ms in the measured environment. All pairs in a sweep shared a process and a bounded reconnection cache. These times exclude startup. The smaller three-layer, eight-state setting found 21/22 and missed `exchange-8_14`. The original panel guided method development. Held-out and end-to-end timings, if supplied, belong to the main benchmark.

## Reproduction

Run these commands with the paths to your unmodified JSON input panels. The first command creates rows for every case, including unknowns. The second checks only saved non-null certificates, starting from the literal pair for each case ID.

```sh
python run_diagrams.py combined.json discovered.jsonl
python run_diagrams.py combined.json checked.json --replay positives.jsonl
python run_diagrams.py controls.json control-results.jsonl
python test_bridges.py
```

The solver and replay use only the Python standard library. The optional cross-check reconstructs oriented endpoints through Spherogram's braid implementation and checks every supplied intermediate with Spherogram planarity and independent knot Floer computation.

```sh
python -m pip install spherogram==2.4.1 knot_floer_homology==1.2.2
python independent_checks.py --cases combined.json --proofs positives.jsonl
```
