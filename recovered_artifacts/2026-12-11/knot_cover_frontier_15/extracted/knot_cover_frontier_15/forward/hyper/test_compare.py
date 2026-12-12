"""Focused rejection tests for the local verified replay interface."""
import copy
import json
from pathlib import Path
import unittest
from compare import CertificateMismatch, solve, validate_braid


class CertificateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(Path(__file__).with_name("controls.json").read_text())[0]
        cls.cert = solve(cls.case, None, "discover")["certificate"]

    def test_replay_and_guards(self):
        self.assertTrue(solve(self.case, self.cert, "replay")["verified"])
        for key, replacement in (("id", "another-case"), ("input_sha256", "0" * 64),
                                 ("algorithm", "wrong"), ("decision", "equivalent"),
                                 ("signatures", ["bogus", "bogus"])):
            with self.subTest(key=key):
                altered = dict(self.cert, **{key: replacement})
                with self.assertRaises(CertificateMismatch):
                    solve(self.case, altered, "replay")
        with self.assertRaises(CertificateMismatch):
            solve(self.case, None, "replay")

    def test_changed_input_requires_new_certificate(self):
        case = copy.deepcopy(self.case)
        # Reversal of both generator signs yields a different literal input
        # even when the same unoriented complement could be reconstructed.
        case["pair"][0][1] = [-x for x in case["pair"][0][1]]
        with self.assertRaises(CertificateMismatch):
            solve(case, self.cert, "replay")

    def test_invalid_braids(self):
        for invalid in ([2, [2]], [2, [0]], [3, [1]], [1, []], [2, [1, 1]],
                        [True, [1]], [2, [True]]):
            with self.subTest(braid=invalid):
                with self.assertRaises(ValueError):
                    validate_braid(invalid)


if __name__ == "__main__":
    unittest.main()
