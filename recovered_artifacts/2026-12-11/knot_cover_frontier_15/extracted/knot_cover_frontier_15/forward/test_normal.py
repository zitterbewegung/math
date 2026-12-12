"""Independent short-word and presentation checks for the classical normal form."""
from itertools import product
import random
import unittest

from engine.garside import equivalent, normal_form


def _reduce(word):
    out = []
    for letter in word:
        if out and out[-1] == -letter:
            out.pop()
        else:
            out.append(letter)
    return tuple(out)


def _inverse(word):
    return tuple(-v for v in reversed(word))


def _artin(n, word):
    """Faithful action on free group generators, using explicit reduced words."""
    colors = [(j,) for j in range(1, n + 1)]
    for g in word:
        i = abs(g) - 1
        x, y = colors[i:i + 2]
        if g > 0:
            colors[i:i + 2] = (y, _reduce(_inverse(y) + x + y))
        else:
            colors[i:i + 2] = (_reduce(x + y + _inverse(x)), x)
    return tuple(colors)


class NormalFormTests(unittest.TestCase):
    def test_exhaustive_against_artin(self):
        for n, max_length in ((2, 6), (3, 5), (4, 4)):
            forms, actions = {}, {}
            alphabet = tuple(g for g in range(1 - n, n) if g)
            for length in range(max_length + 1):
                for word in product(alphabet, repeat=length):
                    form = normal_form(n, word)
                    action = _artin(n, word)
                    self.assertEqual(actions.setdefault(form, action), action)
                    self.assertEqual(forms.setdefault(action, form), form)

    def test_delta_trailing_inverses_and_centrality(self):
        rng = random.Random(397)
        for n in range(2, 8):
            delta = tuple(i for width in reversed(range(1, n)) for i in range(1, width + 1))
            self.assertEqual(normal_form(n, delta), (1, ()))
            self.assertEqual(normal_form(n, _inverse(delta)), (-1, ()))
            w = tuple(rng.choice((-1, 1)) * rng.randrange(1, n) for _ in range(24))
            self.assertTrue(equivalent(n, w + _inverse(w), ()))
            self.assertTrue(equivalent(n, delta + delta + w, w + delta + delta))
            for i in range(1, n - 1):
                self.assertTrue(equivalent(n, w + (i, i + 1, i), w + (i + 1, i, i + 1)))
            for i in range(1, n - 2):
                self.assertTrue(equivalent(n, (i, i + 2) + w, (i + 2, i) + w))

    def test_api(self):
        self.assertEqual(normal_form(1, ()), (0, ()))
        self.assertEqual(normal_form(2, iter((1, 1, -1))), (1, ()))
        self.assertEqual(normal_form(3, (1, 2)), (0, ((1, 2, 0),)))
        for n, w in ((0, ()), (1, (1,)), (3, (0,)), (4, (-4,))):
            with self.assertRaises(ValueError):
                normal_form(n, w)


if __name__ == "__main__":
    unittest.main()
