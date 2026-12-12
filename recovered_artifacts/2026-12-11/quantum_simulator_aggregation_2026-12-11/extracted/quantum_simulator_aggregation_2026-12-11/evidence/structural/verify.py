"""Verify exact binary-rank interface composition and event doubling on small inputs.

Run with Python 3.10 or later: python verify.py
A polynomial is a set of integer monomial masks. Coefficients are in F_2.
The reference Walsh calculation enumerates the original circuit variables.
The X solver performs integer factor-table elimination in natural order.
A separate closed form verifies a 132-variable connected example.
"""
from fractions import Fraction
from itertools import combinations, product
from math import comb
from random import Random


def toggle(terms, monomial):
    """Add a Boolean monomial, with cancellation."""
    terms.symmetric_difference_update({monomial})


def evaluate(terms, assignment):
    return sum(assignment & monomial == monomial for monomial in terms) % 2


def variables(mask):
    return [i for i in range(mask.bit_length()) if (mask >> i) & 1]


def add_walsh_shift(terms, shift):
    result = set(terms)
    for wire in variables(shift):
        toggle(result, 1 << wire)
    return result


def brute_gap(n, terms):
    return sum(1 - 2 * evaluate(terms, x) for x in range(1 << n))


def submasks(mask):
    """Enumerate the assignments on a factor scope as ambient bit masks."""
    assignment = mask
    while True:
        yield assignment
        if assignment == 0:
            return
        assignment = (assignment - 1) & mask


def width_gap(n, terms):
    """Exact signed gap in natural order; return the observed induced width."""
    factors = []
    scalar = -1 if 0 in terms else 1
    width = 0
    for scope in terms:
        if scope:
            factors.append((scope, {v: -1 if v == scope else 1
                                    for v in submasks(scope)}))
    for i in range(n):
        bit = 1 << i
        bucket = [(scope, table) for scope, table in factors if scope & bit]
        factors = [(scope, table) for scope, table in factors if not scope & bit]
        if not bucket:
            scalar *= 2
            continue
        combined = 0
        for scope, _ in bucket:
            combined |= scope
        remaining = combined ^ bit
        width = max(width, remaining.bit_count())
        message = {}
        for assignment in submasks(remaining):
            left, right = 1, 1
            for scope, table in bucket:
                left *= table[assignment & scope]
                right *= table[(assignment | bit) & scope]
            message[assignment] = left + right
        if remaining:
            factors.append((remaining, message))
        else:
            scalar *= message[0]
    assert not factors
    return scalar, width


def quadratic_gap(n, terms):
    """Eliminate each cross term xy using sum (-1)^(xy+xA+yB)=2(-1)^AB."""
    residual = set(terms)
    if any(mask.bit_count() > 2 for mask in residual):
        raise ValueError("quadratic input required")
    free = n
    multiplier = 1
    while True:
        pair = next((mask for mask in residual if mask.bit_count() == 2), None)
        if pair is None:
            if any(mask for mask in residual):
                return 0
            return multiplier * (1 << free) * (-1 if 0 in residual else 1)
        i, j = (1 << v for v in variables(pair))
        residual.remove(pair)
        left = [mask ^ i for mask in residual if mask & i]
        right = [mask ^ j for mask in residual if mask & j]
        residual = {mask for mask in residual if not mask & pair}
        for a in left:
            for b in right:
                toggle(residual, a | b)
        free -= 2
        multiplier *= 2


def factor_rows(rows):
    """Write a binary matrix with rows B as UV; return rows U and V."""
    pivots = {}
    for row in rows:
        remainder = row
        while remainder:
            pivot = remainder.bit_length() - 1
            if pivot not in pivots:
                pivots[pivot] = remainder
                break
            remainder ^= pivots[pivot]
    basis = [pivots[p] for p in sorted(pivots, reverse=True)]
    coefficients = []
    for row in rows:
        coord = 0
        remainder = row
        for j, vector in enumerate(basis):
            if remainder & (1 << (vector.bit_length() - 1)):
                remainder ^= vector
                coord |= 1 << j
        assert remainder == 0
        coefficients.append(coord)
    return coefficients, basis


