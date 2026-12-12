# Signed torus-knot handedness

`signature([strand_count, word])` computes the classical signature of an oriented one-component braid closure. The convention gives −2 for a positive trefoil, +2 for its mirror, and zero for the unknot. It uses Spherogram 2.4.1 for planar faces and crossing signs. The signature computation itself requires only Python integer arithmetic. [Spherogram signature convention](https://snappy.computop.org/spherogram.html#spherogram.Link.signature)

Choose one checkerboard colour. For every crossing join the opposite chosen regions with incidence sign +1 for corners 0 and 2 or −1 for corners 1 and 3 in Spherogram’s crossing order. Construct the signed Laplacian by adding that incidence times $(e_i-e_j)(e_i-e_j)^T$ and remove one row and its corresponding column. A loop contributes zero to the matrix. Its crossing is still included in the correction. For these conventions the knot signature equals the signature of this reduced matrix minus the sum of incidence signs at crossings where the incidence and oriented crossing signs agree. Either shading gives the same answer. The implementation chooses the smaller one. [Gordon and Litherland, *On the signature of a link*, 1978](https://doi.org/10.1007/BF01609479)

The integer elimination uses symmetric permutations and exact Bareiss divisions. Successive signed-minor ratios give the signs of the congruence pivots. If all diagonal entries vanish and a nonzero off-diagonal entry remains, adding one basis vector to another produces a nonzero diagonal pivot. A zero residual form contributes zero to the signature. No numerical eigenvalue threshold enters the calculation. For a dense form on $r$ retained regions, the elimination takes $O(r^3)$ integer arithmetic operations and $O(r^2)$ matrix entries. Integer bit costs depend on the sizes of the intermediate minors.

The test program checks the two signs on standard and mixed-sign presentations, including conjugation, both signs of stabilization, cyclic rotation and a cancelling pair. The expected torus values come from the classical lattice count for the signature at −1. [Borodzik and Oleszkiewicz, *On the signatures of torus knots*](https://webhomes.maths.ed.ac.uk/~v1ranick/papers/borodzik3.pdf)

```sh
python extension13/decoder/test_handedness.py
python extension13/decoder/test_handedness.py --catalog /path/to/knotinfo_data_complete.csv
sage -python extension13/decoder/test_handedness.py --sage
```
