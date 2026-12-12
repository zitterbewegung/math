"""Verify every conditional mass along a full PennyLane sample against an independent Walsh transform."""
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pennylane as qml
from fractions import Fraction
from grid_experiment import grid_gates


def reference(rows,cols):
    n=rows*cols
    x=np.arange(1<<n,dtype=np.int64)
    bits=[(x>>v)&1 for v in range(n)]
    wt=np.sum(bits,axis=0)
    sign=(wt%4==3).astype(np.int64)
    for v in range(n):
        if v%cols:
            sign ^= bits[v]*bits[v-1]
        if v>=cols:
            sign ^= bits[v]*bits[v-cols]
        if v%3==2:
            sign ^= bits[v]*bits[v-1]*bits[v-2]
    amplitudes=1-2*sign
    for v in range(n):
        half=1<<v
        block=amplitudes.reshape(-1,2*half)
        a=block[:,:half].copy(); b=block[:,half:].copy()
        block[:,:half]=a+b
        block[:,half:]=a-b
    return amplitudes**2


def main():
    rows,cols=3,4
    n=rows*cols
    gates=grid_gates(rows,cols)
    dev=qml.device("unified.exact",wires=n,seed=591112,
                   simulator_config={"enable_width_reduction":True,"max_seconds":60})
    @qml.set_shots(shots=1)
    @qml.qnode(dev,diff_method=None)
    def circuit():
        constructors={"H":qml.Hadamard,"CCZ":qml.CCZ,"CZ":qml.CZ}
        for op,*wires in gates:
            constructors[op](wires=wires)
        return qml.sample(wires=range(n))
    start=perf_counter()
    sample=circuit()[0].tolist()
    elapsed=perf_counter()-start
    weights=reference(rows,cols)
    denominator=1<<(2*n)
    assert int(sum(weights))==denominator
    plan=dev.compile_exact(qml.workflow.construct_tape(circuit)())
    event={}
    checks=[]
    for v,bit in enumerate(sample):
        event[v]=int(bit)
        low=sum(b<<j for j,b in event.items())
        target=Fraction(int(np.sum(weights[low::1<<(v+1)])),denominator)
        got=plan.event_probability(event)
        assert got==target and got>0
        checks.append(str(target))
    result=dict(wires=n,shape=[rows,cols],seed=591112,pennylane_sample=sample,shot_seconds=elapsed,
                prefix_masses=checks,event_calls=dev.last_stats['contraction'].get('weight_iqp_event_hits',0),
                width=dev.last_stats['contraction'].get('width_max_actual',0))
    path=Path(__file__).resolve().parents[1]/'results/sample_prefix_check.json'
    path.write_text(json.dumps(result,indent=2)+'\n')
    print(result)


if __name__=="__main__":
    main()