def quadratic_fibre_gap(n, terms, rows, target):
    """Parameterize Vy=target and evaluate the restricted quadratic exactly."""
    pivot_bits = [1 << (row.bit_length() - 1) for row in rows]
    free_bits = [1 << i for i in range(n) if (1 << i) not in pivot_bits]

    def solve(free_assignment, rhs):
        result = free_assignment
        for i in reversed(range(len(rows))):
            known = (rows[i] & result).bit_count() % 2
            if known ^ ((rhs >> i) & 1):
                result ^= pivot_bits[i]
        return result

    origin = solve(0, target)
    directions = [solve(bit, 0) for bit in free_bits]
    constant = evaluate(terms, origin)
    restricted = {0} if constant else set()
    values = [evaluate(terms, origin ^ v) for v in directions]
    for i, v in enumerate(values):
        if v ^ constant:
            restricted.add(1 << i)
    for i, j in combinations(range(len(directions)), 2):
        both = evaluate(terms, origin ^ directions[i] ^ directions[j])
        if both ^ values[i] ^ values[j] ^ constant:
            restricted.add((1 << i) | (1 << j))
    return quadratic_gap(len(free_bits), restricted)


def interface_gap(n, nx, terms):
    """First nx variables form X. Y has arbitrary quadratic interactions."""
    ny = n - nx
    xmask = (1 << nx) - 1
    xterms, yterms = set(), set()
    cross_rows = [0] * nx
    for term in terms:
        x, y = term & xmask, term >> nx
        if not y:
            xterms.add(x)
        elif not x:
            if y.bit_count() > 2:
                raise ValueError("cubic on Y")
            yterms.add(y)
        elif x.bit_count() == 1 and y.bit_count() == 1:
            cross_rows[x.bit_length() - 1] ^= y
        else:
            raise ValueError("cross interaction must be quadratic")
    coefficients, rows = factor_rows(cross_rows)
    result = 0
    for v in range(1 << len(rows)):
        xshift = sum(((row & v).bit_count() % 2) << i
                     for i, row in enumerate(coefficients))
        xgap, _ = width_gap(nx, add_walsh_shift(xterms, xshift))
        ygap = quadratic_fibre_gap(ny, yterms, rows, v)
        result += xgap * ygap
    return result, len(rows)


def rename_terms(terms, mapping):
    """Relabel the wire bits in each squarefree monomial by a bijection."""
    return {sum(1 << mapping[i] for i in variables(mask)) for mask in terms}


def discover_interface_gap(n, terms):
    """Find X from the public cubic supports, then contract in public wire order."""
    xmask = 0
    for term in terms:
        if term < 0 or term.bit_length() > n or term.bit_count() > 3:
            raise ValueError("expected a cubic Boolean ANF on the declared wires")
        if term.bit_count() == 3:
            xmask |= term
    xwires = variables(xmask)
    ywires = [i for i in range(n) if not (xmask & (1 << i))]
    permutation = {old: new for new, old in enumerate(xwires + ywires)}
    canonical = rename_terms(terms, permutation)
    nx = len(xwires)
    xterms = {mask for mask in canonical if mask.bit_length() <= nx}
    _, width = width_gap(nx, xterms)
    signed_gap, rank = interface_gap(n, nx, canonical)
    return signed_gap, rank, width, xmask


def doubled_event(n, nx, terms, mask, outcome, input_state=0):
    """One copy outside the measured subset and two copies inside it."""
    indices = {}
    cursor = 0
    expanded_x = 0
    for i in range(n):
        indices[i, 0] = cursor
        cursor += 1
        if mask & (1 << i):
            indices[i, 1] = cursor
            cursor += 1
        else:
            indices[i, 1] = indices[i, 0]
        if i < nx:
            expanded_x = cursor
    doubled = set()
    shift = mask & (outcome ^ input_state)
    for copy in (0, 1):
        for term in add_walsh_shift(terms, shift):
            mapped = sum(1 << indices[i, copy] for i in variables(term))
            toggle(doubled, mapped)
    gap, rank = interface_gap(cursor, expanded_x, doubled)
    return Fraction(gap, 1 << (n + mask.bit_count())), rank


def random_terms(n, nx, rng):
    terms = set()
    for degree in range(4):
        for subset in combinations(range(n), degree):
            if degree == 3 and any(i >= nx for i in subset):
                continue
            if rng.randrange(2):
                terms.add(sum(1 << i for i in subset))
    return terms


