"""Find direct braid equalities in every tabulated prime from 3 to 8 crossings."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'engine'))
from garside import normal_form


def screen():
    rows = json.loads((HERE / 'atlas_stoimenow_through8.json').read_text())
    expected = [f'{n}_{i}' for n, count in [(3, 1), (4, 1), (5, 2),
                (6, 3), (7, 7), (8, 21)] for i in range(1, count + 1)]
    if [r['knot'] for r in rows] != expected:
        raise ValueError('incomplete or unordered 3-to-8-crossing sample')
    result = {'rows': len(rows), 'identical': [], 'distinct_with_equal_forms': []}
    for r in rows:
        n, a, b = r['strands'], r['katlas'], r['stoimenow']
        reference = normal_form(n, a)
        for s in (1, -1):
            signed = [s*g for g in b]
            if a == signed:
                key = 'identical'
            elif reference == normal_form(n, signed):
                key = 'distinct_with_equal_forms'
            else:
                continue
            result[key].append({'knot': r['knot'], 'applied_sign': s})
    return result


if __name__ == '__main__':
    print(json.dumps(screen(), indent=2))
