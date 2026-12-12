"""Run with python -m unittest no_poly_table.test_proof from project root."""
import builtins
from contextlib import contextmanager
import copy
import importlib
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch


@contextmanager
def block_general_solvers():
    forbidden = {'alexander','jones','bracket_certify','fast_solver','knot_solver','solver',
                 'decide','portfolio','cover_homology','spherogram','snappy','sage'}
    original = builtins.__import__
    def guarded(name, *args, **kwargs):
        if forbidden.intersection(name.split('.')):
            raise AssertionError(f'general solver or invariant import: {name}')
        return original(name, *args, **kwargs)
    with patch('builtins.__import__', guarded):
        yield


class ProofTests(unittest.TestCase):
    pair = [[2,[1,1,1]], [3,[1,1,1,-2]]]

    def test_gate_and_substitution(self):
        with block_general_solvers():
            proof = importlib.import_module('no_poly_table.proof')
            result = proof.confirm(self.pair, .8)
            cert = result['certificate']
            self.assertEqual((result['stage'],result['status']), ('words','verified'))
            self.assertEqual(proof.replay(self.pair, cert)['verdict'], 'equivalent')
            wrong = [self.pair[0], [2,[1]]]
            self.assertEqual(proof.replay(wrong, cert)['status'], 'invalid')
            forged = {**cert, 'pair':wrong}
            self.assertEqual(proof.replay(wrong, forged)['status'], 'invalid')
            self.assertEqual(proof.confirm(wrong)['verdict'], 'unknown')
            tampered = copy.deepcopy(cert)
            tampered['meeting_point'][1][0] = True
            self.assertEqual(proof.replay(self.pair,tampered)['status'], 'invalid')
            self.assertEqual(proof.replay(self.pair,{**cert,'method':'skein'})['status'], 'invalid')
            self.assertEqual(proof.confirm([[2,[]],[2,[]]])['status'], 'error')
            with patch.object(proof,'search_words',return_value=None):
                row = proof.confirm(self.pair)
                self.assertEqual((row['stage'],row['status']), ('narrow','verified'))
                self.assertEqual(proof.replay(wrong,{**row['certificate'],'pair':wrong})['status'],'invalid')
                real_bridge = proof.search_bridge
                with patch.object(proof,'search_bridge',side_effect=lambda pair, **kw:
                                  None if not kw['slack'] else real_bridge(pair, **kw)):
                    row = proof.confirm(self.pair)
                    self.assertEqual((row['stage'],row['status']), ('broad','verified'))

    def test_deadline_and_fresh_replay(self):
        from no_poly_table import proof
        with tempfile.TemporaryDirectory() as tmp:
            observed = Path(tmp)/'pids'
            def observe(action):
                def run(*args):
                    with observed.open('a') as f:
                        print(os.getpid(),file=f)
                    return action(*args)
                return run
            with patch.object(proof,'_search',observe(proof._search)), patch.object(proof,'_verify',observe(proof._verify)):
                self.assertEqual(proof.confirm(self.pair)['verdict'],'equivalent')
            self.assertEqual(len(set(observed.read_text().splitlines())), 2)
        with patch.object(proof,'_verify',side_effect=lambda *args: time.sleep(2)):
            row = proof.confirm(self.pair, .2)
            self.assertEqual((row['status'],row['certificate']),('timeout',None))
            self.assertLess(row['wall_seconds'],.4)
        with patch.object(proof,'_search',side_effect=lambda *args: time.sleep(2)):
            row = proof.confirm(self.pair,.2)
            self.assertEqual((row['status'],row['certificate']),('timeout',None))
            self.assertLess(row['wall_seconds'],.4)


if __name__ == '__main__':
    unittest.main()
