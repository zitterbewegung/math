# Computational evidence

Reproduce the supplied finite-field sanity checks with:

```sh
python3 -m unittest discover -s tests -v
```

The exhaustive check covers every subset of F_p for p=2,3,5,7 (172 subsets),
including empty and full sets. It compares moment identities and corrected
occupancies against direct geometric enumeration and determinant-based triple
counts. Other tests check singleton cubic moments and reducible fibers.
These are finite checks of written proofs, not uniform theorem certificates.

DV-005's historical seeds have no recovered predicate, script or certificate.
They cannot be reproduced from this archive; the catalogue records this limit.
Future computations must supply code, exact inputs, environment, commands,
outputs, checksums, runtime bounds and the associated claim IDs. Keep certificates
and failed runs, and distinguish reported outputs from runs actually reproduced.

## Quandle historical computation inventory

See [inventory](QUANDLE_INVENTORY_2026-12-04.md). No historical experiment replay is claimed.
