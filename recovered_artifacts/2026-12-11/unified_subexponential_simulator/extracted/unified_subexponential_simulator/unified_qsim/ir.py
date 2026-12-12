"""One weighted Boolean phase-sum representation for every supported gate."""
from __future__ import annotations

from dataclasses import dataclass, field
from time import perf_counter

from .contraction import BudgetExceeded, boolean_phase, substitute_affine


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


@dataclass(frozen=True)
class Affine:
    mask: int = 0
    bit: int = 0

    def __xor__(self, other):
        return Affine(self.mask ^ other.mask, self.bit ^ other.bit)

    def shifted(self, amount):
        return Affine(self.mask << amount, self.bit)

    def anf(self):
        return {1 << j for j in bits(self.mask)} | ({0} if self.bit else set())


def validate_gates(n, gates):
    if type(n) is not int or n < 0:
        raise ValueError("n must be a nonnegative integer")
    arities = {"H": 1, "X": 1, "Y": 1, "Z": 1, "S": 1, "SDG": 1,
               "T": 1, "TDG": 1, "CNOT": 2, "CZ": 2, "CCZ": 3,
               "CCX": 3, "SWAP": 2}
    aliases = {"CX": "CNOT", "TOFFOLI": "CCX", "S_DAG": "SDG", "T_DAG": "TDG"}
    result = []
    for gate in gates:
        if not isinstance(gate, (tuple, list)) or not gate or not isinstance(gate[0], str):
            raise ValueError(f"invalid gate: {gate!r}")
        name = aliases.get(gate[0].upper(), gate[0].upper())
        q = tuple(gate[1:])
        if name not in arities and name != "MCZ":
            raise ValueError(f"unsupported gate {name!r}; exact discrete gates are required")
        if (name == "MCZ" and not q) or (name in arities and len(q) != arities[name]):
            raise ValueError(f"wrong number of wires for {name}")
        if any(type(j) is not int or not 0 <= j < n for j in q) or len(set(q)) != len(q):
            raise ValueError(f"invalid or repeated wires in {gate!r}")
        result.append((name,) + q)
    return tuple(result)


def add_to(phase, addition, scale=1, max_terms=100000):
    for mask, coefficient in addition.items():
        value = (phase.get(mask, 0) + scale * coefficient) % 8
        if value:
            phase[mask] = value
        else:
            phase.pop(mask, None)
        if len(phase) > max_terms:
            raise BudgetExceeded("symbolic phase term budget exceeded")


def boolean_product(factors, max_terms):
    result = {0}
    for factor in factors:
        out = set()
        for a in result:
            for b in factor:
                term = a | b
                if term in out:
                    out.remove(term)
                else:
                    out.add(term)
                if len(out) > max_terms:
                    raise BudgetExceeded("Boolean product term budget exceeded")
        result = out
    return result


@dataclass
class PathSum:
    n: int
    variables: int = 0
    phase: dict[int, int] = field(default_factory=dict)
    wires: list[Affine] = field(default_factory=list)
    sqrt2_exponent: int = 0
    metadata: dict = field(default_factory=dict)


