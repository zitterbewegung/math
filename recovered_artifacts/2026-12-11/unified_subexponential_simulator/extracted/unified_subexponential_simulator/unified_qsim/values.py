"""Exact amplitudes and real numbers for Clifford+T phase sums.

An amplitude is (a0+a1*w+a2*w**2+a3*w**3)/sqrt(2)**h,
where w=exp(i*pi/4). Probabilities are in Q(sqrt(2)). No floating
point arithmetic is used for contraction, comparison, or sampling.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import sqrt


@dataclass(frozen=True)
class ExactReal:
    """The exact real number a+b*sqrt(2), with rational a and b."""

    a: Fraction = Fraction(0)
    b: Fraction = Fraction(0)

    def __post_init__(self):
        object.__setattr__(self, "a", Fraction(self.a))
        object.__setattr__(self, "b", Fraction(self.b))

    @staticmethod
    def coerce(value):
        return value if isinstance(value, ExactReal) else ExactReal(Fraction(value))

    def __add__(self, other):
        other = self.coerce(other)
        return ExactReal(self.a + other.a, self.b + other.b)

    __radd__ = __add__

    def __neg__(self):
        return ExactReal(-self.a, -self.b)

    def __sub__(self, other):
        return self + -self.coerce(other)

    def __rsub__(self, other):
        return self.coerce(other) - self

    def __mul__(self, other):
        other = self.coerce(other)
        return ExactReal(self.a * other.a + 2 * self.b * other.b,
                         self.a * other.b + self.b * other.a)

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = self.coerce(other)
        norm = other.a * other.a - 2 * other.b * other.b
        if not norm:
            raise ZeroDivisionError("division by zero in Q(sqrt(2))")
        return self * ExactReal(other.a / norm, -other.b / norm)

    def sign(self):
        a, b = self.a, self.b
        if not b:
            return (a > 0) - (a < 0)
        if not a:
            return (b > 0) - (b < 0)
        if a > 0 and b > 0:
            return 1
        if a < 0 and b < 0:
            return -1
        d = a * a - 2 * b * b
        return ((d > 0) - (d < 0)) * (1 if a > 0 else -1)

    def __lt__(self, other):
        return (self - other).sign() < 0

    def __le__(self, other):
        return (self - other).sign() <= 0

    def __gt__(self, other):
        return (self - other).sign() > 0

    def __ge__(self, other):
        return (self - other).sign() >= 0

    def __float__(self):
        return float(self.a) + float(self.b) * sqrt(2)

    def __eq__(self, other):
        if isinstance(other, ExactReal):
            return self.a == other.a and self.b == other.b
        if isinstance(other, (int, Fraction)):
            return self.b == 0 and self.a == other
        return NotImplemented

    def __hash__(self):
        return hash(self.a) if not self.b else hash((self.a, self.b))

    def as_fraction(self):
        if self.b:
            raise ValueError("this exact number contains a nonzero sqrt(2) term")
        return self.a

    def to_dict(self):
        return {"rational": str(self.a), "sqrt2": str(self.b)}

    def __str__(self):
        if not self.b:
            return str(self.a)
        return f"({self.a}) + ({self.b})*sqrt(2)"


def cyclotomic_real(coefficients, denominator_exponent=0):
    """Convert a real cyclotomic integer divided by 2**exponent."""
    a, b, c, d = coefficients
    if c != 0 or d != -b:
        raise ArithmeticError(f"expected an exactly real value, got {coefficients}")
    scale = 1 << denominator_exponent
    return ExactReal(Fraction(a, scale), Fraction(b, scale))


@dataclass(frozen=True)
class ExactAmplitude:
    coefficients: tuple[int, int, int, int]
    sqrt2_exponent: int

    def to_complex(self):
        scale = 1 << (self.sqrt2_exponent // 2)
        a, b, c, d = [float(Fraction(x, scale)) for x in self.coefficients]
        result = complex(a + (b - d) / sqrt(2), c + (b + d) / sqrt(2))
        return result / (sqrt(2) if self.sqrt2_exponent % 2 else 1)

    def __complex__(self):
        return self.to_complex()

    def squared_abs(self):
        # Conjugation maps (a,b,c,d) to (a,-d,-c,-b).
        a, b, c, d = self.coefficients
        conjugate = (a, -d, -c, -b)
        product = [0, 0, 0, 0]
        for i, x in enumerate(self.coefficients):
            for j, y in enumerate(conjugate):
                k = i + j
                product[k % 4] += x * y * (-1 if k >= 4 else 1)
        return cyclotomic_real(tuple(product), self.sqrt2_exponent)

    def to_dict(self):
        return {"coefficients": list(self.coefficients),
                "sqrt2_exponent": self.sqrt2_exponent}


def exact_bernoulli(probability, rng):
    """Sample an algebraic Bernoulli using exact dyadic interval comparisons.

    Random bits refine a uniform point in [0,1). The decision is made when
    its whole interval lies on one side of the probability. This terminates
    almost surely; no floating point threshold or signed path is sampled.
    """
    p = ExactReal.coerce(probability)
    if p < 0 or p > 1:
        raise ArithmeticError(f"invalid probability {p}")
    if p.sign() == 0:
        return False
    if (p - 1).sign() == 0:
        return True
    numerator = bits = 0
    while True:
        numerator = (numerator << 32) | rng.getrandbits(32)
        bits += 32
        denominator = 1 << bits
        if p <= Fraction(numerator, denominator):
            return False
        if p >= Fraction(numerator + 1, denominator):
            return True
