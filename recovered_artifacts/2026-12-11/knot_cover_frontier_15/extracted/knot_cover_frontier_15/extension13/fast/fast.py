"""Exhaustive transitive symmetric-group actions using meridional crossing equations."""
from collections import Counter
from functools import lru_cache
from itertools import combinations, permutations
from pathlib import Path
import fcntl
from hashlib import sha256
import os
import subprocess
import sys
import regina

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
sys.path.insert(0,str(ROOT))



def equations_from_dt(dt):
    link=regina.Link.fromDT(dt)
    n=link.size()
    if link.countComponents()!=1 or n<1:
        raise ValueError("expected a nonempty knot diagram")
    arc=0
    strand=link.component(0)
    info=[[-1,-1,-1,c.sign()] for c in link.crossings()]
    for _ in range(2*n):
        i=strand.crossing().index()
        if strand.strand()==0:
            info[i][1]=arc
            arc=(arc+1)%n
            info[i][2]=arc
        else:
            info[i][0]=arc
        strand=strand.next()
    return n,[tuple(r) for r in info]


def plan(n,eqs):
    # Prefer an ordering of seed arcs that exposes as many consistency
    # equations as possible before assigning the last expensive meridian.
    masks=[(1<<o,(1<<u)|(1<<v),(1<<o)|(1<<u)|(1<<v)) for o,u,v,_ in eqs]
    all_arcs=(1<<n)-1

    @lru_cache(None)
    def state(subset):
        mask=sum(1<<arc for arc in subset)
        while True:
            before=mask
            for over,sides,_ in masks:
                if mask&over and mask&sides:
                    mask|=sides
            if before==mask:
                return mask

    @lru_cache(None)
    def score(subset):
        mask=state(subset)
        n_known=mask.bit_count()
        checks=sum(mask&all_three==all_three for _,_,all_three in masks)
        return checks-(n_known-len(subset)),n_known

    for r in range(1,min(n,4)+1):
        solutions=[ss for ss in combinations(range(n),r) if state(ss)==all_arcs]
        if solutions:
            choices=(order for ss in solutions for order in permutations(ss))
            seeds=max(choices,key=lambda x:tuple(score(tuple(sorted(x[:i]))) for i in reversed(range(1,len(x)))))
            break
    else:
        seeds=()
        while state(tuple(sorted(seeds)))!=all_arcs:
            current=state(tuple(sorted(seeds)))
            candidates=[i for i in range(n) if not current&(1<<i)]
            nxt=max(candidates,key=lambda i:state(tuple(sorted(seeds+(i,)))).bit_count())
            seeds=seeds+(nxt,)
    known=set()
    available=set(range(n))
    frames=[]
    rules=[]
    checks=[]
    for seed in seeds:
        known.add(seed)
        frame=[]
        while True:
            # Test all currently closed relations before extending more arcs.
            for i in sorted(available):
                o,u,v,s=eqs[i]
                if o in known and u in known and v in known:
                    frame.append((o,u,v,s,1));checks.append(eqs[i]);available.remove(i)
            for i in sorted(available):
                o,u,v,s=eqs[i]
                if o not in known: continue
                if u in known and v not in known:
                    rule=o,u,v,s
                elif v in known and u not in known:
                    rule=o,v,u,-s
                else:continue
                known.add(rule[2])
                frame.append((*rule,0));rules.append(rule);available.remove(i)
                break
            else:break
        frames.append(frame)
    if len(known)!=n or available:raise ValueError("incomplete seed schedule")
    # Each propagated arc gives a defining relation for a new generator.
    # Substitute it away, retaining only the residual relators on the seeds.
    def inverse(word):
        return [-g for g in reversed(word)]
    def reduce(word):
        result=[]
        for g in word:
            if result and result[-1]==-g:result.pop()
            else:result.append(g)
        return result
    words={a:[i+1] for i,a in enumerate(seeds)}
    def conjugate(o,u,sign):
        ov=words[o] if sign>0 else inverse(words[o])
        return reduce(ov+words[u]+inverse(ov))
    for o,u,v,sign in rules:
        words[v]=conjugate(o,u,sign)
    relators=[]
    for o,u,v,sign in checks:
        rel=reduce(conjugate(o,u,sign)+inverse(words[v]))
        while len(rel)>=2 and rel[0]==-rel[-1]:rel=rel[1:-1]
        if rel:relators.append(rel)
    return seeds,frames,relators


