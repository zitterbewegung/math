"""Independent polynomial checks on named census diagrams, using neither input braid."""
from collections import Counter
from functools import lru_cache
from itertools import product
from math import comb
from pathlib import Path
import json

from knot_floer_homology import pd_to_hfk
from spherogram import Link


def state_sum(link):
    """Full Jones polynomial via direct smoothing of the PD diagram."""
    crossings = link.PD_code()
    n = len(crossings)
    writhe = link.writhe()
    bracket = Counter()
    for state in product((0, 1), repeat=n):
        # Arc numbers already identify the two ends of each diagram edge.
        parent = list(range(2 * n))
        loops = 2 * n

        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for (a, b, c, d), choice in zip(crossings, state):
            if choice:
                b, d = d, b
            for x, y in ((a, b), (c, d)):
                x, y = root(x), root(y)
                if x != y:
                    parent[x] = y
                    loops -= 1
        delta_power = loops - 1
        smooth_power = n - 2 * sum(state)
        factor = (-1) ** ((writhe + delta_power) % 2)
        for k in range(delta_power + 1):
            power = smooth_power + 4 * k - 2 * delta_power - 3 * writhe
            bracket[power] += factor * comb(delta_power, k)
    if any(i % 4 for i, c in bracket.items() if c):
        raise ValueError('non-integral Jones degree')
    jones = {-i // 4: c for i, c in bracket.items() if c}
    lo, hi = min(jones), max(jones)
    return [lo, hi, *[jones.get(i, 0) for i in range(lo, hi + 1)]]


@lru_cache(maxsize=None)
def from_diagram(name):
    census = 'K' + name.replace('_', '') if ('a' in name or 'n' in name) else name
    link = Link(census)
    ranks = pd_to_hfk(link.PD_code())['ranks']
    euler = Counter()
    for (alexander, maslov), rank in ranks.items():
        euler[alexander] += (-1 if maslov % 2 else 1) * rank
    degrees = [i for i, c in euler.items() if c]
    lo, hi = min(degrees), max(degrees)
    sign = sum(euler.values())
    if abs(sign) != 1:
        raise ValueError(name)
    return [0, hi - lo, *[sign * euler.get(i, 0) for i in range(lo, hi + 1)]], state_sum(link)


@lru_cache(maxsize=None)
def braid_genus(word):
    diagram = Link(braid_closure=word).PD_code()
    return pd_to_hfk(diagram)['seifert_genus']


def main():
    records = json.loads(Path(__file__).with_name('cases.json').read_text())
    checked = set()
    for record in records:
        expected = record['polynomials']
        for name in record['names']:
            a, j = from_diagram(name)
            lo, hi, *coeffs = j
            mirror = [-hi, -lo, *reversed(coeffs)]
            if a != expected['alexander'] or expected['jones'] not in (j, mirror):
                raise ValueError(f'{name}: census {a}, {j}; expected {expected}')
            if record['family'] == 'independent_positive':
                aligned = mirror if record['vogel_mirrored'] else j
                if aligned != expected['jones']:
                    raise ValueError(f'{name}: diagram and Vogel word disagree in handedness')
            checked.add(name)
    print(f'{len(checked)} distinct census diagrams verified')
    for record in records:
        genera = [braid_genus(tuple(word)) for _, word in record['pair']]
        if genera[0] != genera[1]:
            if record['expected'] != 'inequivalent':
                raise ValueError(f"{record['label']}: genus conflict")
            print(f"{record['label']} has Floer-detected genera {genera}")


if __name__ == '__main__':
    main()
