# Retained exact research primitives

`originals/` contains unchanged Python files from the saved
`iqp_algebra_research.zip` and its nested predecessor archives. The manifest
records their original archive locations, byte counts, and SHA-256 hashes.

The unified engine uses the independently checked hidden private-coordinate,
relative-polar algebra, invariant-Lagrangian, and Boolean inverse routines as
one exact reduction rule. It does not call the historical first-success
simulator portfolio.

The isolated loader preserves source bytes and redirects only the retained
modules' own absolute imports into a private package namespace. The old
`bootstrap` module, whose job was to extract nested archives and edit
`sys.path`, is replaced at execution time by an inert shim. No archive
extraction or third-party package installation is needed at runtime.

`families.py` is retained for reproducible validation fixtures. It is not
used to supply hidden structure to the production recognizer.
