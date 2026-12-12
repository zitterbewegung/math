"""Matched circuit benchmarks and an independent integer row-transfer oracle."""
import argparse
import csv
from itertools import combinations
from math import comb
from pathlib import Path
from statistics import median
from time import perf_counter

from unified_qsim import BudgetExceeded, SimulatorConfig, UnifiedSimulator

ROOT = Path(__file__).resolve().parents[1]


def grid_gates(rows, cols):
    n = rows * cols
    gates = [("H", v) for v in range(n)]
    for i, j, k in combinations(range(n), 3):
        if i % 3 == 0 and (j, k) == (i + 1, i + 2):
            continue
        gates.append(("CCZ", i, j, k))
    for v in range(n):
        if v % cols:
            gates.append(("CZ", v-1, v))
        if v >= cols:
            gates.append(("CZ", v-cols, v))
    return gates + [("H", v) for v in range(n)]


def reference_gap(rows, cols, outcome):
    # Keep the last row and the weight mod four. No Fourier expansion, graph
    # planner, elimination code, or simulator arithmetic is used here.
    n = rows * cols
    last_mask = (1 << max(2, cols)) - 1
    table = {(0, 0): 1}
    for v in range(n):
        nxt = {}
        for (last, weight), count in table.items():
            for bit in (0, 1):
                sign = (outcome >> v) & 1
                if v % cols:
                    sign ^= last & 1
                if v >= cols:
                    sign ^= (last >> (cols - 1)) & 1
                if v % 3 == 2:
                    sign ^= (last & 3) == 3
                key = (((last << 1) | bit) & last_mask, (weight + bit) % 4)
                nxt[key] = nxt.get(key, 0) + (-count if bit and sign else count)
        table = nxt
    return sum(-count if weight == 3 else count for (_, weight), count in table.items())


def measure(rows, cols, enabled, budget, repetitions):
    n = rows*cols
    gates = grid_gates(rows, cols)
    outcome = sum(1 << v for v in range(1,n,5))
    reference = reference_gap(rows, cols, outcome)
    times = []
    trace = {}
    for rep in range(repetitions):
        started = perf_counter()
        sim = UnifiedSimulator(n, gates, config=SimulatorConfig(
            enable_width_reduction=enabled, max_seconds=budget))
        compiled = perf_counter()
        try:
            amp = sim.amplitude(outcome)
            # Compare signed amplitudes regardless of normalization chosen in IR.
            from fractions import Fraction
            assert amp.sqrt2_exponent % 2 == 0
            assert amp.coefficients[1:] == (0,0,0)
            assert Fraction(amp.coefficients[0], 1 << (amp.sqrt2_exponent//2)) == Fraction(reference, 1 << n)
            status = "matched"
        except BudgetExceeded as exc:
            status = str(exc)
        finished = perf_counter()
        times.append((compiled-started, finished-compiled, finished-started))
        trace = sim.stats()["contraction"]
        if status != "matched":
            break
    return dict(rows=rows, cols=cols, n=n, gates=len(gates), method="extension" if enabled else "previous",
                trials=len(times), status=status, signed_reference_gap=reference, outcome=outcome,
                median_compile_s=median(t[0] for t in times), median_query_s=median(t[1] for t in times),
                median_total_s=median(t[2] for t in times), width=trace.get("width_max_actual",""),
                modes=trace.get("weight_modes",0), branches=trace.get("branches",0),
                node_count=trace.get("nodes",0), query_active_limit_s=budget)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials",type=int,default=3)
    parser.add_argument("--budget",type=float,default=2.0)
    args = parser.parse_args()
    rows = []
    for dims in ((3,3),(3,4),(3,6),(4,6),(6,6),(9,6),(9,9)):
        for enabled in (False, True):
            row = measure(*dims,enabled,args.budget,args.trials)
            rows.append(row)
            print(row,flush=True)
    with (ROOT/"results/grid_benchmarks.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader(); w.writerows(rows)

if __name__=="__main__":
    main()
