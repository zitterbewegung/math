"""Small explicit permutation targets for a finite meridional search."""
if __package__:
    from .colouring import conjugacy_class
else:
    from colouring import conjugacy_class


def perm(n, *cycles):
    result = list(range(n))
    for cycle in cycles:
        for a, b in zip(cycle, cycle[1:] + cycle[:1]):
            result[a] = b
    return tuple(result)


def parts(n, top):
    if n == 0:
        yield ()
    for k in range(min(n, top), 0, -1):
        for rest in parts(n-k, k):
            yield (k,) + rest


def symmetric(n):
    gens = [perm(n, (0, 1)), perm(n, tuple(range(n)))]
    for shape in parts(n, n):
        offset, cycles = 0, []
        for k in shape:
            cycles.append(tuple(range(offset, offset+k)))
            offset += k
        if shape[0] > 1:
            yield 'S%d.%s' % (n, '-'.join(map(str, shape))), gens, perm(n, *cycles)


def mobius(p, a, b, c, d):
    def action(i):
        top, bottom = (a, c) if i == p else (a*i+b, c*i+d)
        return p if bottom % p == 0 else top * pow(bottom, -1, p) % p
    return tuple(action(i) for i in range(p+1))


def projective(p):
    generators = [mobius(p, 0, -1, 1, 0), mobius(p, 1, 1, 0, 1)]
    seen = {tuple(range(p+1))}
    for trace in range(p):
        for scale in range(1, p):
            representative = mobius(p, 0, -scale, pow(scale, -1, p), trace)
            if representative in seen:
                continue
            orbit = conjugacy_class(representative, generators)
            seen.update(orbit)
            yield f'PSL2({p}).t{trace}.s{scale}', generators, representative


def catalogue(specs, max_class=360):
    for spec in specs:
        n = int(spec[1:])
        entries = symmetric(n) if spec[0] == 'S' else projective(n)
        ordered = []
        for name, generators, x in entries:
            size = len(conjugacy_class(x, generators))
            if size <= max_class:
                ordered.append((size, name, generators, x))
        for size, name, gs, x in sorted(ordered):
            yield name, {'generators': list(map(list, gs)), 'meridian': list(x)}
