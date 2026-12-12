"""Independently enumerate cover monodromies from braid Wirtinger relations.

The default through degree six uses only SymPy for integer Smith normal
form. An independent native Regina subgroup route is available for all
degrees and is selected by default at degree seven.
"""

from functools import cached_property, lru_cache
from itertools import combinations, permutations, product
from sympy import Matrix, ZZ
from sympy.matrices.normalforms import smith_normal_form

if __package__:
    from . import cover_homology as common
else:
    import cover_homology as common


def wirtinger(endpoint):
    """Construct over, under-in, under-out, sign tuples from crossing data."""
    n, word = endpoint
    active = list(range(n))
    equations = []
    for j, letter in enumerate(word, n):
        i = abs(letter) - 1
        a, b = active[i:i+2]
        if letter > 0:
            equations.append((a, b, j, 1))
            active[i:i+2] = j, a
        else:
            equations.append((b, a, j, -1))
            active[i:i+2] = b, j
    roots = list(range(n + len(word)))
    def find(x):
        while roots[x] != x:
            x = roots[x]
        return x
    for i, j in enumerate(active):
        roots[find(i)] = find(j)
    labels = {v: k for k, v in enumerate(sorted(set(map(find, range(len(roots))))))}
    eqs = [(labels[find(o)], labels[find(u)], labels[find(v)], s)
           for o, u, v, s in equations]
    return len(labels), eqs


def extend(known, equations):
    known = set(known)
    rules, used = [], set()
    while True:
        changed = False
        for k, (o, u, v, sign) in enumerate(equations):
            if o not in known:
                continue
            if u in known and v not in known:
                rule = o, u, v, sign
            elif v in known and u not in known:
                rule = o, v, u, -sign
            else:
                continue
            rules.append(rule)
            used.add(k)
            known.add(rule[2])
            changed = True
        if not changed:
            return known, rules, [e for k, e in enumerate(equations) if k not in used]


def seed_plan(arc_count, equations):
    """Choose meridians whose Wirtinger propagation expresses every other arc."""
    for size in range(1, min(arc_count, 3) + 1):
        for seeds in combinations(range(arc_count), size):
            known, rules, remaining = extend(seeds, equations)
            if len(known) == arc_count:
                return seeds, rules, remaining
    seeds, known = [], set()
    while len(known) < arc_count:
        choices = [(len(extend(seeds + [a], equations)[0]), a)
                   for a in range(arc_count) if a not in known]
        seeds.append(max(choices)[1])
        known, rules, remaining = extend(seeds, equations)
    return tuple(seeds), rules, remaining


def inverse(word):
    return [-x for x in reversed(word)]


def reduce_word(word):
    reduced = []
    for g in word:
        if reduced and reduced[-1] == -g:
            reduced.pop()
        else:
            reduced.append(g)
    return reduced


def presentation(seeds, rules, remaining):
    words = {a: [i + 1] for i, a in enumerate(seeds)}
    def conjugate(o, u, sign):
        w = words[o] if sign == 1 else inverse(words[o])
        return reduce_word(w + words[u] + inverse(w))
    for o, u, v, sign in rules:
        words[v] = conjugate(o, u, sign)
    relators = []
    for o, u, v, sign in remaining:
        rel = reduce_word(conjugate(o, u, sign) + inverse(words[v]))
        while len(rel) >= 2 and rel[0] == -rel[-1]:
            rel = rel[1:-1]
        if rel:
            relators.append(rel)
    return relators


@lru_cache(maxsize=4)
def perm_tables(degree):
    elements = list(permutations(range(degree)))
    codes = {p: i for i, p in enumerate(elements)}
    inv_codes = [codes[tuple(p.index(i) for i in range(degree))] for p in elements]
    # Words act on sheets left-to-right. The table row is a, column is b,
    # with entry a b a^-1 for this right-action convention.
    pos = []
    for a, ai in zip(elements, inv_codes):
        aminus = elements[ai]
        pos.append([codes[tuple(aminus[b[a[s]]] for s in range(degree))] for b in elements])
    neg = [pos[ia] for ia in inv_codes]
    classes = []
    seen = set()
    for x in range(len(elements)):
        if x not in seen:
            orbit = sorted({row[x] for row in pos})
            centralizer = [r for r,row in enumerate(pos) if row[x] == x]
            classes.append((x, orbit, centralizer))
            seen.update(orbit)
    return elements, inv_codes, pos, neg, classes


def transitive(gens, degree):
    seen, queue = {0}, [0]
    for sheet in queue:
        for perm in gens:
            target = perm[sheet]
            if target not in seen:
                seen.add(target)
                queue.append(target)
    return len(seen) == degree


