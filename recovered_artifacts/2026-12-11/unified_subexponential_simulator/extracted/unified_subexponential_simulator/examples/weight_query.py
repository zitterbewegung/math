"""Selected and marginal probabilities for a dense six-qubit IQP circuit."""
from itertools import combinations
import numpy as np
import pennylane as qml


def prepare():
    for wire in range(6):
        qml.Hadamard(wire)
    for triple in combinations(range(6),3):
        if triple not in ((0,1,2),(3,4,5)):
            qml.CCZ(wires=triple)
    qml.CZ(wires=[2,3])
    for wire in range(6):
        qml.Hadamard(wire)


def main():
    device=qml.device("unified.exact",wires=6,seed=17,
                      simulator_config={"enable_width_reduction":True})
    @qml.qnode(device,diff_method=None)
    def circuit():
        prepare()
        return qml.expval(qml.Projector([0]*6,wires=range(6))),qml.probs(wires=[1,3])

    p0,marginal=circuit()
    assert np.isclose(sum(marginal),1)
    exact=device.compile_exact(qml.workflow.construct_tape(circuit)())
    print("Selected probability",p0,"exact",exact.probability(0))
    print("Two-wire marginal",marginal)
    print("One full-register native sample",format(exact.sample(1,seed=17)[0],"06b"))
    print("Counters",exact.stats()["contraction"])


if __name__=="__main__":
    main()
