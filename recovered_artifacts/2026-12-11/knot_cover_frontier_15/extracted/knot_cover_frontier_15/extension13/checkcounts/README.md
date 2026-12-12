# Independent degree-seven counts

These calculations check the number of connected unbranched degree-seven covers for the 177 catalog endpoints still colliding through degree six. Spherogram supplies the literal PD diagram, which is recorded in each initial row. Its arcs from one undercrossing to the next give a Wirtinger presentation. At each crossing the outgoing under-arc is the incoming under-arc conjugated by the over-arc, with the crossing sign determining the direction of conjugation.

The checker generates the elements of the symmetric group on seven letters from Python permutations. For each cycle type, NumPy builds the full conjugation and inverse-conjugation tables directly from the seven-entry permutation arrays. All meridians have the same cycle type. Pinning one meridian to a class representative and multiplying by the class size accounts for its other conjugates. The second meridian ranges over orbits of the first meridian's centralizer. Its orbit size is retained as an integer weight. All other seed meridians range over the full conjugacy class. Propagation assigns the other arc colors, the remaining crossing constraints select homomorphisms and a sheet-orbit test keeps transitive actions.

For diagrams requiring four seeds, `four.py` tests the constraints that close after the first three assignments before enumerating the fourth. Each surviving assignment of the first three is extended to every possible fourth color. Of the 29 diagrams that exceeded the initial full-grid budget, 28 completed with a five-second per-endpoint cap. The remaining endpoint, 15n_143753, is retried with a 120-second cap on the next invocation. The remaining 148 diagrams required two or three seeds.

Let T be the resulting weighted number of labeled transitive actions. A centralizer of a transitive degree-seven subgroup acts freely on the seven sheets, so its order divides seven. If its order is seven, the image lies in the centralizer of a seven-cycle, which is cyclic of order seven. Such a representation factors through the knot group's infinite cyclic abelianization. There are precisely 6! labeled cyclic transitive actions, all representing one isomorphism class. Every other action has trivial centralizer so its conjugacy orbit has size 7!. The number of connected covers is therefore 1 + (T − 720)/5040. The code checks divisibility exactly.

Every independently computed cardinality agrees with the stored complete homology spectrum's multiplicity sum. The degree-six collision buckets represent 94 pairs. The count alone separates 89 pairs; the remaining five require information within individual cover homology groups. The independent implementation computes no first homology groups. Its only shared mathematical inputs with the main census are the catalog identification and general covering-space and Wirtinger correspondence. It uses neither the primary enumerator nor its precomputed permutation data.

From the project root, run with NumPy and the pinned 15-knot Spherogram/SnapPy databases installed. To recalculate from scratch, direct the scripts at a clean copy of this directory containing only the Python files and the surrounding catalog inputs. Existing JSONL records support resumption.

```sh
OPENBLAS_NUM_THREADS=1 python extension13/checkcounts/count.py
OPENBLAS_NUM_THREADS=1 python extension13/checkcounts/four.py
OPENBLAS_NUM_THREADS=1 python extension13/checkcounts/four.py
python extension13/checkcounts/summarize.py
```
