"""Exercise the small published 7_4 bridge and its rejection controls."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from exchange_moves import METHOD, replay
from lift import trace

ROOT = Path(__file__).resolve().parents[2]


class ExchangeReplayTest(unittest.TestCase):
    def setUp(self):
        rows = json.loads((ROOT / "forward/alternate/exchange_benchmark.json").read_text())
        self.pair = next(r["pair"] for r in rows if r["id"] == "exchange-7_4")
        self.cert = {
            "method": METHOD, "verdict": "equivalent", "pair": deepcopy(self.pair),
            "moves": [{"alpha": [1, 1, 2, -1], "beta": [2, 2, 3, -2, 3],
                       "conjugator": [], "turns": -1}, None],
            "conjugator": [1, 1, 3, 2, 1],
        }

    def test_verified_nonconjugate_source_pair(self):
        self.assertEqual([trace(n, w) for n, w in self.pair], [93, 84])
        self.assertEqual(replay(self.pair, self.cert), "equivalent")

    def test_wrong_exposure_conjugator(self):
        self.cert["moves"][0]["conjugator"] = [2]
        with self.assertRaises(ValueError):
            replay(self.pair, self.cert)

    def test_wrong_exchanged_end(self):
        self.cert["moves"][0]["turns"] = 1
        with self.assertRaises(ValueError):
            replay(self.pair, self.cert)

    def test_wrong_join(self):
        self.cert["conjugator"] = []
        with self.assertRaises(ValueError):
            replay(self.pair, self.cert)

    def test_generator_outside_subgroup(self):
        self.cert["moves"][0]["alpha"] += [3, -3]
        with self.assertRaises(ValueError):
            replay(self.pair, self.cert)

    def test_substituted_input(self):
        self.cert["pair"][0][1] += [3, -3]
        with self.assertRaises(ValueError):
            replay(self.pair, self.cert)


if __name__ == "__main__":
    unittest.main()
