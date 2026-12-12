"""Zero-framed two-parallel Jones specialization via an enhanced TL representation."""
from functools import lru_cache
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE / "recovery"))
from lift import validate

PRIME = 101
A = 2


def cable(braid):
    n, word = braid
    cabled = []
    writhe = 0
    for letter in word:
        i = 2 * abs(letter)
        sign = 1 if letter > 0 else -1
        writhe += sign
        cabled.extend(sign * j for j in (i, i - 1, i + 1, i))
    # Each blackboard-framed parallel inherits the knot's writhe. One full
    # twist between the two copies changes their mutual linking by one.
    cabled.extend(([-1] if writhe > 0 else [1]) * (2 * abs(writhe)))
    return [2 * n, cabled]


@lru_cache(maxsize=12)
def weight_sectors(n):
    """Preserve Hamming weight and locate paired rows ...01... and ...10...."""
    import numpy as np
    sectors = []
    for k in range(n + 1):
        words = [x for x in range(2**n) if x.bit_count() == k]
        index = {x: i for i, x in enumerate(words)}
        blocks = []
        for site in range(n - 1):
            mask = 3 << site
            low = [x for x in words if (x & mask) == 1 << site]
            rows = [np.array([index[x ^ flip] for x in low], dtype=np.intp)
                    for flip in (0, mask)]
            blocks.append(rows)
        sectors.append((len(words), blocks))
    return sectors


def value(braid):
    """Normalized Jones bracket of the two-parallel at A=2, reduced modulo 101."""
    import numpy as np
    n, word = cable(braid)
    inv_a = pow(A, -1, PRIME)
    d_zero, d_one = -A**2 % PRIME, -inv_a**2 % PRIME
    delta = (d_zero + d_one) % PRIME
    total = 0
    for weight, (dimension, blocks) in enumerate(weight_sectors(n)):
        matrix = np.eye(dimension, dtype=np.int32)
        for letter in word:
            straight, cup = (A, inv_a) if letter > 0 else (inv_a, A)
            left, right = blocks[abs(letter)-1]
            first = matrix[left]
            second = matrix[right]
            matrix = (straight * matrix) % PRIME
            # On 01,10 the Temperley-Lieb generator has matrix
            # [[-A^2, 1], [1, -A^-2]]. It vanishes on 00 and 11.
            a = (straight + cup * d_zero) % PRIME
            b = (straight + cup * d_one) % PRIME
            matrix[left] = (a * first + cup * second) % PRIME
            matrix[right] = (cup * first + b * second) % PRIME
        trace_weight = pow(d_zero, n - weight, PRIME) * pow(d_one, weight, PRIME)
        total += trace_weight * int(matrix.trace())
    writhe = sum(1 if g > 0 else -1 for g in word)
    return total * pow(delta, -1, PRIME) * pow(-A**3, -writhe, PRIME) % PRIME


def discover(pair):
    validate(pair)
    if any(braid[0] > 5 for braid in pair):
        return None
    values = [value(braid) for braid in pair]
    if values[0] == values[1]:
        return None
    return dict(method="zero-framed-two-parallel-jones", pair=pair, verdict="inequivalent",
                A=A, prime=PRIME, values=values)


def replay(pair, proof):
    validate(pair)
    if proof.get("method") != "zero-framed-two-parallel-jones" or proof.get("pair") != pair:
        raise ValueError("invalid two-parallel Jones certificate")
    if (proof.get("verdict") != "inequivalent" or proof.get("A") != A or
        proof.get("prime") != PRIME or any(b[0] > 5 for b in pair)):
        raise ValueError("invalid Jones parameters")
    values = [value(b) for b in pair]
    if values[0] == values[1] or values != proof.get("values"):
        raise ValueError("two-parallel Jones comparison failed")
    return "inequivalent"
