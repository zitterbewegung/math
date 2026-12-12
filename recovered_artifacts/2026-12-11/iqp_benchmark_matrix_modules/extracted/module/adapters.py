"""Public adapters. All receive only n and the same explicit phase ANF."""
from pathlib import Path
import os
import sys
from random import Random
SEED=441

def adapter(method):
    if method == "module":
        sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"vendor"/"iqp_geometry"))
        from geometry import GeometryPlan
        def make(n, terms):
            plan=GeometryPlan(n,terms,seed=42)
            rng=Random(SEED)
            return dict(probabilities=lambda ys:[plan.probability(y) for y in ys],
                        sample=lambda shots:[plan.sample(rng) for _ in range(shots)],
                        meta=plan.metadata)
        return make
    if method == "walsh":
        from fractions import Fraction
        import numpy as np
        def dense_walsh(n, terms):
            # Möbius truth-table construction followed by a signed Walsh transform.
            truth = np.zeros(1 << n, dtype=np.int8)
            truth[list(terms)] = 1
            for bit in range(n):
                half = 1 << bit
                blocks = truth.reshape(-1, 2 * half)
                blocks[:, half:] ^= blocks[:, :half]
            values = 1 - 2 * truth.astype(np.int64)
            for bit in range(n):
                half = 1 << bit
                blocks = values.reshape(-1, 2 * half)
                left, right = blocks[:, :half].copy(), blocks[:, half:].copy()
                blocks[:, :half], blocks[:, half:] = left + right, left - right
            return values
        def make(n, terms):
            gaps = dense_walsh(n,terms)
            normalizer=1<<(2*n)
            def sample(shots):
                cdf=np.cumsum(gaps*gaps,dtype=np.int64)
                assert cdf[-1]==normalizer
                rng=Random(SEED)
                return list(map(int,np.searchsorted(cdf,[rng.randrange(normalizer) for _ in range(shots)],side="right")))
            return dict(probabilities=lambda ys:[Fraction(int(gaps[y])**2,normalizer) for y in ys],
                        sample=sample)
        return make
    external=baseline(method)
    return lambda n, terms: external(n, [t for t in terms if t])

def positions(mask):
    return [i for i in range(mask.bit_length()) if mask >> i & 1]


def matrix_samples(state, shots, *, reverse=False):
    import numpy as np
    cdf = np.cumsum(np.abs(state.reshape(-1))**2, dtype=np.float64)
    draws = np.random.default_rng(SEED).random(shots) * cdf[-1]
    indices = np.searchsorted(cdf, draws, side="right")
    n = (len(cdf)-1).bit_length()
    return [int(f"{i:0{n}b}"[::-1],2) for i in indices] if reverse else list(map(int,indices))


def qiskit_circuit(n, terms, mps=False):
    from qiskit import QuantumCircuit
    qc=QuantumCircuit(n)
    qc.h(range(n))
    for mask in terms:
        q=positions(mask)
        if len(q)==1:
            qc.z(*q)
        elif len(q)==2:
            qc.cz(*q)
        elif mps:
            qc.h(q[-1])
            qc.ccx(*q)
            qc.h(q[-1])
        else:
            qc.ccz(*q)
    qc.h(range(n))
    return qc


