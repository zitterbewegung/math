"""Exact dynamic-nullity benchmark on interleaved Clifford+CCZ, with a GHZ spectator."""
from fractions import Fraction
import json
from pathlib import Path
from random import Random
from statistics import median
import sys
from time import perf_counter

import cirq
import numpy as np
import qsimcirq
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

sys.path.insert(0, str(Path(__file__).resolve().parent / "quantum_gadget_research"))
from dynamic_nullity import NullitySimulator, dense_gate
from static_sectors import StaticSectors


def fixture(n):
    active = [("H", q) for q in range(3)]
    for _ in range(11):
        active.append(("CCZ", 0, 1, 2))
        active.extend(("H", q) for q in range(3))
    spectator = [("H", 3)] + [("CNOT", q, q+1) for q in range(3, n-1)]
    return active, active + spectator


def dynamic(n, gates):
    sim = NullitySimulator(n)
    for name, *w in gates:
        sim.apply(name, *w)
    prob = sim.marginal([(0, 1), (n-1, 1)])
    rng = Random(733)
    def sample(shots):
        return [sum(b << q for q, b in enumerate(sim.sample(rng))) for _ in range(shots)]
    return prob, sample, sim.peak_nullity


def qsim(n, gates):
    wires = cirq.LineQubit.range(n)
    ops = {"H": cirq.H, "CNOT": cirq.CNOT, "CCZ": cirq.CCZ}
    circuit = cirq.Circuit(ops[name](*(wires[i] for i in w)) for name, *w in gates)
    vector = qsimcirq.QSimSimulator(
        qsim_options=qsimcirq.QSimOptions(cpu_threads=1, max_fused_gate_size=4)
    ).simulate(circuit, qubit_order=wires[::-1]).final_state_vector
    mask = (1 << (n-1)) | 1
    mass = np.abs(vector)**2
    prob = float(mass[(np.arange(len(vector)) & mask)==mask].sum(dtype=np.float64))
    def sample(shots):
        cdf = np.cumsum(mass,dtype=np.float64)
        return np.searchsorted(cdf,np.random.default_rng(733).random(shots)*cdf[-1],side="right").tolist()
    return prob, sample, None


def aer(n, gates):
    qc = QuantumCircuit(n)
    for name, *w in gates:
        if name == "CCZ":
            qc.h(w[-1])
            qc.ccx(*w)
            qc.h(w[-1])
        elif name == "CNOT":
            qc.cx(*w)
        else:
            qc.h(*w)
    qc.save_probabilities([0,n-1])
    qc.save_matrix_product_state()
    engine = AerSimulator(method="matrix_product_state",max_parallel_threads=1,
                          matrix_product_state_truncation_threshold=0.,
                          mps_sample_measure_algorithm="mps_apply_measure",seed_simulator=733)
    data = engine.run(qc,shots=None).result().data()
    prob = float(data["probabilities"][3])
    def sample(shots):
        circuit = QuantumCircuit(n)
        circuit.set_matrix_product_state(data["matrix_product_state"])
        circuit.measure_all()
        counts = engine.run(circuit,shots=shots,memory=True).result().get_memory()
        return [int(s,2) for s in counts]
    return prob, sample, None


def main():
    records = []
    for n in (18,128):
        active, gates = fixture(n)
        oracle = [(1,0)] + [(0,0)]*7
        for name, *w in active:
            oracle=dense_gate(oracle,name,w)
        weights = [a*a+b*b for a,b in oracle]
        target = Fraction(sum(weights[1::2]),2*sum(weights))
        try:
            StaticSectors(n,[("CX",*g[1:]) if g[0]=="CNOT" else g for g in gates])
        except ValueError as ex:
            assert str(ex)=="No static radical certificate for this circuit"
            static = "declined"
        else:
            static = "accepted"
        for name, run in (("dynamic",dynamic),("aer_mps",aer),("qsim",qsim)):
            if name=="qsim" and n>18:
                continue
            setup=[]; warm=[]
            for _ in range(3):
                start=perf_counter()
                prob, sampler, nullity=run(n,gates)
                setup.append(perf_counter()-start)
                start=perf_counter()
                samples=sampler(1000)
                warm.append(perf_counter()-start)
                assert len(samples)==1000 and all(
                    weights[y&7] and (y>>3) in (0,(1<<(n-3))-1) for y in samples)
                if name == "dynamic":
                    assert prob == target
                else:
                    assert abs(prob - float(target)) < 1e-5
            row=dict(n=n,gates=len(gates),backend=name,static_certificate=static,
                     exact_probability=str(target),returned_probability=float(prob),
                     peak_nullity=nullity,cold_s=median(setup),warm_1000_s=median(warm),
                     cold_trials_s=setup,warm_trials_s=warm,checked_draws=3000)
            records.append(row)
            print(json.dumps(row),flush=True)
    Path(__file__).with_name("nullity_results.json").write_text(json.dumps(records,indent=2)+"\n")


if __name__=="__main__":
    main()