def compile_path_sum(n, gates, input_state=0, rules=None,
                     max_terms=100000, max_variables=4096):
    """Compile |input_state> to an exact sum with affine public outputs.

    Certified IQP replacements are full operator kernels. They neither
    measure nor sample internal labels, so later coherent use is preserved.
    """
    started = perf_counter()
    gates = validate_gates(n, gates)
    if type(input_state) is not int or not 0 <= input_state < (1 << n):
        raise ValueError("input_state must be a computational-basis bitstring integer")
    ir = PathSum(n, wires=[Affine(0, (input_state >> q) & 1) for q in range(n)])
    ir.metadata = {"gates": len(gates), "raw_hadamards": sum(g[0] == "H" for g in gates),
                   "algebra_windows": 0, "algebra_window_variables_saved": 0,
                   "weighted_phase_gates": 0, "nonlinear_reversible_gates": 0}

    def new():
        if ir.variables >= max_variables:
            raise BudgetExceeded("path-variable budget exceeded")
        result = Affine(1 << ir.variables)
        ir.variables += 1
        return result

    def add_sign(anf):
        add_to(ir.phase, {mask: 4 for mask in anf}, max_terms=max_terms)

    def add_affine(form, coefficient):
        add_to(ir.phase, boolean_phase(form.mask, form.bit, coefficient, max_terms=max_terms),
               max_terms=max_terms)

    ops = []
    chunk = []
    real_window_gates = {"H", "X", "Z", "CNOT", "CZ", "CCZ", "MCZ"}
    for gate in gates:
        if rules is not None and gate[0] in real_window_gates:
            chunk.append(gate)
        else:
            if chunk:
                ops.extend(rules.discover_windows(n, chunk, stats=ir.metadata))
                chunk = []
            ops.append(gate)
    if chunk:
        ops.extend(rules.discover_windows(n, chunk, stats=ir.metadata))

    lowered_windows = 0
    for op in ops:
        if not isinstance(op, tuple):
            plan, wires = op.plan, op.wires
            incoming = [ir.wires[q] for q in wires]
            outgoing = [new() for _ in wires]
            delta = [a ^ b for a, b in zip(incoming, outgoing)]
            labels = []
            for col in plan.cols:
                form = Affine()
                for j in bits(col):
                    form = form ^ delta[j]
                labels.append(form)
            controls = [new() for _ in range(plan.r)]
            forms = controls + labels[plan.r:]
            for monomial in plan.G:
                add_sign(boolean_product([forms[j].anf() for j in bits(monomial)], max_terms))
            for control, label in zip(controls, labels):
                add_sign(boolean_product([control.anf(), label.anf()], max_terms))
            for q, output in zip(wires, outgoing):
                ir.wires[q] = output
            ir.sqrt2_exponent += len(wires) + plan.r
            lowered_windows += 1
            ir.metadata["algebra_window_variables_saved"] += len(wires) - plan.r
            continue
        name, *q = op
        if name == "H":
            output = new()
            add_sign(boolean_product([ir.wires[q[0]].anf(), output.anf()], max_terms))
            ir.wires[q[0]] = output
            ir.sqrt2_exponent += 1
        elif name == "X":
            ir.wires[q[0]] = ir.wires[q[0]] ^ Affine(0, 1)
        elif name == "Y":
            add_to(ir.phase, {0: 2}, max_terms=max_terms)
            add_affine(ir.wires[q[0]], 4)
            ir.wires[q[0]] = ir.wires[q[0]] ^ Affine(0, 1)
        elif name == "CNOT":
            ir.wires[q[1]] = ir.wires[q[1]] ^ ir.wires[q[0]]
        elif name == "SWAP":
            ir.wires[q[0]], ir.wires[q[1]] = ir.wires[q[1]], ir.wires[q[0]]
        elif name == "CCX":
            output, multiplier = new(), new()
            product = boolean_product([ir.wires[q[0]].anf(), ir.wires[q[1]].anf()], max_terms)
            relation = product ^ ir.wires[q[2]].anf() ^ output.anf()
            add_sign(boolean_product([multiplier.anf(), relation], max_terms))
            ir.wires[q[2]] = output
            ir.sqrt2_exponent += 2  # delta(relation=0) = sum_t (-1)^(t*relation)/2
            ir.metadata["nonlinear_reversible_gates"] += 1
        elif name in {"Z", "S", "SDG", "T", "TDG"}:
            coefficient = {"Z": 4, "S": 2, "SDG": 6, "T": 1, "TDG": 7}[name]
            add_affine(ir.wires[q[0]], coefficient)
            ir.metadata["weighted_phase_gates"] += name != "Z"
        else:
            add_sign(boolean_product([ir.wires[j].anf() for j in q], max_terms))
    ir.metadata.update({"algebra_windows": lowered_windows,
                        "path_variables": ir.variables, "phase_terms": len(ir.phase),
                        "sqrt2_exponent": ir.sqrt2_exponent,
                        "compile_seconds": perf_counter() - started})
    return ir


def constrain(variables, phase, equations, max_terms=100000):
    """Solve affine endpoint constraints and substitute a verified echelon form.

    Return (number_of_free_variables, compacted_phase, rank), or None for
    an inconsistent system. Every omitted variable is fixed by an equation;
    unused FREE variables remain in the count and contribute factors of two.
    """
    pivots = {}
    for mask, rhs in equations:
        while mask:
            p = mask.bit_length() - 1
            if p not in pivots:
                pivots[p] = (mask, rhs)
                break
            row, value = pivots[p]
            mask, rhs = mask ^ row, rhs ^ value
        if not mask and rhs:
            return None
    # Eliminate all smaller pivots from the larger rows.
    for p in sorted(pivots):
        row, rhs = pivots[p]
        for q in sorted(pivots):
            if q > p and (pivots[q][0] >> p) & 1:
                other, value = pivots[q]
                pivots[q] = (other ^ row, value ^ rhs)
    result = dict(phase)
    for p, (row, rhs) in pivots.items():
        result = substitute_affine(result, p, row ^ (1 << p), rhs, max_terms=max_terms)
        if len(result) > max_terms:
            raise BudgetExceeded("endpoint substitution term budget exceeded")
    free = [q for q in range(variables) if q not in pivots]
    index = {q: j for j, q in enumerate(free)}
    compact = {}
    for mask, coefficient in result.items():
        remapped = sum(1 << index[q] for q in bits(mask))
        compact[remapped] = coefficient
    return len(free), compact, len(pivots)
