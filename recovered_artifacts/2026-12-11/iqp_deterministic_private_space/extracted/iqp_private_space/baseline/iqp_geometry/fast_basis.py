"""Exact packed change of variables for degree <=3 Boolean ANFs."""
from geometry import bits, parity, slices, contract

def qeval(rows,v):
    return sum(parity(rows[i]&v&~((1<<(i+1))-1)) for i in bits(v))&1

def fast_transform(f,cols):
    n=len(cols);T=slices(f,n);Q=[0]*n;lin=0;out={0} if 0 in f else set()
    for t in f:
        if t.bit_count()==1:lin^=t
        elif t.bit_count()==2:
            i,j=bits(t);Q[i]^=1<<j;Q[j]^=1<<i
    for i,v in enumerate(cols):
        # Linear part of D_v f, excluding the constant.
        ell=sum((qeval(T[j],v)^parity(Q[j]&v))<<j for j in range(n))
        if parity((ell^lin)&v)^qeval(Q,v):out.add(1<<i)
        A=contract(T,v)
        for j in range(i+1,n):
            w=cols[j]
            if qeval(A,w)^parity(ell&w):out.add((1<<i)|(1<<j))
            a=0
            for p in bits(w):a^=A[p]
            for k in range(j+1,n):
                if parity(a&cols[k]):out.add((1<<i)|(1<<j)|(1<<k))
    return out

from itertools import combinations
from random import Random
from geometry import Span, common_kernel, basis, combine, inverse_matrix
from fibre import complement, polar_matrices, local_full_dual, multiply_matrix, add_matrix, matrix_vector, transpose_columns, BinarySpace


def fast_blocks(mats):
    """Split with random relative operators, then deterministic basis/pair sums.
    Check every generator preserves every final block and every polar form is
    block orthogonal. Random probes only change speed, not correctness.
    """
    d=len(mats[0]); inv=inverse_matrix(mats[0]); Rs=[multiply_matrix(inv,B) for B in mats[1:]]
    blocks=[[1<<i for i in range(d)]]
    rng=Random(82)
    def ops():
        for _ in range(12):
            R=[0]*d
            for i in bits(rng.getrandbits(len(Rs))):R=[a^b for a,b in zip(R,Rs[i])]
            yield R
        yield from Rs
        for A,B in combinations(Rs,2):yield add_matrix(A,B)
    # On promised modules the zero/invertible property guarantees safe splits.
    # For general inputs an invalid split is rejected at the final checks.
    for R in ops():
        out=[]
        for U in blocks:
            # If a block has polar-map rank <=2, it need not split further.
            # Do not use a guessed module size as a correctness condition.
            images=[matrix_vector(R,v) for v in U]
            im=Span(images).rows()
            if not im or len(im)==len(U):out.append(U);continue
            ker=[combine(U,k) for k in Span(transpose_columns(images,d)).null(len(U))]
            if len(Span(im+ker))!=len(U):out.append(U);continue
            sp=BinarySpace(U)
            if any(not sp.contains(v) for v in im):raise ValueError('noninvariant block')
            out.extend((im,ker))
        blocks=out
        # All local polar-map ranks <=2 => sufficient for the full-fibre verifier.
        if all(len(Span(sum(matrix_vector(A,v)<<(j*d) for j,v in enumerate(U)) for A in Rs))<=2 for U in blocks):break
    if len(Span(sum(blocks,[])))!=d:raise ValueError('bad module basis')
    for U in blocks:
        sp=BinarySpace(U)
        if any(not sp.contains(matrix_vector(A,v)) for A in Rs for v in U):raise ValueError('noninvariant final block')
    return blocks


def recognize_private(n,f,W,canonical=True):
    d=len(W);r=n-d
    if d<2 or d%2 or r<1 or len(Span(W))!=d:raise ValueError('invalid private space')
    C=complement(W,n);P=C+W;g=fast_transform(f,P);mats=polar_matrices(g,r,d)
    blocks=fast_blocks(mats)
    P=C+[combine(W,v) for v in sum(blocks,[])];g=fast_transform(f,P);mats=polar_matrices(g,r,d)
    cm=(1<<r)-1;G={t for t in g if t&~cm==0};ell=[set() for _ in range(d)]
    for t in g:
        w=t>>r
        if w.bit_count()==1:ell[next(bits(w))].add(t&cm)
    owners=[j for j,B in enumerate(blocks) for _ in B]
    for B in mats:
        if any(B[i]>>j&1 and owners[i]!=owners[j] for i,j in combinations(range(d),2)):raise ValueError('cross-block polar')
    if canonical:verify_rank_four_span(g,r,blocks,mats)
    return P,g,r,blocks,mats,ell,G


def fast_verify_private(n,f,W,max_local_controls=2,canonical=True):
    P,g,r,blocks,mats,ell,G=recognize_private(n,f,W,canonical)
    cm=(1<<r)-1
    meta=[];pos=0
    for U in blocks:
        b=len(U);mask=(1<<b)-1
        local=[tuple((A[i]>>pos)&mask for i in range(pos,pos+b)) for A in mats]
        D,info=local_full_dual(local,ell[pos:pos+b],r+pos,max_local_controls)
        G.symmetric_difference_update(D);meta.append(info);pos+=b
    deg=max(((t&cm).bit_count() for t in G),default=0)
    if deg>2:raise ValueError('conditional dual exceeds quadratic control degree')
    return P,G,r,{'modules':meta,'conditional_degree':deg,'dual_terms':len(G),'canonical_rank_four':canonical}


def verify_rank_four_span(g,r,blocks,mats):
    """Deterministic certificate that W equals span{v: rank(T_v)<=4}.
    Does not rely on the probability of the discovery stage.
    """
    d=sum(map(len,blocks));n=r+d;T=slices(g,n);control_rows=[];pos=0
    for U in blocks:
        b=len(U);mask=(1<<b)-1
        if b<8:raise ValueError('private block dimension below rank gap')
        local=[tuple((A[i]>>pos)&mask for i in range(pos,pos+b)) for A in mats[1:]]
        packed=[sum(row<<(i*b) for i,row in enumerate(A)) for A in local]
        sp=Span(packed)
        if len(sp)!=2:raise ValueError('local polar map rank not two')
        A,B=sp.rows()
        for p in (A,B,A^B):
            if len(Span((p>>(i*b))&mask for i in range(b)))!=b:raise ValueError('singular nonzero linear slice')
        # Collect the two independent control forms by rows of the linear map.
        control_rows.extend(sum(((p>>j)&1)<<i for i,p in enumerate(packed)) for j in range(b*b))
        pos+=b
    if len(Span(control_rows))!=r:raise ValueError('control maps have common kernel')
    for i in range(r,n):
        sp=Span()
        for row in T[i]:
            sp.add(row)
            if len(sp)>4:raise ValueError('private basis contraction exceeds rank four')
    return True
