"""Identify an unknown braid under the promise that its closure is a torus knot or the unknot."""
import argparse
import json
from math import gcd, isqrt
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from gaps.covers.cover_homology import normalize
from gaps.covers.raw_replay import wirtinger


def bareiss_abs(matrix):
    """Absolute integer determinant by fraction-free elimination with exact pivoting."""
    size = len(matrix)
    if size == 0:
        return 1
    prev = 1
    for k in range(size-1):
        if not matrix[k][k]:
            pivot_row = next((r for r in range(k+1,size) if matrix[r][k]), None)
            if pivot_row is None:
                return 0
            matrix[k],matrix[pivot_row] = matrix[pivot_row],matrix[k]
        pivot = matrix[k][k]
        for r in range(k+1,size):
            a = matrix[r][k]
            for c in range(k+1,size):
                matrix[r][c] = (matrix[r][c]*pivot-a*matrix[k][c])//prev
            matrix[r][k] = 0
        prev = pivot
    return abs(matrix[-1][-1])


def reduced_order(rows):
    """Eliminate sparse unit relations first. Each such elimination preserves determinant magnitude."""
    active = set(range(len(rows)))
    while rows:
        choices = [(len(row), i, key) for i,row in enumerate(rows)
                   for key, val in row.items() if abs(val)==1]
        if not choices:
            break
        _, place, column = min(choices)
        pivot = rows.pop(place)
        coeff = pivot.pop(column)
        active.remove(column)
        for row in rows:
            factor = row.pop(column,0)*coeff
            if factor:
                for key, value in pivot.items():
                    v = row.get(key,0) - factor*value
                    if v:
                        row[key] = v
                    else:
                        row.pop(key,None)
    cols = sorted(active)
    return bareiss_abs([[row.get(j,0) for j in cols] for row in rows])


def cyclic_order(arcs, eqs, degree):
    """Order of branched cyclic-cover H1; zero denotes positive free rank."""
    if not eqs:
        return 1
    if arcs != len(eqs):
        raise ValueError('expected a connected knot Wirtinger diagram')
    rows = []
    # Lift the Wirtinger presentation with one redundant crossing relation removed.
    # Collapsing a spanning tree and filling the branched meridian deletes
    # all copies of generator 0. Each remaining edge indexes one column.
    for over, under, out, sign in eqs[:-1]:
        for start in range(degree):
            sheet = start
            row = {}
            for arc,s in ((over,sign),(under,1),(over,-sign),(out,-1)):
                nxt = (sheet + s) % degree
                if arc:
                    col = (arc-1)*degree + (sheet if s==1 else nxt)
                    row[col] = row.get(col,0)+s
                sheet = nxt
            rows.append({k:v for k,v in row.items() if v})
    return reduced_order(rows)


def primes_up_to(limit):
    for k in range(2,limit+1):
        if all(k%p for p in range(2,isqrt(k)+1)):
            yield k


def integer_root(n, power, ceiling):
    lo, hi = 1, ceiling
    while lo <= hi:
        mid = (lo+hi)//2
        value = mid**power
        if value==n:
            return mid
        if value<n:
            lo=mid+1
        else:
            hi=mid-1
    return None


def decode(braid, signed=True):
    braid = normalize([braid,braid])[0]
    n = len(braid[1])
    arcs, eqs = wirtinger(braid)
    transcript = {}
    def result(status, **extra):
        return dict(status=status, cyclic_branched_orders=transcript, **extra)
    def query(d):
        if d not in transcript:
            transcript[d] = cyclic_order(arcs, eqs, d)
        return transcript[d]
    limit = (1+isqrt(1+4*n))//2
    for r in primes_up_to(limit):
        order = query(r)
        if order == 1:
            continue
        b = integer_root(order, r-1, n)
        if b is None or b < 2 or b%r==0:
            return result('violates_torus_or_unknot_promise')
        s = next(k for k in range(2,b+1) if b%k==0)
        a = integer_root(query(s), s-1, n)
        if a is None or a < 2 or gcd(a,b)!=1 or a%r or (min(a,b)-1)*max(a,b)>n:
            return result('violates_torus_or_unknot_promise')
        parameters = sorted([a,b])
        if not signed:
            return result('parameters_under_promise', parameters=parameters)
        from extension13.decoder.handedness import signature
        sig = signature(braid)
        if sig == 0:
            return result('violates_torus_or_unknot_promise')
        return result('signed_parameters_under_promise', parameters=parameters,
                      handedness='positive' if sig<0 else 'mirror_of_positive', signature=sig)
    return result('unknot_under_promise')


def compare_promised(pair):
    left, right = normalize(pair)
    answers = [decode(b) for b in (left,right)]
    keys = []
    for record in answers:
        if record['status'] == 'unknot_under_promise':
            keys.append(('unknot',))
        elif record['status'] == 'signed_parameters_under_promise':
            keys.append((record['handedness'], *record['parameters']))
        else:
            return dict(status='violates_torus_or_unknot_promise', endpoints=answers)
    return dict(status='equivalent_under_promise' if keys[0]==keys[1] else 'inequivalent_under_promise',
                endpoints=answers)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('braid',type=Path)
    p.add_argument('--up-to-mirror',action='store_true')
    p.add_argument('--pair',action='store_true',help='compare two oriented knots under the same promise')
    args=p.parse_args()
    if args.pair and args.up_to_mirror:
        p.error('--pair compares signed knots')
    data=json.loads(args.braid.read_text())
    decoded = compare_promised(data) if args.pair else decode(data,not args.up_to_mirror)
    # Trusted computed orders may exceed Python's default decimal output limit.
    if hasattr(sys, 'set_int_max_str_digits'):
        sys.set_int_max_str_digits(0)
    print(json.dumps(decoded))
