# Structural simulability of cubic IQP queries

Read structural_simulability.pdf for the six-page proof. The LaTeX source is included. The results concern cubic sign-IQP circuit descriptions, specified queries, and the separate explicitly certified collective-phase model on page 5.

## Reproduce the arithmetic checks

Use Python 3.10 or newer. The verifiers use only the standard library.

```sh
python verify.py
python verify_queries.py
```

Compare the output with verification.txt and query_verification.txt. The first script implements the rank decomposition and exact factor-table and quadratic solvers. It compares them with enumeration for small circuits and with an independent binomial count for a 132-wire example. The large example supplies the permuted phase to the discovery routine. The second script checks parity biases, affine readout events, and the counting reduction.

The Python examples use a natural elimination order. The existence and discovery bound for arbitrary low treewidth in Theorem 2 invokes the cited constructive treewidth algorithm. The collective-certificate verifier on page 5 is a mathematical algorithm. The scripts exercise the rank and readout theorems. This bundle is a standalone research verifier.

## Build the note

```sh
tectonic structural_simulability.tex
```
