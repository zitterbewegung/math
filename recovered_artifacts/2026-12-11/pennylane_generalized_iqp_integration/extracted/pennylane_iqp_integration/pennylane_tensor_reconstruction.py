"""Minimum-coordinate reconstruction over F_2. Requires PennyLane 0.45.1.

Run directly for the small simulator demo, or pass --full-oracle to keep
the x and y registers and apply CCZ gates explicitly.
"""

import argparse
from functools import lru_cache
from itertools import combinations, permutations
from math import ceil, log
from random import Random

import pennylane as qml


def bit(x, i):
    return (x >> i) & 1


def coordinates(rows, x):
    return sum(((row & x).bit_count() % 2) << i for i, row in enumerate(rows))


def evaluate(terms, x, y, z):
    """Independent scalar evaluator for the fixture and final verification."""
    return sum(
        bit(x, i) * bit(y, j) * bit(z, k)
        for triple in terms
        for i, j, k in permutations(triple)
    ) % 2


def rref(rows, n):
    """Reduced row-echelon form over F_2, in increasing pivot order."""
    rows = list(rows)
    pivots = []
    for col in range(n):
        r = len(pivots)
        hit = next((j for j in range(r, len(rows)) if bit(rows[j], col)), None)
        if hit is None:
            continue
        rows[r], rows[hit] = rows[hit], rows[r]
        for j in range(len(rows)):
            if j != r and bit(rows[j], col):
                rows[j] ^= rows[r]
        pivots.append(col)
    return tuple(rows[:len(pivots)]), tuple(pivots)


def make_oracle(n, terms, *, full_registers=False, seed=42):
    """Build a phase oracle from explicit fixture coefficients, outside the learner."""
    monomials = tuple(p for triple in terms for p in permutations(triple))

    @lru_cache(maxsize=None)
    def circuit_for(cols):
        d = len(cols)
        z_wires = tuple(range(d))
        z_wire = dict(zip(cols, z_wires))
        dev = qml.device("default.qubit", wires=d + (2 * n if full_registers else 0),
                         seed=seed)

        @qml.qnode(dev)
        def circuit(x, y):
            if full_registers:
                for i in range(n):
                    if bit(x, i):
                        qml.X(d + i)
                    if bit(y, i):
                        qml.X(d + n + i)
            for wire in z_wires:
                qml.Hadamard(wires=wire)
            # One phase-oracle invocation. Unlisted z coordinates are fixed at 0.
            for i, j, k in monomials:
                if k not in z_wire:
                    continue
                if full_registers:
                    qml.CCZ(wires=(d + i, d + n + j, z_wire[k]))
                elif bit(x, i) and bit(y, j):
                    qml.Z(z_wire[k])
            for wire in z_wires:
                qml.Hadamard(wires=wire)
            return qml.sample(wires=z_wires)

        return qml.set_shots(circuit, shots=1)

    def contraction(x, y, cols):
        """One shot. Bit i of the return value corresponds to cols[i]."""
        if not cols:
            return 0
        measured = circuit_for(tuple(cols))(x, y).reshape(-1)
        return sum(int(b) << i for i, b in enumerate(measured))

    return contraction


def reconstruct(n, contraction, *, delta=1e-4, seed=20261210):
    """Learn C and the core using only the contraction oracle. No k is supplied."""
    if n < 0 or not 0 < delta < 1:
        raise ValueError("Require n >= 0 and 0 < delta < 1.")
    rng = Random(seed)
    all_cols = tuple(range(n))
    L = ceil(1.5 * (log(3) - log(delta)))
    rows, pivots = (), ()
    sampled = 0
    while len(rows) < n and sampled < 8 * (len(rows) + L):
        row = contraction(rng.getrandbits(n), rng.getrandbits(n), all_cols)
        rows, pivots = rref((*rows, row), n)
        sampled += 1

    k = len(rows)
    core = []
    core_calls = 0
    # Only query pairs (i, j) for which some independent triple i < j < t exists.
    for i, j in combinations(range(k - 1), 2):
        row = contraction(1 << pivots[i], 1 << pivots[j], pivots)
        core_calls += 1
        core.extend((i, j, t) for t in range(j + 1, k) if bit(row, t))
    return rows, tuple(core), sampled, core_calls


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full-oracle", action="store_true")
    args = parser.parse_args()
    n = 4 if args.full_oracle else 8
    hidden = tuple(row & ((1 << n) - 1) for row in (45, 202, 85))
    volume = ((0, 1, 2),)
    # Build the input in the ambient coordinates. The learner never gets 'hidden'.
    terms = tuple(
        triple for triple in combinations(range(n), 3)
        if evaluate(volume, *(coordinates(hidden, 1 << i) for i in triple))
    )
    oracle = make_oracle(n, terms, full_registers=args.full_oracle)
    C, core, discovery_calls, core_calls = reconstruct(n, oracle)
    # Check every independent ambient coefficient, outside the learner.
    expected = set(terms)
    for triple in combinations(range(n), 3):
        recovered = evaluate(core, *(coordinates(C, 1 << i) for i in triple))
        assert recovered == (triple in expected), triple
    assert C == rref(hidden, n)[0]
    print(f"Ambient dimension n={n}, recovered active dimension k={len(C)}")
    print("Rows of C (left to right: x0, x1, ...):")
    for row in C:
        print(" ", "".join(str(bit(row, i)) for i in range(n)))
    print("Nonzero core coefficients:", core)
    print(f"Logical queries: {discovery_calls} discovery + {core_calls} core")
    print("Verified every independent ambient coefficient.")


if __name__ == "__main__":
    main()
