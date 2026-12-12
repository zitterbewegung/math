"""Bounded strand pickup search. Search hints are never consumed by replay."""
from collections import defaultdict, deque
from functools import lru_cache

from bridge_check import braid_diagram, canonical, cut, faces, verify


def cuts(word, all_parts=False):
    m = len(word)
    if not m:
        yield 0, 0, True
        yield 0, 0, False
        return
    for j, x in enumerate(word):
        over = bool(x & 2)
        if all_parts:
            yield j, 0, over
            yield j, 0, not over
        if not all_parts and bool(word[j-1] & 2) == over:
            continue
        size = 1
        while bool(word[(j+size) % m] & 2) == over:
            if all_parts:
                yield j, size, over
            size += 1
        yield j, size, over


def keycuts(word, all_parts=False):
    for j, size, over in cuts(word, all_parts):
        yield (cut(word, j, size, over), over), (j,size)


@lru_cache(maxsize=8192)
def reconnections(core, over, slack):
    f = faces(core, True)
    dual = defaultdict(list)
    for i in range(len(core)+1):
        left, right = f[2*i:2*i+2]
        if left != right:
            dual[left].append((right, i, int(over)))
            dual[right].append((left, i, int(not over)))
    start, goal = f[-1], f[0]
    dist, q = {goal:0}, deque([goal])
    while q:
        u = q.popleft()
        for v, e, sign in dual[u]:
            if v not in dist:
                dist[v] = dist[u]+1
                q.append(v)
    bound = dist[start] + slack
    words = set()
    def insert(steps):
        extra = {}
        arc = []
        label = len(core)//2
        for i,(e,sign) in enumerate(steps):
            raw = (label+i)*4 + sign
            extra[e] = raw + 2*int(not over)
            arc.append(raw + 2*int(over))
        w = []
        for i in range(len(core)+1):
            if i in extra:
                w.append(extra[i])
            if i < len(core):
                w.append(core[i])
        words.add(canonical(w+arc))
    def walk(u, used, route):
        if u == goal:
            insert(route)
            return
        for v, e, sign in dual[u]:
            if v not in used and len(route)+1+dist[v] <= bound:
                walk(v, used | {v}, route+[(e,sign)])
    walk(start, {start}, [])
    return tuple(sorted(words, key=lambda w:(len(w),w)))


def witness(a,b):
    if a == b:
        return None
    first = dict(keycuts(a, True))
    for key,q in keycuts(b, True):
        if key in first:
            return [first[key], q, key[1]]
    raise RuntimeError('no shared open core')


def trace(a, parents):
    nodes = [a]
    while parents[a] is not None:
        a = parents[a]
        nodes.append(a)
    return nodes


def make_certificate(left, right, states, other):
    path = trace(left, states)[::-1] + trace(right, other)
    path = [v for k,v in enumerate(path) if not k or v != path[k-1]]
    if len(path) == 1:
        path.append(path[0])
    return {'intermediate':[list(x) for x in path[1:-1]],
            'cuts':[witness(a,b) for a,b in zip(path,path[1:])]}


def search(pair, layers=6, width=16, slack=1, growth=1):
    a,b = map(braid_diagram, pair)
    faces(a,False)
    faces(b,False)
    states = [{a:None}, {b:None}]
    cores = [{},{}]
    front = [[a],[b]]
    for depth in range(layers+1):
        for side in (0,1):
            for w in front[side]:
                if w in states[1-side]:
                    n,m = (w,w)
                    return make_certificate(n,m,*states)
                for key,p in keycuts(w,True):
                    if key in cores[1-side]:
                        v = cores[1-side][key]
                        n,m = (w,v) if side == 0 else (v,w)
                        return make_certificate(n,m,*states)
                    cores[side].setdefault(key,w)
        if depth == layers:
            break
        for side in (0,1):
            upcoming = {}
            for w in front[side]:
                for (core,over),_ in keycuts(w):
                    for v in reconnections(core,over,slack):
                        if len(v) <= len(w)+2*growth and v not in states[side]:
                            upcoming.setdefault(v,w)
            front[side] = sorted(upcoming, key=lambda x:(len(x),x))[:width]
            for w in front[side]:
                states[side][w] = upcoming[w]
        if not any(front):
            break
    return None
