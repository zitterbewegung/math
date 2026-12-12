"""Exact binary matrix algebras with commutative semisimple quotient.

Matrices are tuples of row bitmasks. Algebra elements are coordinate masks in
the discovered word basis. No numerical linear algebra or trace radical test.
The radical algorithm is complete when A/J(A) is commutative; it explicitly
rejects other algebras. Certificate verification is independent of discovery.
"""
from dataclasses import dataclass
from typing import Tuple


def bits(x):
    while x:
        a = x & -x
        yield a.bit_length() - 1
        x ^= a


def identity(n):
    return tuple(1 << i for i in range(n))


def multiply_matrix(A, B):
    """A*B, with ordinary column-vector action."""
    rows = []
    for a in A:
        row = 0
        for i in bits(a):
            row ^= B[i]
        rows.append(row)
    return tuple(rows)


def add_matrix(A, B):
    return tuple(a ^ b for a, b in zip(A, B))


def inverse_matrix(A):
    n = len(A)
    rows, inv = list(A), list(identity(n))
    for j in range(n):
        i = next((i for i in range(j, n) if (rows[i] >> j) & 1), None)
        if i is None:
            raise ValueError("singular matrix")
        rows[i], rows[j] = rows[j], rows[i]
        inv[i], inv[j] = inv[j], inv[i]
        for i in range(n):
            if i != j and ((rows[i] >> j) & 1):
                rows[i] ^= rows[j]
                inv[i] ^= inv[j]
    return tuple(inv)


def transpose_columns(columns, n=None):
    """Rows of the matrix with the given packed columns."""
    if n is None:
        n = len(columns)
    return tuple(sum(((v >> i) & 1) << j for j, v in enumerate(columns))
                 for i in range(n))


def matrix_vector(A, v):
    return sum(((row & v).bit_count() & 1) << i for i, row in enumerate(A))


def pack(A):
    n = len(A)
    return sum(row << (n * i) for i, row in enumerate(A))


def unpack(v, n):
    mask = (1 << n) - 1
    return tuple((v >> (n * i)) & mask for i in range(n))


class BinarySpace:
    """Independent original vectors, with tracked elimination coordinates."""
    def __init__(self, vectors=()):
        self.vectors = []
        self.pivots = {}
        for v in vectors:
            self.add(v)

    def reduce(self, v):
        coefficients = 0
        while v:
            p = v.bit_length() - 1
            if p not in self.pivots:
                break
            row, expression = self.pivots[p]
            v ^= row
            coefficients ^= expression
        return v, coefficients

    def add(self, v):
        remainder, coefficients = self.reduce(v)
        if not remainder:
            return False
        k = len(self.vectors)
        self.vectors.append(v)
        self.pivots[remainder.bit_length() - 1] = (
            remainder, coefficients ^ (1 << k))
        return True

    def coordinates(self, v):
        remainder, coefficients = self.reduce(v)
        if remainder:
            raise ValueError("vector outside subspace")
        return coefficients

    def contains(self, v):
        return not self.reduce(v)[0]

    def __len__(self):
        return len(self.vectors)


def kernel_columns(columns):
    """Basis of the kernel of a linear map given by its packed columns."""
    pivots, kernel = {}, []
    for j, col in enumerate(columns):
        v, coefficient = col, 1 << j
        while v and v.bit_length() - 1 in pivots:
            row, expression = pivots[v.bit_length() - 1]
            v ^= row
            coefficient ^= expression
        if v:
            pivots[v.bit_length() - 1] = (v, coefficient)
        else:
            kernel.append(coefficient)
    return tuple(kernel)


def combine(columns, coefficients):
    result = 0
    for i in bits(coefficients):
        result ^= columns[i]
    return result


class UnsupportedSemisimpleQuotient(ValueError):
    """The algebra has a noncommutative semisimple quotient."""


@dataclass(frozen=True)
class RadicalCertificate:
    radical_basis: tuple
    powers: tuple
    nilpotence_index: int
    quotient_dimension: int
    commutator_dimension: int
    frobenius_exponent: int
    module_filtration: tuple
    adapted_basis: tuple
    quotient_basis: tuple
    component_idempotents: tuple
    component_degrees: tuple


class Quotient:
    """Coordinate model of A/I. The caller separately verifies idealness."""
    def __init__(self, algebra, ideal):
        self.algebra = algebra
        self.ideal = BinarySpace(ideal)
        self.complete = BinarySpace(self.ideal.vectors)
        self.basis = []
        for i in range(algebra.dimension):
            v = 1 << i
            if self.complete.add(v):
                self.basis.append(v)
        self.basis = tuple(self.basis)
        self.dimension = len(self.basis)
        self.one = self.project(algebra.one)

    def project(self, v):
        return self.complete.coordinates(v) >> len(self.ideal)

    def lift(self, v):
        return combine(self.basis, v)

    def multiply(self, a, b):
        return self.project(self.algebra.multiply(self.lift(a), self.lift(b)))

    def inverse(self, a):
        """Invert by its multiplication linear map; valid for any quotient."""
        columns = [self.multiply(a, 1 << i) for i in range(self.dimension)]
        linear_map = BinarySpace(columns)
        if len(linear_map) != self.dimension:
            raise ValueError("nonunit in algebra quotient")
        answer = linear_map.coordinates(self.one)
        if self.multiply(a, answer) != self.one or self.multiply(answer, a) != self.one:
            raise ArithmeticError("invalid quotient inverse")
        return answer

    def power(self, a, k):
        if k < 0:
            raise ValueError("negative power")
        out = self.one
        while k:
            if k & 1:
                out = self.multiply(out, a)
            k >>= 1
            if k:
                a = self.multiply(a, a)
        return out

    def frobenius_columns(self):
        return tuple(self.multiply(1 << i, 1 << i)
                     for i in range(self.dimension))


