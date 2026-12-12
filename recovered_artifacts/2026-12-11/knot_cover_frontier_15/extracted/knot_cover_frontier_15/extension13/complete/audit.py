"""Cross-check local moves against Regina 7.4, including same-arc R2 additions."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from reidemeister import neighbors, canonical, braid_diagram, faces, search, replay, _tower_at_least, at_bound
import regina


def to_regina(w):
    if not w:
        return regina.Link(1)
    signs=[0]*(len(w)//2)
    traversal=[]
    for v in w:
        signs[v//4]=1 if v&1 else -1
        traversal.append((v//4+1)*(1 if v&2 else -1))
    return regina.Link.fromData(signs,[traversal])


def from_regina(d):
    start=d.component(0); cur=start; result=[]
    for _ in range(2*d.size()):
        c=cur.crossing()
        result.append(4*c.index()+2*cur.strand()+int(c.sign()>0))
        cur=cur.next()
    return canonical(result)


def native(w):
    d=to_regina(w)
    out=defaultdict(set)
    def add(op,c):
        if c is not None:
            out[op].add(from_regina(c))
    for c in d.crossings():
        add('R1-',d.withR1(c));add('R2-',d.withR2(c))
    arcs=[d.strand(i) for i in range(2*d.size())] or [d.strand(-1)]
    for a in arcs:
        for side in range(2):
            for sign in (-1,1):
                add('R1+',d.withR1(a,side,sign))
            add('R3',d.withR3(a,side))
            for b in arcs:
                for side_b in range(2):
                    add('R2+',d.withR2(a,side,b,side_b))
    return out


def main():
    for top in range(3):
        for base, exponent in [(2,0),(2,1),(3,1),(2,2)]:
            expected=top
            for _ in range(base**exponent):
                expected=1<<expected
            assert _tower_at_least(expected,top,base,exponent)
            assert not _tower_at_least(expected-1,top,base,exponent)
    assert at_bound(1,0) and not at_bound(0,0) and not at_bound(1<<1000,2)
    states={()}
    for _ in range(3):
        states.update(v for w in list(states) for op,v in neighbors(w,3))
    for n,word in [(2,[1]*3),(3,[1,-2]*2),(3,[1,2]*4),(4,[1,-2,3]*3),
                   (3,[1,2,1,2]),(3,[1,-2,-1,-2]), (3,[1,-1,2,-1])]:
        states.add(braid_diagram([n,word]))
    totals=Counter();extra=0
    for w in sorted(states,key=lambda d:(len(d),d)):
        assert from_regina(to_regina(w))==w
        native_moves=native(w); ours=defaultdict(set)
        for op,v in neighbors(w):
            faces(v,False)
            ours[op].add(v)
        for op in ('R1+','R1-','R2-','R3','R2+'):
            assert native_moves[op]<=ours[op],(op,'omitted',w,native_moves[op]-ours[op])
            if op!='R2+':
                assert ours[op]==native_moves[op],(op,'extra',w,ours[op]-native_moves[op])
            else:
                for v in ours[op]-native_moves[op]:
                    d=to_regina(v)
                    assert any(from_regina(y)==w for c in d.crossings() if (y:=d.withR2(c)) is not None)
                    extra+=1
            totals[op]+=len(ours[op])
    examples=[([[1,[]],[2,[1]]],1,'equivalent'),([[2,[1]],[1,[]]],1,'equivalent'),
              ([[2,[1]*3],[2,[1,1,1,1,-1]]],1,'equivalent'),
              ([[2,[1,1,1,1,-1]],[2,[1]*3]],1,'equivalent'),
              ([[3,[1,2,1,1]],[3,[2,1,2,1]]],1,'equivalent'),
              ([[2,[1]*3],[2,[-1]*3]],1,'unknown'),([[2,[1]*3],[2,[1]*3]],0,'equivalent')]
    records=[]
    for pair,d,verdict in examples:
        r=search(pair,d); assert r['verdict']==verdict,r
        if 'certificate' in r:
            assert replay(pair,r['certificate'])=='equivalent'
        records.append({'pair':pair,**r})
    data={'regina':regina.versionString(),'diagrams':len(states),'unique_neighbors_within_each_move':dict(totals),
          'same_arc_additions_reversed_in_regina':extra,'examples':records}
    Path(__file__).with_name('audit.json').write_text(json.dumps(data,indent=2)+'\n')
    print(len(states),totals,extra)


if __name__=='__main__': main()