def representations(arc_count, plan, degree):
    seeds, rules, remaining = plan
    elements, _, pos, neg, classes = perm_tables(degree)
    schedule = [(pos if s == 1 else neg, o, u, v) for o, u, v, s in rules]
    checks = [(pos if s == 1 else neg, o, u, v) for o, u, v, s in remaining]
    values = [0] * arc_count
    for first, orbit, centralizer in classes:
        if first == 0:
            continue  # All meridians would act trivially, at degree >= 2.
        covered = set()
        for tail in product(orbit, repeat=len(seeds)-1):
            assignment = (first,) + tail
            if assignment in covered:
                continue
            for i, x in zip(seeds, assignment):
                values[i] = x
            for table, o, u, v in schedule:
                values[v] = table[values[o]][values[u]]
            if any(table[values[o]][values[u]] != values[v] for table, o, u, v in checks):
                continue
            for g in centralizer:
                covered.add(tuple(pos[g][x] for x in assignment))
            gens = [elements[x] for x in assignment]
            if transitive(gens, degree):
                yield gens


def abelianization(gens, relators, degree):
    """Collapse a spanning tree of the lifted presentation's 1-skeleton."""
    parent = list(range(degree))
    def root(s):
        while s != parent[s]:
            s = parent[s]
        return s
    index = {}
    for i, perm in enumerate(gens):
        for s, t in enumerate(perm):
            sr, tr = root(s), root(t)
            if sr == tr:
                index[i, s] = len(index)
            else:
                parent[sr] = tr
    if len(index) != (len(gens)-1)*degree+1:
        raise ValueError("intransitive monodromy")
    cols = len(index)
    inverse_gens = [tuple(perm.index(s) for s in range(degree)) for perm in gens]
    rows = []
    for word in relators:
        for start in range(degree):
            s = start
            row = [0] * cols
            for letter in word:
                i = abs(letter)-1
                if letter > 0:
                    origin, s, sign = s, gens[i][s], 1
                else:
                    s = inverse_gens[i][s]
                    origin, sign = s, -1
                col = index.get((i, origin))
                if col is not None:
                    row[col] += sign
            if s != start:
                raise ValueError("relator fails on lifted sheets")
            if any(row):
                rows.append(row)
    if not rows:
        return [0] * cols
    diagonal = smith_normal_form(Matrix(rows), domain=ZZ).diagonal()
    diag = [abs(int(x)) for x in diagonal if x != 0]
    return [a for a in diag if a != 1] + [0] * (cols - len(diag))


class ReginaSpectrum:
    """Native index-k subgroup enumeration from the unsimplified crossing equations."""

    def __init__(self, arc_count, equations):
        import regina
        self.group = regina.GroupPresentation(arc_count)
        for over, under, out, sign in equations:
            relation = regina.GroupExpression()
            for i, power in ((over, sign), (under, 1), (over, -sign), (out, -1)):
                relation.addTermLast(i, power)
            self.group.addRelation(relation)
        self.group.simplify()

    def spectrum(self, degree):
        factors = []
        for subgroup in self.group.enumerateCovers(degree):
            h1 = subgroup.abelianisation()
            torsion = [int(str(h1.invariantFactor(i))) for i in range(h1.countInvariantFactors())]
            factors.append(torsion + [0] * h1.rank())
        return common.histogram(factors)


class RawSpectrum:
    def __init__(self, endpoint):
        self.arc_count, self.eqs = wirtinger(endpoint)

    @cached_property
    def plan(self):
        return seed_plan(self.arc_count, self.eqs)

    @cached_property
    def relators(self):
        return presentation(*self.plan)

    @cached_property
    def regina(self):
        return ReginaSpectrum(self.arc_count, self.eqs)

    def spectrum(self, degree, backend="auto"):
        if type(degree) is not int or degree not in common.SUPPORTED_DEGREES:
            raise ValueError("unsupported cover degree")
        if backend == "regina" or (degree == 7 and backend == "auto"):
            return self.regina.spectrum(degree)
        if backend not in ("auto", "permutations") or degree > 6:
            raise ValueError("exhaustive meridional permutations support degrees through six")
        reps = representations(self.arc_count, self.plan, degree)
        return common.histogram(abelianization(r, self.relators, degree) for r in reps)


def discover(pair, degrees=common.DEGREES, *, backend="auto"):
    pair = common.normalize(pair)
    degrees = list(degrees)
    if not degrees or any(type(d) is not int or d not in common.SUPPORTED_DEGREES for d in degrees):
        raise ValueError("invalid degrees")
    if degrees != sorted(set(degrees)):
        raise ValueError("degrees must increase")
    independent = [RawSpectrum(endpoint) for endpoint in pair]
    spectra = []
    for degree in degrees:
        left, right = [endpoint.spectrum(degree, backend) for endpoint in independent]
        spectra.append({"degree": degree, "left": left, "right": right})
        if left != right:
            return {"method": common.METHOD, "version": 1, "pair_sha256": common.digest(pair),
                    "separating_degree": degree, "spectra": spectra}
    return None


def replay(pair, cert, *, backend="auto"):
    """Reject changes to any spectrum, raw input digest, degree or multiplicity."""
    try:
        records = cert["spectra"]
        if type(records) is not list or not 1 <= len(records) <= len(common.SUPPORTED_DEGREES):
            return False
        if cert.get("pair_sha256") != common.digest(common.normalize(pair)):
            return False
        expected = discover(pair, [rec["degree"] for rec in records], backend=backend)
        return common._same_json(expected, cert)
    except (KeyError, TypeError, ValueError, ArithmeticError, RuntimeError):
        return False