class MatrixAlgebra:
    def __init__(self, generators, n=None, max_dimension=None):
        self.generators = tuple(tuple(A) for A in generators)
        if n is None:
            if not self.generators:
                raise ValueError("supply n for the scalar algebra")
            n = len(self.generators[0])
        if n < 1 or any(len(A) != n or any(row < 0 or row >> n for row in A)
                        for A in self.generators):
            raise ValueError("invalid binary matrices")
        self.n = n
        self._space = BinarySpace([pack(identity(n))])
        for A in self.generators:
            self._space.add(pack(A))
        k = 0
        while k < len(self._space):
            A = unpack(self._space.vectors[k], n)
            k += 1
            for B in self.generators:
                self._space.add(pack(multiply_matrix(A, B)))
                if max_dimension is not None and len(self._space) > max_dimension:
                    raise OverflowError("matrix-algebra dimension budget exceeded")
        self.dimension = len(self._space)
        self.basis_matrices = tuple(unpack(v, n) for v in self._space.vectors)
        self.one = self._space.coordinates(pack(identity(n)))
        self.generator_coordinates = tuple(self.coordinates(A)
                                           for A in self.generators)
        self._products = {}

    def coordinates(self, A):
        if len(A) != self.n or any(row < 0 or row >> self.n for row in A):
            raise ValueError("invalid matrix")
        return self._space.coordinates(pack(A))

    def matrix(self, v):
        if v < 0 or v >> self.dimension:
            raise ValueError("invalid algebra coordinate mask")
        return unpack(combine(self._space.vectors, v), self.n)

    def multiply(self, a, b):
        if a < 0 or b < 0 or (a | b) >> self.dimension:
            raise ValueError("invalid algebra coordinate mask")
        result = 0
        for i in bits(a):
            for j in bits(b):
                key = (i, j)
                if key not in self._products:
                    self._products[key] = self.coordinates(multiply_matrix(
                        self.basis_matrices[i], self.basis_matrices[j]))
                result ^= self._products[key]
        return result

    def power(self, a, k):
        if k < 0:
            raise ValueError("negative power")
        out = self.one
        while k:
            if k & 1:
                out = self.multiply(out, a)
            k >>= 1
            if k:
                a = self.multiply(a, a)
        return out

    def ideal_closure(self, seeds):
        I = BinarySpace(seeds)
        k = 0
        while k < len(I):
            x = I.vectors[k]
            k += 1
            for g in self.generator_coordinates:
                I.add(self.multiply(g, x))
                I.add(self.multiply(x, g))
        return tuple(I.vectors)

    def is_ideal(self, vectors):
        I = BinarySpace(vectors)
        return all(I.contains(self.multiply(x, g)) and
                   I.contains(self.multiply(g, x))
                   for x in I.vectors for g in self.generator_coordinates)

    def ideal_powers(self, vectors):
        """Return bases I,I²,...,0, or raise if the ideal is not nilpotent."""
        I = tuple(BinarySpace(vectors).vectors)
        current = I
        powers = [current]
        while current:
            next_space = BinarySpace(self.multiply(a, b)
                                     for a in current for b in I)
            if len(next_space) >= len(current):
                raise ValueError("ideal is not nilpotent")
            current = tuple(next_space.vectors)
            powers.append(current)
        return tuple(powers)

    def _module_filtration(self, powers):
        filtration = [tuple(1 << i for i in range(self.n))]
        for P in powers:
            images = BinarySpace()
            for a in P:
                A = self.matrix(a)
                for j in range(self.n):
                    images.add(sum(((row >> j) & 1) << i
                                   for i, row in enumerate(A)))
            filtration.append(tuple(images.vectors))
        adapted = BinarySpace()
        for layer in reversed(filtration):
            for v in layer:
                adapted.add(v)
        if len(adapted) != self.n:
            raise ArithmeticError("incomplete module basis")
        return tuple(filtration), tuple(adapted.vectors)

    def _quotient_components(self, Q):
        F = Q.frobenius_columns()
        idempotent_basis = kernel_columns(tuple(c ^ (1 << i)
                                               for i, c in enumerate(F)))
        components = [Q.one]
        for e in idempotent_basis:
            split = []
            for p in components:
                x = Q.multiply(p, e)
                if x:
                    split.append(x)
                if p ^ x:
                    split.append(p ^ x)
            components = split
        degrees = [len(BinarySpace(Q.multiply(p, 1 << i)
                                   for i in range(Q.dimension)))
                   for p in components]
        return tuple(components), tuple(degrees)

    def radical_certificate(self):
        gens = self.generator_coordinates
        C = self.ideal_closure(self.multiply(a, b) ^ self.multiply(b, a)
                              for i, a in enumerate(gens) for b in gens[:i])
        try:
            self.ideal_powers(C)
        except ValueError as exc:
            raise UnsupportedSemisimpleQuotient(
                "non-nilpotent commutator ideal: semisimple quotient is "
                "noncommutative; this backend does not classify it") from exc
        Q = Quotient(self, C)
        F = Q.frobenius_columns()
        e = max(0, (Q.dimension - 1).bit_length())
        cols = tuple(1 << i for i in range(Q.dimension))
        for _ in range(e):
            cols = tuple(combine(F, c) for c in cols)
        K = kernel_columns(cols)
        J = tuple(BinarySpace(list(C) + [Q.lift(k) for k in K]).vectors)
        powers = self.ideal_powers(J)
        filtration, adapted = self._module_filtration(powers)
        semisimple = Quotient(self, J)
        idempotents, degrees = self._quotient_components(semisimple)
        cert = RadicalCertificate(
            radical_basis=J, powers=powers,
            nilpotence_index=len(powers),
            quotient_dimension=semisimple.dimension,
            commutator_dimension=len(C), frobenius_exponent=e,
            module_filtration=filtration, adapted_basis=adapted,
            quotient_basis=semisimple.basis,
            component_idempotents=idempotents, component_degrees=degrees)
        self.verify_certificate(cert)
        return cert

    def verify_certificate(self, cert):
        """Independent sufficient certificate for the FULL Jacobson radical.

        A nilpotent two-sided ideal lies in J(A). A commutative quotient with
        injective Frobenius is reduced, hence semisimple; therefore J(A) lies
        in that ideal as well. No discovery trace is trusted.
        """
        J = tuple(cert.radical_basis)
        if any(a < 0 or a >> self.dimension for a in J):
            raise ValueError("invalid radical coordinates")
        if len(BinarySpace(J)) != len(J) or not self.is_ideal(J):
            raise ValueError("radical basis is dependent or not an ideal")
        powers = self.ideal_powers(J)
        if powers != cert.powers or len(powers) != cert.nilpotence_index:
            raise ValueError("incorrect nilpotent-power certificate")
        Q = Quotient(self, J)
        if Q.dimension != cert.quotient_dimension or Q.basis != cert.quotient_basis:
            raise ValueError("incorrect quotient dimensions or basis")
        if any(Q.project(self.multiply(a, b) ^ self.multiply(b, a))
               for i, a in enumerate(self.generator_coordinates)
               for b in self.generator_coordinates[:i]):
            raise ValueError("quotient is not commutative")
        if kernel_columns(Q.frobenius_columns()):
            raise ValueError("quotient is not reduced")
        idem, degrees = self._quotient_components(Q)
        if idem != cert.component_idempotents or degrees != cert.component_degrees:
            raise ValueError("invalid quotient decomposition")
        if sum(degrees) != Q.dimension:
            raise ArithmeticError("quotient factors have wrong dimension")
        total = 0
        for i, p in enumerate(idem):
            if Q.multiply(p, p) != p:
                raise ValueError("quotient factor is not idempotent")
            if any(Q.multiply(p, q) for q in idem[:i]):
                raise ValueError("quotient factors are not orthogonal")
            total ^= p
        if total != Q.one:
            raise ValueError("quotient factors do not sum to identity")
        filtration, adapted = self._module_filtration(powers)
        if filtration != cert.module_filtration or adapted != cert.adapted_basis:
            raise ValueError("incorrect module filtration")
        return True


