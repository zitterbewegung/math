"""Classical oriented knot signature by the Gordon–Litherland formula.

Positive trefoils have signature -2. Only Spherogram's planar diagram data is
used. The form is reduced by exact symmetric, fraction-free elimination.
"""
from spherogram import Link


def _inertia_signature(matrix):
    # At step k the active matrix is the actual Schur complement multiplied
    # by the previous nonzero pivot (a signed leading minor). Bareiss division
    # by that minor is exact. Symmetric basis permutations preserve inertia.
    a = [r[:] for r in matrix]
    n = len(a)
    previous = 1
    result = 0
    for k in range(n):
        pivot = next((i for i in range(k,n) if a[i][i]), None)
        if pivot is None:
            # A nonzero form with zero diagonal acquires a diagonal pivot by
            # replacing basis vector e_i by e_i + e_j, an integral congruence.
            pair = next(((i,j) for i in range(k,n) for j in range(i+1,n) if a[i][j]), None)
            if pair is None:
                break
            pivot, j = pair
            a[pivot][pivot] = 2*a[pivot][j]
            for i in range(k,n):
                if i != pivot:
                    a[i][pivot] = a[pivot][i] = a[i][pivot] + a[i][j]
        if pivot != k:
            a[k], a[pivot] = a[pivot], a[k]
            for row in a:
                row[k], row[pivot] = row[pivot], row[k]
        d = a[k][k]
        result += 1 if (d > 0) == (previous > 0) else -1
        for i in range(k+1,n):
            for j in range(i,n):
                entry, remainder = divmod(d*a[i][j] - a[i][k]*a[k][j], previous)
                if remainder:
                    raise ArithmeticError('inexact Bareiss division')
                a[i][j] = a[j][i] = entry
        previous = d
    return result


def _goeritz(link):
    faces = link.faces()
    face = {corner:i for i,region in enumerate(faces) for corner in region}
    parent = list(range(len(faces)))
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    signed_edges = []
    for c in link.crossings:
        for i, incidence in [(0,1),(1,-1)]:
            u, v = face[c,i], face[c,i+2]
            parent[root(u)] = root(v)
            signed_edges.append((u, v, incidence, c.sign))
    colors = {}
    for i in range(len(faces)):
        colors.setdefault(root(i), []).append(i)
    if len(colors) != 2:
        raise ValueError('expected a connected checkerboard knot diagram')
    regions = min(colors.values(), key=lambda r:(len(r),r[0]))
    labels = {r:i for i,r in enumerate(regions)}
    # Omit the last row and column of the signed Laplacian. A loop has no
    # Laplacian contribution, but its crossing may still enter the correction.
    n = len(regions)-1
    matrix = [[0]*n for _ in range(n)]
    correction = 0
    for u, v, incidence, crossing_sign in signed_edges:
        if u not in labels:
            continue
        if crossing_sign == incidence:
            correction += incidence
        i, j = labels[u], labels[v]
        if i != j:
            if i < n:
                matrix[i][i] += incidence
            if j < n:
                matrix[j][j] += incidence
            if max(i,j) < n:
                matrix[i][j] -= incidence
                matrix[j][i] -= incidence
    return matrix, correction


def signature(braid):
    """Return the exact Gordon–Litherland signature of a one-component braid."""
    if not isinstance(braid,(list,tuple)) or len(braid)!=2:
        raise ValueError('expected [strand count, signed word]')
    n, word = braid
    if (type(n) is not int or n<1 or not isinstance(word,(list,tuple)) or
            any(type(g) is not int or not 0<abs(g)<n for g in word)):
        raise ValueError('invalid braid')
    if not word:
        if n == 1:
            return 0
        raise ValueError('closure has multiple components')
    if max(map(abs,word))+1 != n:
        raise ValueError('closure has unused strands')
    link = Link(braid_closure=list(word))
    if len(link.link_components) != 1:
        raise ValueError('closure has multiple components')
    form, correction = _goeritz(link)
    return _inertia_signature(form) - correction
