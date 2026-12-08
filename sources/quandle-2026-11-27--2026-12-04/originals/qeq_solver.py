"""Exact two-generator DAG-QEQ via streamed tree unfolding. Python 3, no dependencies.
Run: python qeq_solver.py input.json (or pipe JSON on stdin).
Format: {"nodes":["a","b",["+",0,1],["-",2,1]],"outputs":[0,3]}
Node references are zero-based and point backwards. + and - are right
conjugation and its inverse. Each reference is traversed as a tree occurrence.
"""
import json
import sys


def solve(nodes, outputs):
    if not isinstance(nodes, list) or not isinstance(outputs, list) or len(outputs) != 2:
        raise ValueError('expected a node list and two output indices')
    for i, node in enumerate(nodes):
        if node in ('a', 'b'):
            continue
        if not (isinstance(node, list) and len(node) == 3 and node[0] in ('+', '-') and all(type(j) is int and 0 <= j < i for j in node[1:])):
            raise ValueError(f'invalid node {i}')
    if any(type(j) is not int or not 0 <= j < len(nodes) for j in outputs):
        raise ValueError('invalid output index')
    if outputs[0] == outputs[1]:
        return True
    # Reduce G(left) G(right)^-1. The pending stack is processed last-in first-out.
    pending = [(outputs[1], -1), (outputs[0], 1)]
    reduced = []
    while pending:
        i, sign = pending.pop()
        node = nodes[i]
        if isinstance(node, str):
            letter = sign * (1 if node == 'a' else 2)
            if reduced and reduced[-1] == -letter:
                reduced.pop()
            else:
                reduced.append(letter)
        else:
            op, left, right = node
            direction = 1 if op == '+' else -1
            pending.extend(((right, direction), (left, sign), (right, -direction)))
    return not reduced


if __name__ == '__main__':
    try:
        if len(sys.argv) == 1:
            data = json.load(sys.stdin)
        elif len(sys.argv) == 2:
            with open(sys.argv[1], encoding='utf-8') as stream:
                data = json.load(stream)
        else:
            raise ValueError('usage: python qeq_solver.py [input.json]')
        print(json.dumps({'equal': solve(data['nodes'], data['outputs'])}))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        sys.exit(f'input error: {exc}')