def verify_random():
    rng = Random(297147)
    amplitude_tests = event_tests = 0
    seen_ranks = set()
    for n, nx in [(0, 0), (2, 0), (3, 3), (4, 1), (5, 2),
                  (5, 3), (5, 4), (6, 3), (7, 3), (7, 4)]:
        for _ in range(6):
            terms = random_terms(n, nx, rng)
            input_state = rng.randrange(1 << n)
            rank = interface_gap(n, nx, terms)[1]
            seen_ranks.add(rank)
            probabilities = []
            for y in range(1 << n):
                shifted = add_walsh_shift(terms, y ^ input_state)
                expected = brute_gap(n, shifted)
                actual, shifted_rank = interface_gap(n, nx, shifted)
                assert actual == expected and shifted_rank == rank
                probabilities.append(Fraction(expected**2, 1 << (2*n)))
                amplitude_tests += 1
            assert sum(probabilities) == 1
            if n <= 4:
                queries = [(mask, bits) for mask in range(1 << n)
                           for bits in range(1 << n) if not bits & ~mask]
            else:
                queries = [(0, 0), ((1 << n) - 1, rng.randrange(1 << n))]
                queries += [(rng.randrange(1 << n), rng.randrange(1 << n))
                            for _ in range(14)]
            for mask, bits in queries:
                expected = sum(p for y,p in enumerate(probabilities)
                               if (y & mask) == (bits & mask))
                actual, doubled_rank = doubled_event(n, nx, terms, mask,
                                                       bits, input_state)
                assert actual == expected and doubled_rank <= 2*rank
                event_tests += 1
    assert seen_ranks >= {0, 1, 2, 3}
    return amplitude_tests, event_tests, sorted(seen_ranks)


def verify_connected():
    """Disjoint cubic blocks in X; K_{nx,ny} between X and Y has rank one."""
    xsize, ysize = 6, 3
    terms = {0b000111, 0b111000}
    for i, j in product(range(xsize), range(ysize)):
        terms.add((1 << i) | (1 << (xsize + j)))
    for j in range(ysize - 1):
        terms.add(3 << (xsize + j))
    for shift in (0, 1, 37, 222, 511):
        shifted = add_walsh_shift(terms, shift)
        result, rank = interface_gap(xsize + ysize, xsize, shifted)
        assert rank == 1 and result == brute_gap(xsize + ysize, shifted)
    return 5


def verify_large_connected():
    """Dense connected 6t-wire graph; X has t cubic triples, Y three cliques."""
    t = 22
    nx = ny = 3 * t
    xterms = {7 << (3*i) for i in range(t)}
    terms = set(xterms)
    for i, j in product(range(nx), range(ny)):
        terms.add((1 << i) | (1 << (nx + j)))
    for block in range(3):
        for i, j in combinations(range(t), 2):
            terms.add((1 << (nx + block*t + i)) | (1 << (nx + block*t + j)))

    # Independent weighted count. On one triple the signed sum is 6;
    # multiplying by its parity character changes it to 2. Across disjoint
    # triples these totals therefore become 6**t and 2**t.
    x_parity = [(6**t + 2**t)//2, (6**t - 2**t)//2]
    # A clique of Hamming weight h has quadratic phase C(h,2) mod 2.
    # Combine the three clique counts by their parities.
    clique = [0, 0]
    for h in range(t + 1):
        clique[h % 2] += comb(t, h) * (-1)**(comb(h, 2) % 2)
    y_parity = [1, 0]
    for _ in range(3):
        even, odd = y_parity
        y_parity = [even*clique[0] + odd*clique[1],
                    even*clique[1] + odd*clique[0]]
    # Relabel every wire before giving the solver the expanded coefficients.
    # The reference keeps the private permutation only to check discovery.
    permutation = list(range(nx + ny))
    Random(853128).shuffle(permutation)
    expected_xmask = sum(1 << permutation[i] for i in range(nx))
    # Check four Walsh numerators by optionally shifting every wire of X or Y.
    for sx, sy in product((0, 1), repeat=2):
        shift = ((1 << nx) - 1) * sx | (((1 << ny) - 1) << nx) * sy
        expected = sum(x_parity[p] * y_parity[q]
                       * (-1)**((p*q + sx*p + sy*q) % 2)
                       for p, q in product((0, 1), repeat=2))
        public_terms = rename_terms(add_walsh_shift(terms, shift), permutation)
        gap, rank, width, discovered_mask = discover_interface_gap(nx + ny, public_terms)
        assert gap == expected and discovered_mask == expected_xmask
        assert rank == 1 and width == 2
        if not (sx or sy):
            unshifted = gap
    assert unshifted != 0
    return (t, nx + ny, len(terms), width, rank, unshifted)


if __name__ == "__main__":
    amplitudes, events, ranks = verify_random()
    print("Fixed random seed: 297147")
    print("Signed amplitude numerator checks:", amplitudes)
    print("Computational-basis event checks:", events)
    print("Observed interface ranks:", ranks)
    print("Connected rank-one signed checks:", verify_connected())
    t, n, term_count, width, rank, gap = verify_large_connected()
    print("Large connected case:", n, "qubits;", t, "cubic triples;",
          term_count, "phase terms; width", width, "and cross rank", rank)
    print("Large-case discovery: random permutation seed 853128;",
          "solver received only n and the public ANF;",
          "canonical cubic support matched all 66 X wires")
    print("Independent large-case Walsh checks:", 4)
    print("Large-case zero-output signed numerator:", gap)
    print("All comparisons passed exactly.")
