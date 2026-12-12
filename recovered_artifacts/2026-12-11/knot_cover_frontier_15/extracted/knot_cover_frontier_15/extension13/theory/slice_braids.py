"""Generate literal braids for the slice obstruction. Python 3, standard library.

    python slice_braids.py --q 97 > pair.json
    python slice_braids.py --audit              # exact native controls and saved bytes

The diagram for the (2,1) cable replaces each crossing by its four blackboard
parallel crossings, then inserts one positive crossing on the first two copies.
The companion writhe is zero. In general the inserted exponent would be 1-2w.
The middle letters of the block commute, so negating all its letters gives the
inverse block for a negative crossing. The blackboard correction is explained
in https://intlpress.com/site/pub/files/_fulltext/journals/cag/2016/0024/0005/CAG-2016-0024-0005-a002.pdf .

In the braid solid torus D^2 x S^1, (z,t) -> (z,-t) extends to a reflection
of S^3 (conjugate its core coordinate in C^2). Time reversal gives the inverse
braid word. Its standard increasing-time orientation reverses the reflected knot
orientation, so the result represents the reverse mirror. Placing a second
closed braid on the last strand of the first one, with disjoint other strands,
splices their oriented closures along that shared strand, giving connected sum.

Each q=97 input is a single 11-strand component with 1554 letters. The proof of
inequivalence and of the all-degree collision is in slice_obstruction.md. The
parameter must be prime and exceed the fixed quandle sizes for that obstruction;
the diagram generator accepts any positive odd q including the q=1 control.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE/'slice_pair_97.json'
LOG = HERE/'slice_braid_checks.json'


def cable_block(q):
    if type(q) is not int or q <= 0 or q % 2 == 0:
        raise ValueError('q must be a positive odd integer')
    # sigma_1^q sigma_2^-q is the shared-strand connected sum on three strands.
    companion = [1]*q + [-2]*q
    cable = []
    for g in companion:
        k = 2*abs(g)
        sign = 1 if g > 0 else -1
        cable.extend(sign*i for i in (k, k-1, k+1, k))
    return [6, cable + [1]]


def inverse(braid):
    strands, word = braid
    return [strands, [-g for g in reversed(word)]]


def connected_sum(left, right):
    n, first = left
    m, second = right
    offset = n - 1
    return [n+m-1, first + [g+offset if g > 0 else g-offset for g in second]]


def pair(q):
    block = cable_block(q)
    return [connected_sum(block, block), connected_sum(block, inverse(block))]


def braid_data(braid):
    n, word = braid
    perm = list(range(n))
    for g in word:
        if type(g) is not int or not 0 < abs(g) < n:
            raise ValueError('invalid generator')
        i = abs(g)-1
        perm[i], perm[i+1] = perm[i+1], perm[i]
    cycle, start = [], 0
    while start not in cycle:
        cycle.append(start)
        start = perm[start]
    if len(cycle) != n:
        raise ValueError('closure has multiple components')
    return {'strands': n, 'letters': len(word), 'writhe': sum(1 if g>0 else -1 for g in word),
            'closure_strand_cycle_zero_based': cycle}


def as_bytes(value):
    return (json.dumps(value, separators=(',', ':')) + '\n').encode('ascii')


def native_checks():
    from importlib.metadata import version
    import regina
    import snappy

    def exterior(braid):
        return snappy.Link(braid_closure=braid[1]).exterior(with_hyperbolic_structure=False)

    unknot = exterior(cable_block(1))
    tri = regina.Triangulation3.fromIsoSig(unknot.triangulation_isosig(decorated=False))
    if not tri.isSolidTorus():
        raise AssertionError('q=1 exterior must be a solid torus')
    controls = []
    for braid, copies in zip([cable_block(3)] + pair(3), (1, 2, 2)):
        ext = exterior(braid)
        observations = []
        for d in (2, 3):
            covers = ext.covers(d, method='low_index', cover_type='all')
            counts = Counter(tuple(map(int, c.homology().elementary_divisors())) for c in covers)
            hist = [[list(h), n] for h, n in sorted(counts.items())]
            expected = [[([2]*(4*copies) if d == 3 else []) + [0], 1]]
            if hist != expected:
                raise AssertionError((d, hist, expected))
            observations.append({'degree': d, 'spectrum': hist})
        controls.append({'braid': braid, 'braid_data': braid_data(braid), 'cover_checks': observations})
    p97 = pair(97)
    return {'q97_pair_file': RAW.name, 'q97_pair_sha256': hashlib.sha256(as_bytes(p97)).hexdigest(),
            'q97_block': braid_data(cable_block(97)), 'q97_composites': [braid_data(b) for b in p97],
            'q1_control': {'braid': cable_block(1), 'recognized_solid_torus_exterior': True},
            'q3_controls_block_double_double_with_inverse': controls,
            'native_versions': {k: version(k) for k in ('snappy', 'spherogram', 'low-index', 'regina')}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--q', type=int, default=97)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--audit', action='store_true')
    mode.add_argument('--write-reference', action='store_true')
    args = p.parse_args()
    if not (args.audit or args.write_reference):
        print(as_bytes(pair(args.q)).decode('ascii'), end='')
        return
    if args.q != 97:
        p.error('the saved audit uses q=97')
    raw = as_bytes(pair(97))
    checks = native_checks()
    if args.write_reference:
        RAW.write_bytes(raw)
        LOG.write_text(json.dumps(checks, indent=2)+'\n')
    elif RAW.read_bytes() != raw or json.loads(LOG.read_text()) != checks:
        raise ValueError('literal input or native transcript differs')
    print(checks['q97_pair_sha256'])


if __name__ == '__main__':
    main()
