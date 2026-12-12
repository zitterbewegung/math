import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "engine"))
from closure_normal import closure_proof, replay_normal
from simplify import normalize
from knot_solver import replay, solve


class ClosureTests(unittest.TestCase):
    def test_published_example_and_corruption(self):
        raw = [r for r in json.loads((ROOT/"alternate/published_four_braids.json").read_text())
               if r["knot"] == "7_7"][0]
        pair = [[4, raw["katlas"]], [4, raw["shinjo_stoimenow"]]]
        cert = solve(pair, 0)
        self.assertEqual(cert["method"], "garside-closure")
        self.assertEqual(replay(pair, json.loads(json.dumps(cert))), "equivalent")
        for field, bad_value in [("cuts", [0,0]), ("form", [20, []]), ("paths", [[], []]),
                                 ("verdict","inequivalent")]:
            changed = dict(cert)
            changed[field] = bad_value
            with self.assertRaises(ValueError):
                replay_normal(pair, changed)

    def test_malformed_input_rejected(self):
        raw = json.loads((ROOT/"alternate/published_four_braids.json").read_text())[4]
        pair = [[4, raw["katlas"]], [4, raw["shinjo_stoimenow"]]]
        cert = solve(pair, 0)
        pair = copy.deepcopy(pair)
        pair[0][1][0] = True
        with self.assertRaises(ValueError):
            replay(pair, cert)

    def test_unequal_forms_are_inconclusive(self):
        pair = [[2,[1,1,1]], [2,[-1,-1,-1]]]
        self.assertIsNone(closure_proof(pair, [normalize(b) for b in pair]))
        self.assertEqual(solve(pair, 0)["verdict"], "inequivalent")

    def test_bad_path_rejected(self):
        raw = json.loads((ROOT/"alternate/published_four_braids.json").read_text())[4]
        pair = [[4, raw["katlas"]], [4, raw["shinjo_stoimenow"]]]
        cert = copy.deepcopy(solve(pair, 0))
        cert["paths"][0].insert(1,[2,[1,1,1]])
        with self.assertRaises(ValueError):
            replay(pair, cert)
