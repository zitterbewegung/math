"""Certified invariant Lagrangians via the radical of a binary polar algebra.

Complete for a nonsingular alternating base form whose relative-operator
algebra has commutative semisimple quotient. This does not discover the
private variable space or a nonsingular member of a singular-base pencil.
"""
from backend import (BinarySpace, MatrixAlgebra, combine, identity,
                     inverse_matrix, kernel_columns, matrix_vector,
                     multiply_matrix)


def pairing(B, u, v):
    return (u & matrix_vector(B, v)).bit_count() & 1


def restrict_form(B, columns):
    return tuple(sum(pairing(B, u, v) << j for j, v in enumerate(columns))
                 for u in columns)


def orthogonal_basis(B, U):
    n = len(B)
    constraints = [matrix_vector(B, u) for u in U]
    columns = tuple(sum(((row >> j) & 1) << i
                        for i, row in enumerate(constraints)) for j in range(n))
    return kernel_columns(columns)


def verify_lagrangian(mats, U):
    n = len(mats[0])
    if len(U) != n // 2 or len(BinarySpace(U)) != n // 2:
        raise ValueError("incorrect Lagrangian dimension")
    if any(pairing(B, u, v) for B in mats for u in U for v in U):
        raise ValueError("subspace is not simultaneously isotropic")
    inv0 = inverse_matrix(mats[0])
    space = BinarySpace(U)
    for B in mats[1:]:
        R = multiply_matrix(inv0, B)
        if any(not space.contains(matrix_vector(R, u)) for u in U):
            raise ValueError("subspace is not invariant")
    return True


def invariant_lagrangian(mats):
    """Return (basis columns, independently verified recursion metadata).

    If J^ell=0, U=J^ceil(ell/2)V is invariant and isotropic. Recurse on
    U-perp/U. For J=0, every cyclic orbit is isotropic because the reduced
    commutative algebra has surjective Frobenius. All field arithmetic is
    exact over F2. No search over subspaces or random choice is performed.
    """
    mats = tuple(tuple(B) for B in mats)
    if not mats:
        raise ValueError("no polar forms")
    n = len(mats[0])
    if n % 2 or any(len(B) != n for B in mats):
        raise ValueError("invalid alternating dimensions")
    for B in mats:
        if any(row < 0 or row >> n for row in B):
            raise ValueError("invalid packed form")
        if any((B[i] >> i) & 1 for i in range(n)) or any(
                ((B[i] >> j) ^ (B[j] >> i)) & 1
                for i in range(n) for j in range(i)):
            raise ValueError("form is not alternating")
    if not n:
        return [], []
    inv0 = inverse_matrix(mats[0])
    relative = tuple(multiply_matrix(inv0, B) for B in mats[1:])
    algebra = MatrixAlgebra(relative, n=n)
    cert = algebra.radical_certificate()
    level = {
        "dimension": n, "algebra_dimension": algebra.dimension,
        "radical_dimension": len(cert.radical_basis),
        "nilpotence_index": cert.nilpotence_index,
        "quotient_dimension": cert.quotient_dimension,
        "quotient_field_degrees": list(cert.component_degrees),
        "module_dimensions": list(map(len, cert.module_filtration)),
        "certificate_verified": algebra.verify_certificate(cert),
    }
    if cert.radical_basis:
        k = (cert.nilpotence_index + 1) // 2
        U = list(cert.module_filtration[k])
        if not U or len(U) > n // 2:
            raise ArithmeticError("invalid radical isotropic layer")
        if any(pairing(mats[0], u, v) for u in U for v in U):
            raise ArithmeticError("radical layer is not isotropic")
        span = BinarySpace(U)
        Q = []
        for v in orthogonal_basis(mats[0], U):
            if span.add(v):
                Q.append(v)
        level["isotropic_layer_power"] = k
        level["isotropic_layer_dimension"] = len(U)
        if Q:
            quotient_forms = tuple(restrict_form(B, Q) for B in mats)
            sub, trace = invariant_lagrangian(quotient_forms)
            U += [combine(Q, v) for v in sub]
        else:
            trace = []
    else:
        U = []
        while len(U) < n // 2:
            space = BinarySpace(U)
            v = next((v for v in orthogonal_basis(mats[0], U)
                      if not space.contains(v)), None)
            if v is None:
                raise ArithmeticError("no semisimple orbit extension")
            space.add(v)
            i = len(U)
            while i < len(space):
                v = space.vectors[i]
                i += 1
                for R in relative:
                    space.add(matrix_vector(R, v))
            U = list(space.vectors)
            if len(U) > n // 2 or any(pairing(B, a, b)
                                      for B in mats for a in U for b in U):
                raise ArithmeticError("semisimple orbit is not isotropic")
        trace = []
    verify_lagrangian(mats, U)
    level["lagrangian_verified"] = True
    return U, [level] + trace
