"""Regression against published SageMath 10.10 braid normal-form examples.

Source: the Braid.left_normal_form examples in the SageMath Groups manual,
https://doc.sagemath.org/html/en/reference/groups/sage/groups/braid.html#sage.groups.braid.Braid.left_normal_form
The documented generator indices in the simple factors start at zero (s0, s1,
...). Input words use the signed one-based Artin alphabet. These are recorded
external reference values, so this test runs without a Sage installation.
"""

import unittest

from engine.garside import normal_form


def simple_permutation(width, indices):
    """Read a positive permutation braid from Sage's printed generator word."""
    labels = list(range(width))
    for i in indices:
        labels[i], labels[i + 1] = labels[i + 1], labels[i]
    return tuple(labels)


class SageReferenceTests(unittest.TestCase):
    def test_published_normal_forms(self):
        cases = [
            # Sage displays the first example for both libbraiding and artin.
            (6, [-2, 2, -4, -4, 4, -5, -1, 4, -1, 1], -1,
             [[0, 2, 1, 0, 3, 2, 1, 0, 4, 3, 2, 1], [3]]),
            (6, [-3], -1, [[0, 1, 2, 3, 4, 0, 1, 2, 3, 1, 2, 0, 1, 0]]),
            (3, [1, 2, -1], -1, [[1, 0], [0, 1]]),
            (3, [1, 2, 1], 1, []),
        ]
        for width, word, delta_power, simples in cases:
            with self.subTest(width=width, word=word):
                factors = tuple(simple_permutation(width, s) for s in simples)
                self.assertEqual(normal_form(width, word), (delta_power, factors))


if __name__ == "__main__":
    unittest.main()
