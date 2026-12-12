import itertools
import random
import unittest
from fractions import Fraction
from math import comb

import numpy as np
import pennylane as qml

from unified_qsim import SimulatorConfig, UnifiedSimulator
from unified_qsim.by_weight import split_background, weight_sum
from unified_qsim.contraction import ZERO, add, unit
from unified_qsim.width_elimination import WidthConfig, try_eliminate


def brute(n, phase, stats=None):
    total = ZERO
    for assignment in range(1 << n):
        total = add(total, unit(sum(c for mask, c in phase.items() if assignment & mask == mask)))
    return total


def masks(n, degree):
    return [sum(1 << j for j in group) for group in itertools.combinations(range(n),degree)]


class WeightResearchTests(unittest.TestCase):
    def test_seeded_complex_dense_defects_against_exhaustive_sum(self):
        rng=random.Random(824)
        for n in range(5,10):
            for degree, coeff in ((2,2),(3,4),(4,4)):
                phase={m:coeff for m in masks(n,degree)}
                remove=rng.choice(list(phase))
                del phase[remove]
                for _ in range(n):
                    m=1 << rng.randrange(n)
                    phase[m]=rng.randrange(1,8)
                phase[0]=rng.randrange(8)
                bg=split_background(n,phase)
                self.assertIsNotNone(bg)
                self.assertEqual(weight_sum(n,bg,brute,{}),brute(n,phase))

    def test_nonperiodic_and_no_majority(self):
        self.assertIsNone(split_background(12,{m:1 for m in masks(12,2)}))
        for n in (6,8,10,12):
            phase={sum(1<<v for v in t):4 for t in itertools.combinations(range(n),3) if sum(t)%2==0}
            self.assertEqual(2*len(phase),comb(n,3))
            self.assertIsNone(split_background(n,phase))
            self.assertIsNone(try_eliminate(n,phase,WidthConfig(max_width=n-2)).value)

    def test_mixed_qnode_readout_rejects_stale_iqp_plan(self):
        labels=["a","b","c","d","e","f"]
        def build(dev):
            @qml.qnode(dev,diff_method=None)
            def circuit():
                for w in labels:
                    qml.Hadamard(w)
                for ix, triple in enumerate(itertools.combinations(labels,3)):
                    if ix != 0:
                        qml.CCZ(wires=triple)
                qml.T("e")
                for w in labels:
                    qml.Hadamard(w)
                return qml.expval(qml.X("b") @ qml.Y("e")), qml.probs(wires=["d","a"])
            return circuit
        a=qml.device("unified.exact",wires=labels,simulator_config={"enable_width_reduction":True})
        b=qml.device("default.qubit",wires=labels)
        actual, expected=build(a)(),build(b)()
        for x,y in zip(actual,expected):
            np.testing.assert_allclose(x,y,atol=1e-12)
        # Y basis extends the compiled circuit. Sampling must not reuse the Z plan.
        @qml.set_shots(shots=12)
        @qml.qnode(a,diff_method=None)
        def sampled():
            for w in labels:
                qml.Hadamard(w)
            for t in itertools.combinations(labels,3):
                qml.CCZ(wires=t)
            for w in labels:
                qml.Hadamard(w)
            return qml.sample(qml.X("b"))
        self.assertTrue(set(sampled()) <= {-1,1})

    def test_polynomial_fallback_after_width_decline(self):
        n=8
        diag=[("CCZ",*t) for t in itertools.combinations(range(n),3) if sum(t)%2==0]
        ops=[("H",i) for i in range(n)]+diag+[("H",i) for i in range(n)]
        sim=UnifiedSimulator(n,ops,config=SimulatorConfig(enable_width_reduction=True,width_limit=1))
        previous=UnifiedSimulator(n,ops)
        self.assertEqual(sim.probability(1),previous.probability(1))


class ColourDeviceTests(unittest.TestCase):
    def test_hidden_colour_plan_through_qnode_and_nonzero_input(self):
        n=12
        colours=[1,0,0,1,0,1,1,0,1,0,1,0]
        triples={t for t in itertools.combinations(range(n),3) if sum(colours[v] for v in t)%2==0}
        triples.symmetric_difference_update({(0,1,2),(3,4,5),(6,7,8),(9,10,11)})
        wires=list(range(n))
        initial=[int(v%4==1) for v in wires]
        def prepare():
            qml.BasisState(np.array(initial),wires=wires)
            for v in wires: qml.Hadamard(v)
            for triple in sorted(triples): qml.CCZ(wires=triple)
            qml.T(2)
            for v in wires: qml.Hadamard(v)
        dev=qml.device("unified.exact",wires=n,simulator_config={"enable_colour_reduction":True})
        @qml.qnode(dev,diff_method=None)
        def measured():
            prepare()
            return qml.expval(qml.Projector(initial,wires=wires))
        @qml.qnode(qml.device("default.qubit",wires=n),diff_method=None)
        def state():
            prepare()
            return qml.state()
        native=dev.compile_exact(qml.workflow.construct_tape(measured)())
        self.assertIsNotNone(native.colour_iqp)
        bits=sum(x<<v for v,x in enumerate(initial))
        statevector=state()
        expected=statevector[int("".join(map(str,initial)),2)]
        np.testing.assert_allclose(complex(native.amplitude(bits)),expected,atol=1e-13)
        np.testing.assert_allclose(measured(),abs(expected)**2,atol=1e-13)
        self.assertEqual(dev.last_stats["contraction"]["branches"],0)
        probs=np.abs(statevector.reshape((2,)*n))**2
        for event in ({0:0},{0:1,4:0},{2:1,5:1,9:0}):
            index=tuple(event.get(i,slice(None)) for i in range(n))
            np.testing.assert_allclose(float(native.event_probability(event)),probs[index].sum(),atol=1e-13)
        draw=native.sample(1,seed=101)[0]
        display_index=int("".join(str(draw>>i&1) for i in range(n)),2)
        self.assertGreater(probs.reshape(-1)[display_index],1e-16)
        self.assertGreater(native.stats()["contraction"]["weight_iqp_event_hits"],0)

        @qml.set_shots(shots=2)
        @qml.qnode(dev,diff_method=None)
        def sampled():
            prepare()
            return qml.sample(wires=wires)
        shots=sampled()
        self.assertEqual(shots.shape,(2,n))
        for row in shots:
            self.assertGreater(probs.reshape(-1)[int("".join(map(str,row.tolist())),2)],1e-16)
        self.assertGreater(dev.last_stats["contraction"]["weight_iqp_event_hits"],0)
