"""Exercise the single-pair CLI, including native certificate input binding."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


CLI = Path(__file__).with_name("compare_pair.py")
EXCHANGE_7_7 = [[4, [1, -2, 1, -2, 3, -2, 3]],
                [4, [-3, -3, -2, 1, -2, 1, 3, 2, 2]]]


class PairCommandTests(unittest.TestCase):
    def invoke(self, pair, *options):
        command = [sys.executable, str(CLI), str(pair), *map(str, options)]
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        return result.returncode, json.loads(result.stdout)

    def test_local_certificate_round_trip(self):
        with TemporaryDirectory() as td:
            folder = Path(td)
            pair, proof = folder / "pair.json", folder / "proof.json"
            pair.write_text(json.dumps(EXCHANGE_7_7))
            code, summary = self.invoke(pair, "--backend", "local", "--certificate", proof)
            self.assertEqual(code, 0, summary)
            self.assertEqual(summary["verdict"], "equivalent")
            self.assertEqual(json.loads(proof.read_text())["method"], "garside-closure")
            code, summary = self.invoke(pair, "--verify", proof)
            self.assertEqual((code, summary["status"]), (0, "verified"))

            pair.write_text("[[1,[]],[1,[]]]")
            code, summary = self.invoke(pair, "--verify", proof)
            self.assertEqual((code, summary["status"]), (2, "error"))
            self.assertNotIn("verdict", summary)

    def test_geometry_digest_rejected_before_worker(self):
        with TemporaryDirectory() as td:
            folder = Path(td)
            pair, proof = folder / "pair.json", folder / "proof.json"
            pair.write_text(json.dumps(EXCHANGE_7_7))
            proof.write_text(json.dumps({"input_sha256": "0" * 64}))
            code, summary = self.invoke(pair, "--backend", "geometry", "--verify", proof)
            self.assertEqual((code, summary["status"]), (2, "error"))
            self.assertNotIn("verdict", summary)


if __name__ == "__main__":
    unittest.main()
