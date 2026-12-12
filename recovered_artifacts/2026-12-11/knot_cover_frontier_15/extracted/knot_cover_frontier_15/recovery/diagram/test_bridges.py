"""Dependency-free regression and certificate-tampering controls."""
import unittest

from bridge_check import braid_diagram, cut, faces, verify
from bridge_search import search


class BridgeTests(unittest.TestCase):
    def test_unknot_stabilizations(self):
        for g in (-1, 1):
            pair = [[1, []], [2, [g]]]
            self.assertTrue(verify(pair, search(pair)))

    def test_multiple_component_input(self):
        with self.assertRaisesRegex(ValueError, "single knot component"):
            braid_diagram([2, [1, 1]])

    def test_signed_generator_range(self):
        for g in (0, 2, -2, True):
            with self.assertRaisesRegex(ValueError, "generator"):
                braid_diagram([2, [g]])

    def test_virtual_intermediate(self):
        unknot = [1, []]
        cert = {"intermediate": [[3, 7, 1, 5]], "cuts": [None, None]}
        with self.assertRaisesRegex(ValueError, "non-spherical"):
            verify([unknot, unknot], cert)

    def test_missing_or_inconsistent_crossing(self):
        for w in ([1], [3, 3], [3, 0]):
            with self.assertRaises(ValueError):
                faces(w, False)

    def test_bridge_role_and_limits(self):
        diagram = braid_diagram([2, [1, 1, 1]])
        with self.assertRaisesRegex(ValueError, "mixed"):
            cut(diagram, 0, 2, True)
        with self.assertRaisesRegex(ValueError, "invalid cut"):
            cut(diagram, -1, 0, False)

    def test_52_published_cut_and_tampered_cuts(self):
        a = [3, [1, 1, 1, 2, -1, 2]]
        b = [4, [-1, 2, -3, 2, 2, 1, 2, 3, 2]]
        cert = {"intermediate": [], "cuts": [[[0, 2], [0, 5], False]]}
        self.assertTrue(verify([a, b], cert))
        for changes in ([[0, 2], [0, 4], False], [[0, 2], [0, 5], True], None):
            with self.assertRaises(ValueError):
                verify([a, b], {"intermediate": [], "cuts": [changes]})

    def test_wrong_endpoint(self):
        a = [3, [1, 1, 1, 2, -1, 2]]
        b = [4, [-1, 2, -3, 2, 2, 1, 2, 3, 2]]
        cert = search([a, b])
        mirrored_b = [b[0], [-g for g in b[1]]]
        with self.assertRaises(ValueError):
            verify([a, mirrored_b], cert)

    def test_classical_braid_relation(self):
        pair = [[3, [1, 2, 1, 2]], [3, [2, 1, 2, 2]]]
        self.assertTrue(verify(pair, search(pair)))


if __name__ == "__main__":
    unittest.main()