def homology(gens, relators, d):
    from flint import fmpz_mat
    parents=list(range(d))
    def root(i):
        while parents[i]!=i:
            i=parents[i]
        return i
    cols=0
    edges=[]
    inverses=[]
    for p in gens:
        indices=[]
        for i,j in enumerate(p):
            a,b=root(i),root(j)
            if a==b:
                indices.append(cols);cols+=1
            else:
                indices.append(-1);parents[a]=b
        edges.append(indices)
        inverses.append([p.index(i) for i in range(d)])
    if cols != (len(gens)-1)*d+1:
        raise ValueError("intransitive action")
    # Read every lifted relator; each non-tree directed edge contributes
    # its signed traversal count in the collapsed covering graph.
    rows=[]
    for rel in relators:
        transitions=[]
        for g in rel:
            idx=abs(g)-1
            if g>0:
                transitions.append((gens[idx],edges[idx],1))
            else:
                pi=inverses[idx]
                transitions.append((pi,[edges[idx][pi[s]] for s in range(d)],-1))
        for start in range(d):
            row=[0]*cols;s=start
            for p,indices,sign in transitions:
                col=indices[s]
                if col>=0:row[col]+=sign
                s=p[s]
            if s!=start:raise ValueError("relator fails on sheets")
            if any(row):rows.append(row)
    if not rows:
        return [0]*cols
    diag=fmpz_mat(rows).snf()
    factors=[abs(int(diag[i,i])) for i in range(min(len(rows),cols)) if diag[i,i]]
    return [f for f in factors if f>1]+[0]*(cols-len(factors))


CACHE_INFO = {
    6:(142822, "24baba9abc62b342a9dcd353a1bd88371ff97daa361dae00818360552f4c3728"),
    7:(5351446,"daef0cc5a7c4cd507fa4127dbab42eab4afb63bb0e7e1cb199ba86b5024d9cab"),
    8:(268538314,"1a4a09d4d3f2cdb7c9bb8249327f65250c45fa8fdb9c4017cbcf4616590e38b1"),
}


def native_command(d):
    """Prepare the local executable and optional immutable conjugation-table cache."""
    cache_dir=HERE/'.cache'
    cache_dir.mkdir(exist_ok=True)
    binary=HERE/'monodromy'
    source=HERE/'monodromy.cpp'
    if not binary.exists() or binary.stat().st_mtime < source.stat().st_mtime:
        with (cache_dir/'compiler.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if not binary.exists() or binary.stat().st_mtime < source.stat().st_mtime:
                target=binary.with_suffix(f'.{os.getpid()}.new')
                try:
                    subprocess.run(['c++','-O3','-std=c++17',str(source),'-o',str(target)],check=True)
                    target.replace(binary)
                finally:
                    target.unlink(missing_ok=True)
    cmd=[str(binary),str(d)]
    if d not in CACHE_INFO:
        return cmd
    expected_size,expected_digest=CACHE_INFO[d]
    cache=cache_dir/f'd{d}.bin'
    if not cache.exists() or cache.stat().st_size!=expected_size:
        with (cache_dir/f'd{d}.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if not cache.exists() or cache.stat().st_size!=expected_size:
                tmp=cache.with_suffix(f'.{os.getpid()}.tmp')
                try:
                    subprocess.run(cmd+['--build',str(tmp)],check=True)
                    if tmp.stat().st_size!=expected_size:
                        raise RuntimeError('incorrect generated table dimensions')
                    if sys.byteorder=='little':
                        h=sha256()
                        with tmp.open('rb') as f:
                            for block in iter(lambda:f.read(1<<20),b''):
                                h.update(block)
                        if h.hexdigest()!=expected_digest:
                            raise RuntimeError('incorrect generated table checksum')
                    tmp.replace(cache)
                finally:
                    tmp.unlink(missing_ok=True)
    return cmd+['--cache',str(cache)]

def spectrum(dt,d):
    n,eqs=equations_from_dt(dt)
    seeds,frames,relators=plan(n,eqs)
    numbers=[len(seeds),n,*seeds]
    for f in frames:
        numbers.append(len(f))
        for r in f:numbers.extend(r)
    native=native_command(d)
    stream=subprocess.run(native,input=' '.join(map(str,numbers)),
                          capture_output=True,text=True,check=True)
    counts=Counter()
    for line in stream.stdout.splitlines():
        perms=[[int(i) for i in value] for value in line.split()]
        if len(perms)!=len(seeds):raise ValueError('invalid monodromy record')
        value=tuple(homology(perms,relators,d))
        counts[value]+=1
    return [[list(k),n] for k,n in sorted(counts.items())]


if __name__=='__main__':
    import json,sqlite3,time
    from extension13.census.higher import full
    c=sqlite3.connect(f'file:{full.DB}?mode=ro',uri=True)
    name,d=sys.argv[1],int(sys.argv[2])
    row=c.execute(f'select dt,data from knots left join sigs on knots.d{d}=sigs.id where name=?',(name,)).fetchone()
    dt=full.decode(row[0]); t=time.perf_counter();s=spectrum(dt,d);elapsed=time.perf_counter()-t
    print(json.dumps({'name':name,'degree':d,'seconds':elapsed,'hist':s,'known_match':None if row[1] is None else json.loads(row[1])==s}),flush=True)
