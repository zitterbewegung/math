"""Paper values, elementary Markov invariance, scope and certificate binding."""
import copy
import unittest

from catalogue import projective
from colouring import Target, polynomial
from solver import discover, target, verify


class ColouringTests(unittest.TestCase):
    def setUp(self):
        self.conway = [4, [-1,-1,2,-1,2,-1,3,-2,-2,3,3]]
        self.kt = [4, [-1,-1,-1,-1,2,2,1,-3,2,2,-3,2,-3]]
        self.example = [[4, [1,1,-2,1,-2,1,3,-2,-2,3,3]],
                        [4, [1,1,1,2,-1,-1,3,-2,3,-2,3,3,-2]]]

    def test_eisermann_2007_example_2_18(self):
        _, gens, x = next(row for row in projective(7) if '.t1.' in row[0])
        group = Target({'generators': list(map(list, gens)), 'meridian': list(x)})
        for braid, multiplicity in [(self.conway,12), (self.kt,6)]:
            self.assertEqual(polynomial(braid, group),
                             [[list(range(8)), 1], [list(x), multiplicity]])

    def test_braid_and_markov_controls(self):
        n, word = self.example[0]
        for i in range(3):
            group = target(i)
            value = polynomial([n, word], group)
            self.assertIsNotNone(value)
            for b in [[n, word[2:]+word[:2]], [n, [2]+word+[-2]],
                      [n, word+[2,-2]], [n+1,word+[n]], [n+1,word+[-n]]]:
                self.assertEqual(polynomial(b, group), value)
            # The positive three-strand braid relation in a knot closure.
            self.assertEqual(polynomial([3,[1,2,1,2]], group),
                             polynomial([3,[2,1,2,2]], group))

    def test_unknown_and_replay(self):
        pair = self.example
        cert = discover(pair)
        self.assertEqual(verify(pair, cert), 'inequivalent')
        for wrong in [pair[::-1], [pair[0],pair[0]]]:
            with self.assertRaises(ValueError):
                verify(wrong, cert)
        tampered = copy.deepcopy(cert)
        tampered['polynomials'][0][0][1] += 1
        with self.assertRaises(ValueError):
            verify(pair, tampered)
        for field in ['polynomials', 'target', 'pair']:
            tampered = copy.deepcopy(cert)
            if field == 'polynomials':
                tampered['polynomials'][0][0][0][0] = False
            elif field == 'target':
                tampered['target']['meridian'][0] = True
            else:
                tampered['pair'][0][1][0] = True
            with self.assertRaises(ValueError):
                verify(pair, tampered)
        simple = [[1,[]], [2,[1,1,1]]]
        wrong_count = discover(simple)
        self.assertEqual(wrong_count['polynomials'][0][0][1], 1)
        wrong_count['polynomials'][0][0][1] = True
        with self.assertRaises(ValueError):
            verify(simple, wrong_count)
        for malformed in [[], [pair[0]], [pair[0], pair[0], pair[1]], [pair[0], [1, '']]]:
            with self.assertRaises(ValueError):
                discover(malformed)
        self.assertIsNone(discover([pair[0],pair[0]]))
        with self.assertRaises(ValueError):
            discover([[2,[]],pair[0]])
        self.assertIsNone(polynomial(pair[0], target(0), max_assignments=1))
        self.assertEqual(polynomial([1,[]], target(0)), [[list(range(5)), 1]])


if __name__ == '__main__':
    unittest.main()
