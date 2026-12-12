"""Produce and replay JSON certificates for oriented knot closures."""
import argparse
import json
from fractions import Fraction
from itertools import product
from pathlib import Path

from search import count, default_tables, inverse_columns


def validate(braid):
    n, word = braid
    if type(n) is not int or n < 1 or not isinstance(word, list):
        raise ValueError("invalid strand count or word")
    order = list(range(n))
    for letter in word:
        if type(letter) is not int or not 0 < abs(letter) < n:
            raise ValueError("invalid braid letter")
        i = abs(letter)-1
        order[i], order[i+1] = order[i+1], order[i]
    orbit = set()
    i = 0
    while i not in orbit:
        orbit.add(i)
        i = order[i]
    if len(orbit) != n:
        raise ValueError("input closure must be a knot")


def skein(braid):
    """Normalized bracket at A=2 by explicit smoothing and closure."""
    n, word = braid
    A = Fraction(2)
    delta = -A**2 - A**-2
    writhe = sum(1 if g > 0 else -1 for g in word)
    total = Fraction(0)
    for state in product((False, True), repeat=len(word)):
        parents = list(range(n))
        ends = list(range(n))

        def root(x):
            while x != parents[x]:
                x = parents[x]
            return x

        def join(x, y):
            parents[root(x)] = root(y)

        exponent = 0
        for g, cup in zip(word, state):
            sign = 1 if g > 0 else -1
            exponent += -sign if cup else sign
            if cup:
                i = abs(g)-1
                join(ends[i], ends[i+1])
                node = len(parents)
                parents.append(node)
                ends[i:i+2] = [node, node]
        for i, end in enumerate(ends):
            join(i, end)
        loops = sum(i == parent for i, parent in enumerate(parents))
        total += A**exponent * delta**(loops-1)
    return str(total * (-A**3)**(-writhe))


def forward_step(a, b):
    n, w = a
    m, v = b
    if m == n+1:
        return v in (w+[n], w+[-n])
    if n != m:
        return False
    if w and v == w[1:] + w[:1]:
        return True
    for i in range(len(w)-1):
        x, y = w[i:i+2]
        if x == -y and v == w[:i]+w[i+2:]:
            return True
        if abs(abs(x)-abs(y)) > 1 and v == w[:i]+[y,x]+w[i+2:]:
            return True
        if w[i+2:i+3] == [x] and x*y > 0 and abs(x-y)==1:
            if v == w[:i]+[y,x,y]+w[i+3:]:
                return True
    return False


def evaluate(pair, method, table=None, path=None):
    if len(pair) != 2:
        raise ValueError("expected two braids")
    for b in pair:
        validate(b)
    record = dict(pair=pair, method=method)
    if method == "moves":
        if not path or path[0] != pair[0] or path[-1] != pair[1]:
            raise ValueError("wrong path endpoints")
        for b in path:
            validate(b)
        for a,b in zip(path,path[1:]):
            if not (forward_step(a,b) or forward_step(b,a)):
                raise ValueError("invalid move")
        return dict(record, path=path, verdict="equivalent")
    if method == "skein":
        values = [skein(b) for b in pair]
    elif method == "quandle":
        inverse = inverse_columns(table)
        record["table"] = table
        values = [count(b, table, inverse) for b in pair]
    else:
        raise ValueError("unknown method")
    if values[0] == values[1]:
        raise ValueError("equal values: inconclusive")
    return dict(record, values=values, verdict="inequivalent")


def read(path):
    return json.loads(Path(path).read_text())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=["prove","verify"])
    p.add_argument("pair",help="JSON pair of [width, signed word] braids")
    p.add_argument("argument",help="method name for prove; certificate file for verify")
    p.add_argument("--table",help="quandle table JSON; default R3")
    p.add_argument("--path",help="JSON move path, endpoints inclusive")
    args = p.parse_args()
    pair = read(args.pair)
    if args.mode == "verify":
        cert = read(args.argument)
        actual = evaluate(pair,cert["method"],cert.get("table"),cert.get("path"))
        if json.dumps(actual,sort_keys=True) != json.dumps(cert,sort_keys=True):
            raise ValueError("certificate mismatch")
        print(actual["verdict"])
    else:
        cert = evaluate(pair,args.argument,read(args.table) if args.table else default_tables()["R3"],
                        read(args.path) if args.path else None)
        print(json.dumps(cert,indent=2))


if __name__ == "__main__":
    main()
