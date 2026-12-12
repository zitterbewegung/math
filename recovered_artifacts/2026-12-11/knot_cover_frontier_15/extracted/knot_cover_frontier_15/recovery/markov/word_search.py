"""Find two closure-preserving move paths meeting at the same closed braid.

Run with python word_search.py input.json output.json [--limit 15000].
The bounded search uses a heap, ordered by width then length, and never
inserts generators. Its failure has no mathematical interpretation.
"""
import argparse
from collections import defaultdict
from functools import lru_cache
import heapq
import itertools
import json
from pathlib import Path
from time import perf_counter


def inv(word):
    return tuple(-g for g in reversed(word))


def reflected(n, w):
    return tuple((n - abs(x)) * (1 if x > 0 else -1) for x in w)


def rotate(w, k):
    return w[k:] + w[:k]


@lru_cache(maxsize=50000)
def canon(n, w):
    """Choose a word from its cyclic shifts and half-twist conjugates."""
    if not w:
        return (n, w), (False, 0)
    return min((((n, rotate(v, k)), (flipped, k))
                for flipped, v in ((False, w), (True, reflected(n, w)))
                for k in range(len(w))))


@lru_cache(maxsize=None)
def replacements(n):
    """Use cyclic subwords of the length-six Artin and four-letter commutator relators."""
    rules = defaultdict(set)
    for x in range(1, n - 1):
        y = x + 1
        r = (x,y,x,-y,-x,-y)
        for rel in (r, inv(r)):
            for k in range(len(r)):
                q = rotate(rel, k)
                for length in (3,4,5,6):
                    rules[q[:length]].add(inv(q[length:]))
    for x in range(1,n):
        for y in range(x + 2,n):
            r = (x,y,-x,-y)
            for rel in (r,inv(r)):
                for k in range(len(r)):
                    q = rotate(rel, k)
                    for length in (2,3,4):
                        rules[q[:length]].add(inv(q[length:]))
    for x in range(1,n):
        rules[x,-x].add(())
        rules[-x,x].add(())
    return {key: tuple(sorted(v)) for key,v in rules.items()}


def choices(n, w):
    m = len(w)
    for edge in {1,n-1}:
        indices = [i for i, g in enumerate(w) if abs(g) == edge]
        if len(indices) == 1:
            i = indices[0]
            v = rotate(w, i + 1)[:-1]
            if edge == 1:
                v = tuple((abs(g)-1) * (1 if g>0 else -1) for g in v)
            yield (n-1, v), ('destabilize', edge)
        elif len(indices) == 2 and w[indices[0]] == -w[indices[1]]:
            yield (n, tuple(-g if abs(g) == edge else g for g in w)), ('exchange',edge)
    rw = w+w
    rules = replacements(n)
    for i in range(m):
        for size in range(2,min(6,m)+1):
            subword = rw[i:i+size]
            for new in rules.get(subword, ()):
                v = new + rw[i+size:i+m]
                yield (n,v), ('rewrite',i,size,new)


def pack_step(raw_move, norm):
    return {'move':raw_move,'reflect':norm[0],'rotate':norm[1]}


class Frontier:
    def __init__(self, braid):
        n, w = braid
        self.start, self.norm = canon(n, tuple(w))
        self.parents = {self.start:None}
        self.q = [(n,len(w),0,self.start)]
        self.counter = itertools.count(1)
        self.expanded = 0

    def expand(self, other):
        n, _, _, current = heapq.heappop(self.q)
        self.expanded += 1
        for (nn,ww), op in choices(n, current[1]):
            node, norm = canon(nn,ww)
            if node in self.parents:
                continue
            self.parents[node] = (current, pack_step(op,norm))
            if node in other.parents:
                return node
            heapq.heappush(self.q,(nn,len(ww),next(self.counter),node))
        return None

    def path(self, node):
        out = []
        while self.parents[node] is not None:
            node, step = self.parents[node]
            out.append(step)
        return [pack_step(('start',), self.norm)] + out[::-1]


def search(pair, limit, seconds=None):
    deadline = None if seconds is None else perf_counter() + seconds
    fs = [Frontier(b) for b in pair]
    end = fs[0].start if fs[0].start == fs[1].start else None
    for _ in range(limit):
        if end is not None or (deadline is not None and perf_counter() >= deadline):
            break
        if not any(f.q for f in fs):
            break
        for i,f in enumerate(fs):
            if f.q:
                end = f.expand(fs[1-i])
                if end is not None:
                    break
    out = {'expanded':[f.expanded for f in fs],'seen':[len(f.parents) for f in fs]}
    if end is not None:
        out['paths'] = [f.path(end) for f in fs]
        out['meeting_point'] = end
    return out


def discover(pair, *, max_expansions=150000, seconds=1.0):
    """Return a replayable certificate, or None if the bounded search misses."""
    if len(pair) != 2:
        raise ValueError('expected a pair of braids')
    result = search(pair, max_expansions, seconds)
    if 'paths' not in result:
        return None
    return json.loads(json.dumps({
        'method':'closed-braid-word-paths', 'verdict':'equivalent',
        'pair':pair, 'paths':result['paths'], 'meeting_point':result['meeting_point']
    }))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--limit',type=int,default=15000)
    p.add_argument('--ids',nargs='*')
    args=p.parse_args()
    rows=[]
    for case in json.loads(args.input.read_text()):
        pair=case['pair']
        if args.ids is None:
            if case['family']!='independent_positive' or pair[0][0]==pair[1][0]:
                continue
        elif case['id'] not in args.ids:
            continue
        start=perf_counter()
        result=search(pair,args.limit)
        row={'id':case['id'],'pair':pair,'limit_per_side':args.limit,**({'method':'closed-braid-word-paths','verdict':'equivalent'} if 'paths' in result else {}),**result,'seconds':perf_counter()-start}
        rows.append(row)
        print(row['id'],result['expanded'],[len(p) for p in result.get('paths',[])],row['seconds'],flush=True)
        args.output.write_text(json.dumps(rows,indent=2)+'\n')

if __name__=='__main__':
    main()
