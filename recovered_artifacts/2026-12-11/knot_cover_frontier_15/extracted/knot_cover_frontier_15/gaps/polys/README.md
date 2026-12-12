# Polynomial checks from the braid inputs

The ordinary HOMFLY-PT computation uses Sage 10.10 and libhomfly 1.04. Each coefficient row gives the exponent of $a$, the exponent of $z$, and its integer coefficient in Sage's `az` normalization. The unknot has polynomial one. Both full coefficient lists are stored for each input. The 55 comparison pairs all tie, including the twelve previous unknowns. The same stage separates 10 of 20 previously used validation pairs and 48 of 85 earlier regression pairs. Its replay recomputes the coefficients using the same backend.

The Jones comparison replaces generator $i$ with the four-crossing interchange of the corresponding adjacent two-strand bundles. Negative generators use inverse interchanges. A compensating power $\sigma_1^{-2w}$, where $w$ is the input braid writhe, gives the zero-framed oriented two-parallel. This makes the satellite independent of diagram writhe. The two components have linking number zero.

`cable_jones.py` computes the normalized bracket at $A=2$ in the field of 101 elements. It uses the tensor-square Temperley–Lieb action on adjacent binary indices. The generator $e$ vanishes on $00,11$, and acts on $01,10$ by the matrix with diagonal entries $-A^2,-A^{-2}$ and both off-diagonal entries $1$. The positive braid operator is $AI+A^{-1}e$, and its inverse is $A^{-1}I+Ae$. The weighted trace uses $D=\mathrm{diag}(-A^2,-A^{-2})$ on every strand. Divide the trace by $\mathrm{tr}(D)$ and multiply by $(-A^3)^{-w_c}$, using the writhe $w_c$ of the cabled braid. Splitting the calculation by Hamming weight reduces the matrix sizes. The public search and replay accept original braid widths up to five for this method.

A separate calculation uses the existing integer planar-pairing transfer with a final exact rational normalization in `forward/engine/frontier.py`. On all 24 gap inputs, the two implementations agree after reduction modulo 101. They share the cabling step. Eleven of the twelve pairs have equal rational values at $A=2$. The other pair, 11a_2 and 11a_116, gives residues 42 and 5. On the full 55-pair panel, the same residue comparison distinguishes 19 of 33 negative pairs. The dimension limit skips two positive pairs.

## Reproduction

From the release root, with its Sage environment active for ordinary HOMFLY-PT and a Python with NumPy for cable Jones, run the following commands. Replace `/tmp` with a desired results directory.

```sh
python gaps/polys/benchmark.py forward/data/combined.json /tmp/panel_homfly.jsonl
python gaps/polys/benchmark.py recovery/validation/cases.json /tmp/validation_homfly.jsonl
python gaps/polys/benchmark.py recovery/original85.json /tmp/original85_homfly.jsonl
python gaps/polys/cable_benchmark.py forward/data/combined.json /tmp/panel_cable.jsonl \
  --cross-check-unknowns recovery/portfolio_results.json
python gaps/polys/cable_benchmark.py recovery/validation/cases.json /tmp/validation_cable.jsonl
```

## Prior work

Morton and Cromwell explain why the ordinary HOMFLY-PT and Kauffman polynomials and Jones polynomials of equally framed satellites agree on Conway mutants. Their computations separate some mutants using HOMFLY-PT of three-strand satellites. [Morton and Cromwell, 1996](https://www.liverpool.ac.uk/~su14/papers/mutantJKTR.pdf)

Equation 31 of Bishler and coauthors gives the $[2,1]$-colored HOMFLY-PT differences for sixteen eleven-crossing mutant pairs. The table includes eleven of the twelve gap pairs. Its results concern named knots. All computed comparisons here start from the actual braid inputs. [Bishler et al., 2021](https://arxiv.org/pdf/2007.12532)