def gf4_multiply(a, b):
    out = 0
    while b:
        if b & 1:
            out ^= a
        b >>= 1
        a <<= 1
        if a & 4:
            a ^= 0b111
    return out


def gf4_block_matrix(entries):
    """Binary representation of a square GF(4) matrix, z²+z+1=0."""
    k = len(entries)
    if any(len(row) != k or any(x not in range(4) for x in row)
           for row in entries):
        raise ValueError("invalid GF(4) matrix")
    out = [0] * (2 * k)
    for i, row in enumerate(entries):
        for j, value in enumerate(row):
            for b in range(2):
                col = gf4_multiply(value, 1 << b)
                for a in bits(col):
                    out[2 * i + a] ^= 1 << (2 * j + b)
    return tuple(out)


def upper_triangular_gf4_generators(k=3):
    """Full upper-triangular Mat_k(GF4): quotient GF4^k, radical index k."""
    if k < 1:
        raise ValueError("invalid block count")
    generators = []
    for i in range(k):
        A = [[0] * k for _ in range(k)]
        A[i][i] = 2
        generators.append(gf4_block_matrix(A))
    for i in range(k - 1):
        A = [[0] * k for _ in range(k)]
        A[i][i + 1] = 1
        generators.append(gf4_block_matrix(A))
    return tuple(generators)
