# Exact residual quantum sampler — research prototype

Start with `RESEARCH_NOTE.md` for the theorem, proof, complete cost accounting, prior-art comparison, and research priorities.

## What this package does

Given a supplied normal-form certificate for a restricted cubic Boolean phase, the Python compiler verifies a symbolic nilpotent inverse, constructs the exact residual phase without a truth table, and emits an OpenQASM 2 circuit on the control register plus reusable clean ancillas. An optional public polynomial and a supplied hidden coordinate map can be verified against the complete reconstructed source. The prototype does not discover that map; connecting the existing project recognizer is a separate integration step.

The full sampling procedure draws private Fourier labels uniformly, compiles their residual, runs the residual circuit once, and maps its measured bits back to the public coordinates. A hardware callback can replace the included small statevector emulator. The emulator is a classical reference and does not establish a quantum speedup.

## Files

| File | Purpose |
|---|---|
| `RESEARCH_NOTE.md` | Mathematical derivation, resources, exact novelty comparisons, and open targets. |
| `hybrid_sampler.py` | Complete compiler, certificate verifier, circuit emitter, sampling interface, and small reference emulator. |
| `verify_candidate.py` | Complete reproducible verification program. |
| `results.json` | Per-case exact and numerical verification records. |
| `verification.log` | Console output from the successful verification run. |
| `example_residual.qasm` | A three-qubit residual circuit for one specified label branch of a nine-variable source. |
| `example_metadata.json` | Source phase, branch labels, variable ordering, and public-output reconstruction for that example. |

## Run

Use Python 3.10 or later. The symbolic compiler uses the standard library; the small gate-level reference checks additionally require NumPy. The recorded run used Python 3.12.16 and NumPy 2.3.5.

```bash
python verify_candidate.py
```

Inspect the complete demo compilation:

```bash
python hybrid_sampler.py
```

Print the OpenQASM example:

```bash
python hybrid_sampler.py --qasm
```

Run ten classically emulated demo shots:

```bash
python hybrid_sampler.py --shots 10 --seed 20261210
```

These commands are independent. Run them from this directory. The verification command regenerates `results.json`; its console output can be redirected to a new log if desired.

## Verification outcome

All recorded checks passed:

- 32 small source instances, each with a random invertible hidden coordinate remapping.
- 9,672 exact signed-amplitude identities, covering the complete output distributions of those instances.
- 1,832 private-label symbolic residual compilations.
- 64 residual gate programs plus 9 standalone phase-emitter programs, including degrees zero through eight.
- 12 source instances with a cubic or higher-degree residual.
- Complete-source mismatch rejection, an invalid certificate for a singular example, and rejection of a false nilpotency index.
- The counterexample in which dephasing the control of `a*x*y` changes its final zero probability from 3/4 to 1/2.

The integer Walsh comparisons are exact. Gate programs were independently checked with floating-point statevectors: maximum amplitude error was below 1.6e-15 and measured ancilla leakage was zero in these checks. The generated QASM was checked by a narrow round trip for the emitted syntax, not by an external hardware compiler. No quantum hardware was used.

## Interface and resource details

`NormalFormCertificate.validate()` verifies the supplied structure. `VerifiedCertificate.verify_public_source()` checks the complete public polynomial and the supplied coordinate map. `VerifiedCertificate.residual(u, v)` returns an exact Boolean phase and the corresponding quantum program. `hybrid_sample()` accepts a callback that must draw the program's ideal output law; the supplied `statevector_runner()` is only an emulator for small examples.

For repeated shots with hidden coordinates, call `prepare_output_map()` once and pass `output_map_rows` to `hybrid_sample()`. This caches the inverse transpose, making subsequent remappings quadratic in the public dimension with straightforward bit-operation accounting. The convenience `basis_rows` argument computes an inverse per call and therefore has larger preprocessing overhead per shot.

The example QASM is only the branch `u=0, v=1`, whose label-pair probability is 1/64. It is not the complete nine-bit sampling algorithm by itself. Fresh uniform labels and their corresponding residual circuits are required for full samples.

The source certificate format allows cubic `h(c,b)`, including pure-private cubic terms. Consequently the compiler reports the actual residual degree and qubit count; it does not assume every input has degree at most nine. The narrower project theorem excluding pure-private cubic terms gives the degree-nine bound under its additional hypotheses. Symbolic size can grow if nilpotency index or residual degree is not bounded.

This package is a terminal sampling compiler, not a replacement for a coherent intermediate quantum operation. The supplied code is complete, and the ZIP contains all deliverable files.
