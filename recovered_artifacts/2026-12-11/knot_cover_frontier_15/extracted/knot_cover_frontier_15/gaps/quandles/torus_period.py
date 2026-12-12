"""Compute exact two-braid action periods of the fitted finite-quandle profile."""
from collections import Counter
import json
from math import gcd, lcm
from pathlib import Path

HERE = Path(__file__).resolve().parent


def switch(table):
    q = len(table)
    action = [q*y + table[y][x] for x in range(q) for y in range(q)]
    if sorted(action) != list(range(q*q)):
        raise ValueError('the switch must permute ordered color pairs')
    return action


def cycle_counts(action):
    histogram = Counter()
    seen = set()
    for start in range(len(action)):
        if start in seen:
            continue
        length, position = 0, start
        while position not in seen:
            seen.add(position)
            length += 1
            position = action[position]
        if position != start:
            raise ValueError('nonpermutation cycle')
        histogram[length] += 1
    return histogram


def power(action, n):
    result = list(range(len(action)))
    while n:
        if n & 1:
            result = [action[x] for x in result]
        action = [action[x] for x in action]
        n //= 2
    return result


def main():
    catalog = json.loads((HERE/'tables.json').read_text())
    catalog.update(json.loads((HERE/'retrospective/tables.json').read_text()))
    names = json.loads((HERE.parent/'results/profile.json').read_text())['minimum_subcatalog']
    actions = {name:switch(catalog[name]) for name in names}
    rows = {}
    for name, action in actions.items():
        cycles = cycle_counts(action)
        order = lcm(*cycles)
        if power(action, order) != list(range(len(action))) or cycles[1] != len(catalog[name]):
            raise ValueError('invalid cycle count or order')
        rows[name] = dict(size=len(catalog[name]), cycles=dict(sorted(cycles.items())), order=order)
    period = lcm(*(row['order'] for row in rows.values()))
    family_start = 1 + 2*period
    for action in actions.values():
        if power(action,family_start) != action:
            raise ValueError('common power differs from a single crossing')
    reference = [rows[name]['size'] for name in names]
    def fixed_profile(exponent):
        return [sum(d*m for d,m in rows[name]['cycles'].items() if exponent % d == 0) for name in names]

    odd_lengths = sorted({d for row in rows.values() for d in row['cycles'] if d > 1 and d % 2})
    for n in range(1, 2*period, 2):
        if (fixed_profile(n) == reference) != (gcd(n, 15) == 1):
            raise ValueError('odd-exponent characterization fails')
    exponent = next(n for n in range(3, family_start+1, 2) if fixed_profile(n) == reference)
    profile = fixed_profile(exponent)
    # Independently iterate elementary crossings at the smallest odd collision.
    for name, action in actions.items():
        actual = list(range(len(action)))
        for _ in range(exponent):
            actual = [action[x] for x in actual]
        if sum(a==i for i,a in enumerate(actual)) != len(catalog[name]):
            raise ValueError('direct small-power count mismatch')
    # Directly count Fox exponent-colorings for the same small collision.
    fox = [[(2*y-x) % exponent for x in range(exponent)] for y in range(exponent)]
    fox_fixed = sum(i==x for i,x in enumerate(power(switch(fox),exponent)))
    if fox_fixed != exponent**2:
        raise ValueError('Fox coloring count mismatch')
    print(json.dumps({'profile_order':names,'table_actions':rows,'joint_switch_order':period,
                      'family_first_exponent':family_start,'nontrivial_odd_cycle_lengths':odd_lengths,
                      'unknot_profile':reference,
                      'smallest_odd_collision_above_one':exponent,'small_collision_profile':profile,
                      'small_collision_fox_modulus':exponent,'small_collision_fox_counts':[exponent,fox_fixed]},indent=2))


if __name__ == '__main__':
    main()
