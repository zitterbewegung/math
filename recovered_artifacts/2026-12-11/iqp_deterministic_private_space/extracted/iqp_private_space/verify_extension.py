"""An exact geometric certificate for the rank-at-most-four contraction span.

Input is the squarefree Boolean ANF or its alternating polarization, plus
a private-space basis. A faster API also accepts a partition of a private
basis into detection groups. A monomial/vector is a bit mask.
The checker takes no control basis, reference quadratic form or dimension hint.
It raises ValueError for a failed witness. Returned data certify geometry only.
"""


def _indices(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def _add(pivots, vector):
    while vector:
        top = vector.bit_length() - 1
        if top not in pivots:
            pivots[top] = vector
            return True
        vector ^= pivots[top]
    return False


def _rank(rows, limit=None):
    pivots = {}
    for row in rows:
        _add(pivots, row)
        if limit is not None and len(pivots) > limit:
            break
    return len(pivots)


def _chart(n, private):
    pivots = {}
    for v in private:
        if v <= 0 or v >> n or not _add(pivots, v):
            raise ValueError("dependent or invalid private basis")
    for pivot in sorted(pivots):
        for top in pivots:
            if top > pivot and pivots[top] & (1 << pivot):
                pivots[top] ^= pivots[pivot]
    private_mask = sum(1 << i for i in pivots)
    controls = [i for i in range(n) if i not in pivots]
    directions = [pivots.get(i, 1 << i) for i in range(n)]
    corrections = [
        (c, sum(((v >> c) & 1) << i for i, v in pivots.items()))
        for c in controls
    ]
    return private_mask, controls, directions, corrections


def _cubic_slices(n, anf):
    tensor = [[0] * n for _ in range(n)]
    for term in anf:
        if term < 0 or term >> n or term.bit_count() > 3:
            raise ValueError("invalid cubic Boolean ANF")
        if term.bit_count() == 3:
            i, j, k = _indices(term)
            tensor[i][j] ^= 1 << k
            tensor[j][i] ^= 1 << k
            tensor[i][k] ^= 1 << j
            tensor[k][i] ^= 1 << j
            tensor[j][k] ^= 1 << i
            tensor[k][j] ^= 1 << i
    return tensor


def _xor_rows(rows, selected):
    v = 0
    for i in selected:
        v ^= rows[i]
    return v


def _chart_control_slices(n, source, chart):
    """Keep only the control-mode slices after checking the private cube."""
    private_mask, controls, directions, corrections = chart
    supports = [list(_indices(d)) for d in directions]
    retained = []
    for i, support in enumerate(supports):
        first = source[support[0]].copy()
        for idx in support[1:]:
            first = [a ^ b for a, b in zip(first, source[idx])]
        slice_rows = []
        for j in range(n):
            if (private_mask >> i & 1) and not (private_mask >> j & 1):
                continue
            old = _xor_rows(first, supports[j])
            row = old
            for c, correction in corrections:
                if old >> c & 1:
                    row ^= correction
            if private_mask >> i & 1:
                if row & private_mask:
                    raise ValueError("T(W,W,W) is nonzero")
            else:
                slice_rows.append(row)
        if i in controls:
            retained.append(slice_rows)
    return retained


def _check_low_rank(control_rows, controls, private_mask):
    """Full contraction matrix has a zero private-by-private block."""
    pivots = {}
    for row in control_rows:
        _add(pivots, row)
        if len(pivots) > 4:
            raise ValueError("private basis contraction rank exceeds four")
    for j in _indices(private_mask):
        column = sum(((row >> j) & 1) << c for c, row in zip(controls, control_rows))
        _add(pivots, column)
        if len(pivots) > 4:
            raise ValueError("private basis contraction rank exceeds four")


def verify_rank_span(n, anf, modules):
    """Check W = span{v : rank(T_v) <= 4}. The modules supply a basis of W.

    The ANF is a set or other iterable with one bit mask per nonzero monomial.
    Modules are sequences of ambient vectors. Every basis contraction must
    have rank <=4, and each control detected by a module must induce rank >=6
    on it. Reference matrices, orthogonality and Fourier phases are unused.
    """
    return verify_rank_span_tensor(n, _cubic_slices(n, anf), modules)


def verify_rank_span_tensor(n, tensor, modules):
    """Check a witness with an explicit alternating tensor as input.

    tensor[i][j] is the n-bit covector T(e_i,e_j,-). The input format
    assumes an alternating tensor; verify_rank_span builds it from the ANF.
    """
    if len(tensor) != n or any(len(a) != n for a in tensor):
        raise ValueError("invalid tensor shape")
    groups = [tuple(block) for block in modules]
    private = [v for block in groups for v in block]
    if n < 1 or not groups or not (0 < len(private) < n):
        raise ValueError("expected a proper private space")
    if any(len(block) < 6 for block in groups):
        raise ValueError("a detection block needs dimension at least six")
    chart = _chart(n, private)
    control_slices = _chart_control_slices(n, tensor, chart)
    return _check_modules(n, groups, chart, control_slices)


def _check_modules(n, groups, chart, control_slices):
    private_mask, controls, _, _ = chart
    signatures = []
    for block in groups:
        vectors = [v & private_mask for v in block]
        b = len(block)
        matrices = [[] for _ in controls]
        for v in vectors:
            support = tuple(_indices(v))
            rows = [_xor_rows(slice_rows, support) for slice_rows in control_slices]
            _check_low_rank(rows, controls, private_mask)
            for matrix, row in zip(matrices, rows):
                matrix.append(sum(((row & w).bit_count() & 1) << j
                                  for j, w in enumerate(vectors)))
        # At most two independent matrices. Tuple encoding avoids b^2-bit
        # integer shifts for each row of the local alternating form.
        zero = (0,) * b
        coords = {zero: 0}
        for rows in matrices:
            matrix = tuple(rows)
            if matrix in coords:
                continue
            if len(coords) == 4:
                raise ValueError("local control image exceeds dimension two")
            bit = len(coords)
            extras = {tuple(x ^ y for x, y in zip(a, matrix)): label | bit
                      for a, label in coords.items()}
            coords.update(extras)
        if len(coords) != 4:
            raise ValueError("local control image must have dimension two")
        for matrix, label in coords.items():
            if label and _rank(matrix, limit=5) < 6:
                raise ValueError("nonzero detected restriction has rank below six")
        labels = [coords[tuple(matrix)] for matrix in matrices]
        signatures.extend(sum(((label >> j) & 1) << a
                              for a, label in enumerate(labels)) for j in range(2))
    if _rank(signatures) != len(controls):
        raise ValueError("joint control restrictions have a nontrivial kernel")
    return {"ambient_dimension": n, "private_dimension": private_mask.bit_count(),
            "control_dimension": len(controls), "detection_block_dimensions": list(map(len, groups)),
            "private_basis_rank_bound": 4, "outside_rank_lower_bound": 6}


def _kernel_relations(images):
    """Basis of coefficient vectors whose linear combination of images is 0."""
    pivots = {}
    relations = []
    for i, v in enumerate(images):
        coeff = 1 << i
        while v:
            j = v.bit_length() - 1
            if j not in pivots:
                pivots[j] = (v, coeff)
                break
            row, relation = pivots[j]
            v ^= row
            coeff ^= relation
        if not v:
            relations.append(coeff)
    return relations


def _nullspace(equations, dim):
    pivots = {}
    for row in equations:
        _add(pivots, row)
    indices = sorted(pivots)
    answer = []
    for free in range(dim):
        if free in pivots:
            continue
        v = 1 << free
        for i in indices:
            if (v & pivots[i]).bit_count() & 1:
                v |= 1 << i
        answer.append(v)
    return answer


def _combine(basis, coeff):
    return _xor_rows(basis, _indices(coeff))


def _split_groups(chart, control_slices):
    """Recover private blocks up to coincident kernels over F_2."""
    private_mask = chart[0]
    parts = [[1 << i for i in _indices(private_mask)]]
    def probes():
        yield from control_slices
        for a, first in enumerate(control_slices):
            for second in control_slices[:a]:
                yield [v ^ w for v, w in zip(first, second)]
    for probe in probes():
        next_parts = []
        for part in parts:
            # Smaller pieces cannot split into two modules of size >=6.
            if len(part) < 12:
                next_parts.append(part)
                continue
            images = [_combine(probe, v) & private_mask for v in part]
            rels = _kernel_relations(images)
            if not rels or len(rels) == len(part):
                next_parts.append(part)
                continue
            left = [_combine(part, c) for c in rels]
            equations = []
            for k in left:
                for s in control_slices:
                    row = _combine(s, k)
                    equations.append(sum(((row & u).bit_count() & 1) << j
                                         for j, u in enumerate(part)))
            right_coeffs = _nullspace(equations, len(part))
            if len(right_coeffs) + len(rels) != len(part) or _rank(rels+right_coeffs) != len(part):
                raise ValueError("control-kernel split has no simultaneous orthogonal complement")
            right = [_combine(part, c) for c in right_coeffs]
            next_parts.extend((left, right))
        parts = next_parts
        if all(len(part) < 12 for part in parts):
            break
    return parts


def verify_private_basis_tensor(n, tensor, private):
    """Deterministic canonical rank-span verification, with only W supplied.

    Complete for hidden direct sums of nonsingular binary two-control
    pencils on blocks of dimension >=6 with spanning control forms. The
    source 3-form may include an arbitrary pure-control term. Equivalent
    local kernels are merged. Other inputs can pass the final exact
    geometric checks or raise ValueError.
    """
    private = tuple(private)
    if len(tensor) != n or any(len(a) != n for a in tensor):
        raise ValueError("invalid tensor shape")
    if not 0 < len(private) < n:
        raise ValueError("expected a nontrivial proper private space")
    chart = _chart(n, private)
    control_slices = _chart_control_slices(n, tensor, chart)
    parts = _split_groups(chart, control_slices)
    if any(len(part) < 6 for part in parts):
        raise ValueError("a detection block needs dimension at least six")
    directions = chart[2]
    groups = [[_combine(directions, v) for v in part] for part in parts]
    return _check_modules(n, groups, chart, control_slices), groups


def verify_private_basis(n, anf, private):
    """ANF interface for verify_private_basis_tensor."""
    return verify_private_basis_tensor(n, _cubic_slices(n, anf), private)