def baseline(method):
    if method=="qsim":
        import cirq
        import qsimcirq
        def make(n, terms):
            wires = cirq.LineQubit.range(n)
            gates=(None,cirq.Z,cirq.CZ,cirq.CCZ)
            ops = [(cirq.H(w) for w in wires),
                   (gates[m.bit_count()](*(wires[i] for i in positions(m))) for m in terms),
                   (cirq.H(w) for w in wires)]
            qc=cirq.Circuit(*ops)
            sim=qsimcirq.QSimSimulator(qsim_options=qsimcirq.QSimOptions(cpu_threads=1,max_fused_gate_size=4))
            vector=sim.simulate(qc,qubit_order=wires[::-1]).final_state_vector
            return dict(probabilities=lambda ys:[float(abs(complex(vector[y]))**2) for y in ys],
                        sample=lambda shots:matrix_samples(vector,shots))
        return make
    if method=="aer_mps":
        import numpy as np
        from qiskit_aer import AerSimulator
        from qiskit import QuantumCircuit
        def make(n,terms):
            qc=qiskit_circuit(n,terms,mps=True)
            cutoff=float(os.environ.get("IQP_AER_CUTOFF","0"))
            sim=AerSimulator(method="matrix_product_state", max_parallel_threads=1,precision="double",
                             matrix_product_state_truncation_threshold=cutoff,
                             mps_sample_measure_algorithm="mps_apply_measure", seed_simulator=SEED)
            saved={}
            def probabilities(ys):
                query=qc.copy()
                query.save_matrix_product_state()
                r=sim.run(query,shots=None).result()
                if not r.success:
                    raise RuntimeError(r.status)
                out=r.data()
                saved["mps"]=out["matrix_product_state"]
                tensors, bonds=saved["mps"]
                values=[]
                for y in ys:
                    vec=np.array([1.+0.j])
                    for i, pair in enumerate(tensors):
                        vec=vec @ pair[y>>i&1]
                        if i<len(bonds):
                            vec=vec*bonds[i]
                    values.append(abs(complex(vec[0]))**2)
                return values
            def sample(shots):
                query=QuantumCircuit(n)
                query.set_matrix_product_state(saved["mps"])
                query.measure_all()
                r=sim.run(query,shots=shots,memory=True).result()
                if not r.success:
                    raise RuntimeError(r.status)
                return [int(s,2) for s in r.get_memory()]
            return dict(probabilities=probabilities,sample=sample,meta={"mps_truncation_threshold":cutoff})
        return make
    if method=="dd":
        from mqt.core import load
        from mqt.ddsim import CircuitSimulator
        def make(n,terms):
            sim=CircuitSimulator(load(qiskit_circuit(n,terms)),seed=SEED)
            sim.simulate(0)
            dd=sim.get_constructed_dd()
            def sample(shots):
                if n<=26:
                    # Reuse the native DD. Only this sampler expands it, and that cost is timed.
                    return matrix_samples(dd.get_vector(),shots)
                counts=sim.simulate(shots)
                return [int(k,2) for k,v in counts.items() for _ in range(v)]
            return dict(probabilities=lambda ys:[abs(dd[y])**2 for y in ys], sample=sample,
                        meta={"dd_nodes":dd.size(),"warm_strategy":"reuse_dd_expand" if n<=26 else "native_sample_resimulates"})
        return make
    if method=="tensor":
        import numpy as np
        import cotengra as ctg
        def make(n,terms):
            factors={}
            for k in (1,2,3):
                f=np.ones((2,)*k,dtype=np.float64)
                f.flat[-1]=-1.
                factors[k]=f
            wires=tuple(range(n))
            base=[tuple(positions(m)) for m in terms]
            arrays=[factors[len(w)] for w in base]
            signs=(np.ones(2), np.array([1.,-1.]))
            from cotengra.utils import get_symbol
            symbols = tuple(get_symbol(i) for i in range(2*n))
            dimensions=dict.fromkeys(symbols,2)
            optimizer=ctg.ReusableHyperOptimizer(methods=["greedy"],max_repeats=12,
                                                 max_time=2,parallel=False,progbar=False)
            def contract(operands,incidence,output):
                tree=optimizer.search([tuple(symbols[i] for i in scope) for scope in incidence],
                                      tuple(symbols[i] for i in output),dimensions)
                # Limits the largest FP64 intermediate to 384 MiB.
                if tree.max_size()> (384<<20)//8:
                    raise TensorBudget(f"largest tensor {tree.max_size():,} elements")
                return tree.contract(operands)
            def probabilities(ys):
                return [(float(contract([*arrays,*(signs[y>>i&1] for i in wires)],
                                        [*base,*((i,) for i in wires)],()))/(1<<n))**2 for y in ys]
            def sample(shots):
                if n<=24:
                    tensor=contract([*arrays,*(signs[0] for _ in wires)],
                                    [*base,*((i,) for i in wires)],wires[::-1])
                    # In-place numerical Walsh transform of the optimized phase contraction.
                    vector=np.ascontiguousarray(tensor).reshape(-1)
                    for i in wires:
                        h=1<<i
                        view=vector.reshape(-1,2*h)
                        u,v=view[:,:h].copy(),view[:,h:].copy()
                        view[:,:h],view[:,h:]=u+v,u-v
                    return matrix_samples(vector,shots)
                cache={(0,0):1.0}
                def marginal(prefix,k):
                    key=(prefix,k)
                    if key not in cache:
                        copy=[tuple(i+n if i<k else i for i in scope) for scope in base]
                        inc=[*base,*copy,*((i,) for i in wires),*((n+i,) for i in range(k))]
                        ss=[signs[prefix>>i&1] if i<k else signs[0] for i in wires]
                        val=contract([*arrays,*arrays,*ss,*ss[:k]],inc,())
                        cache[key]=float(val)/(1<<(n+k))
                    return cache[key]
                rng=Random(SEED)
                result=[]
                for _ in range(shots):
                    x=0
                    mass=1.
                    for k in wires:
                        p0=max(0.,min(mass,marginal(x,k+1)))
                        if rng.random()*mass>=p0:
                            x|=1<<k
                            mass-=p0
                        else:
                            mass=p0
                    result.append(x)
                return result
            return dict(probabilities=probabilities,sample=sample)
        return make
    raise ValueError(method)


class TensorBudget(Exception):
    pass
