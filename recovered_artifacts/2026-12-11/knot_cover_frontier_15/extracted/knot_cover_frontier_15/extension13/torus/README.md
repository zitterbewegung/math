# The first cover degree distinguishing a torus knot from the unknot

Let $p,q>1$ be coprime, and let $\ell(n)$ denote the least prime factor of $n$. Interchange the parameters if needed so that $a=\ell(p)<b=\ell(q)$. The inequality is strict because the parameters are coprime. Write $S_d(K)$ for the multiset of integral first homology groups of connected unbranched degree-$d$ covers of the knot exterior, up to isomorphism over the exterior. There is one entry per cover, even when the same group occurs several times. The unknot exterior is a solid torus and has $S_d(U)=\{\mathbb Z\}$ in every degree.

**Theorem.** The least $d$ for which $S_d(T(p,q))\ne S_d(U)$ is $a$. The least degree at which the *numbers* of connected covers differ is $b$. More explicitly, for all $1\le d<b$,

$$
S_d(T(p,q))=\left\{\mathbb Z\oplus(\mathbb Z/q)^{\gcd(p,d)-1}\right\}.
$$

Thus the cut-off can be arbitrarily large even on prime knots. For any fixed $D$, take a prime $p>D$ and distinct primes $q,r>p$. All degrees through $D$ give the same singleton as the unknot for both $T(p,q)$ and $T(p,r)$. At $p$ the torsion subgroups are $(\mathbb Z/q)^{p-1}$ and $(\mathbb Z/r)^{p-1}$. Varying the larger prime gives infinitely many pairwise distinct prime knots in the same bounded profile. For an explicit example, $T(7,11)$, $T(7,13)$ and the unknot agree through degree six. At degree seven their respective single groups are $\mathbb Z\oplus(\mathbb Z/11)^6$, $\mathbb Z\oplus(\mathbb Z/13)^6$ and $\mathbb Z$. Nontrivial torus knots are prime. [Burde and Zieschang, *Knots*](https://www.maths.ed.ac.uk/~v1ranick/papers/burdzies.pdf)

## Cover classification below the first noncyclic degree

The torus-knot group is $G=\langle x,y\mid x^p=y^q\rangle$. The element $h=x^p=y^q$ is central because it commutes with both generators. Its abelianization is $\alpha:G\to\mathbb Z$, where $\alpha(x)=q$, $\alpha(y)=p$ and $\alpha(h)=pq$. Let $K_d=\ker(\alpha\bmod d)$. [Group presentation and center](https://perso.math.univ-toulouse.fr/annalestoulouse/files/2017/09/99-15-Teruaki-Kitano-Takayuki-Morifuji.pdf)

A connected degree-$d$ cover corresponds to a transitive representation $G\to S_d$ up to simultaneous conjugation. If $2\le d<b$, then $\gcd(q,d!)=1$. Choose $m$ with $mq\equiv1\pmod{d!}$. In any such representation the image of $y$ equals the image of $(y^q)^m=x^{pm}$, so the image group is cyclic. A transitive cyclic permutation group acts regularly. Since $G_{\rm ab}=\mathbb Z$, all transitive cyclic degree-$d$ actions give the same kernel $K_d$ and one cover. Degree one is immediate.

For $d<a$, we also have $\gcd(d,pq)=1$. The central $h$ generates $G/K_d$, so $G=K_d\langle h\rangle$ and $[K_d,K_d]=[G,G]$. Consequently $(K_d)_{\rm ab}\cong\alpha(K_d)=d\mathbb Z$.

At $d=a$, reduce $\alpha$ modulo $a$ and rescale so that $x$ advances one sheet. The element $y$ fixes each sheet. With transversal $1,x,\ldots,x^{a-1}$, the Schreier generators are $X=x^a$ and $Y_i=x^i yx^{-i}$ for $0\le i<a$. Each lifted relator gives $X^{p/a}=Y_i^q$. In the abelianization subtract the relation for $Y_0$ from the others. This splits off $a-1$ independent elements $Y_i-Y_0$ of order $q$. The remaining two generators satisfy $(p/a)X=qY_0$, a primitive relation since $\gcd(p/a,q)=1$. This proves the first distinction.

The same Schreier calculation works for any $k\mid p$. If $\gcd(d,q)=1$, take $k=\gcd(d,p)$. Since $\gcd(pq/k,d/k)=1$, the central $h\in K_k$ maps onto $K_k/K_d$ and $[K_k,K_k]=[K_d,K_d]$. Under abelianization $K_d$ maps to the kernel of $K_k^{\rm ab}\to\mathbb Z/(d/k)$ induced from the integral map $\alpha/k$. That kernel contains all torsion of $K_k^{\rm ab}$ and has finite index in its free rank-one part. This proves the displayed formula throughout $d<b$.

## The first degree with more than one cover

At degree $b$, choose $y=(1\,2\,\ldots\,b)$ and $x=(1\,2\,\ldots\,a)$. Both relator powers are the identity and $y$ acts transitively. Every permutation commuting with a full cycle belongs to its cyclic group. The nonidentity $x$ has a fixed point and hence lies outside that group. This provides a second connected cover. In particular $T(2,q)$, for odd prime $q$, separates from the unknot by homology at degree two and by counts at degree $q$. The ratio of the thresholds is unbounded.

There is an exact count at $b$. In every transitive action, $y$ must be a full $b$-cycle. Otherwise its order has no factor $b$ and is coprime to $q$, so its image is a power of $x$. Then $x$ must be a full cycle, as must $x^p$ since $b\nmid p$. Such a permutation cannot equal $y^q$. Fixing a full cycle $y$, the remaining choices are all $x\in S_b$ with $x^p=1$. Residual relabelings form $\langle y\rangle\cong C_b$. Each nonidentity $x$ has a free orbit, because commuting with a nonidentity power of $y$ would force $x\in\langle y\rangle$ and $x^p=1$ forces the identity there. Therefore the exact number of covers is

$$
1+\frac{\#\{x\in S_b:x^p=1\}-1}{b}.
$$

Their full homology spectrum can be computed by integer partitions of $b$. For cycle lengths $L_1,\ldots,L_k$ of $x$, all dividing $p$, use the graph of spaces for $\langle x\rangle *_{\langle h\rangle}\langle y\rangle$. It has two vertex circles and an edge cylinder attached with degrees $p,q$. The cover has $k$ vertex circles over $x$, one over $y$, and $b$ cylinders, since $h$ acts trivially. Its connected underlying graph supplies $b-k$ free cycles. The vertex generators satisfy $(p/L_i)X_i=(q/b)Y$ for $1\le i\le k$, by lifting the two attaching maps. Parallel cylinders impose the same relation. Thus the vertex contribution is the cokernel of these $k$ relations on $k+1$ generators. For a nonidentity type of multiplicities $m_j$ the cover multiplicity is $b!/(b\prod_j j^{m_j}m_j!)$, while the identity type gives one cover. Summing equal groups gives the unmarked spectrum. The measured cover counts at these thresholds include 2 for $T(2,3)$, 5 for $T(3,5)$, and 73 for $T(5,7)$.

## Cyclic cover homology in every degree

For the distinguished cyclic cover in *any* degree $d$, put $u=\gcd(d,p)$ and $v=\gcd(d,q)$. On $\mathbb Z/d$, the two vertex groups act by shifts $q,p$ and the edge group by $pq$. There are $v,u,uv$ orbits respectively. Since $\gcd(u,v)=1$, reducing an edge orbit modulo $v$ and $u$ identifies the connected underlying graph as $K_{v,u}$. The attaching degrees in the lifted circles are $p/u$ and $q/v$. Thus every pair of vertex generators satisfies $(p/u)X_j=(q/v)Y_i$. The common relation for $X_0,Y_0$ is primitive. Subtracting it from the other relations splits off the respective torsion factors. Adding the graph cycles gives

$$
H_1(K_d;\mathbb Z)\cong \mathbb Z^{1+(u-1)(v-1)}
\oplus (\mathbb Z/(p/u))^{v-1}
\oplus (\mathbb Z/(q/v))^{u-1}.
$$

## Verification and relation to prior work

`check.py` checks 42 complete cover spectra across nine coprime parameter pairs, including composite parameters. Regina enumerates the subgroups from the two-generator presentation. SnapPy and low-index independently reconstruct 36 of the same spectra by triangulating the exteriors of literal standard closed braids. Each computed first-noncyclic spectrum is also compared with the cycle-partition calculation when the run reaches that threshold. In 112 further checks, SnapPy constructs the cyclic covers of eight braid exteriors in every degree from 2 through 15 and compares their homology with the general formula. The machine-readable output records exact invariant factors and multiplicities. Zero denotes an infinite cyclic factor.

Noferini and Williams calculate all cyclic *branched* torus-knot cover homologies in Corollary D, giving the same cyclic result above after adding the exterior's free meridian summand. Baker and Petri study finite-degree torus-knot exterior covers and give a general permutation-root formula in Appendix A. Broaddus studies degree bounds for noncyclic covers of knot complements. These establish prior work on both ingredients. The derived application here identifies the two exact cutoffs for this unmarked exterior-cover comparison; no priority claim is made. [Noferini and Williams](https://arxiv.org/abs/1908.07331) · [Baker and Petri](https://arxiv.org/abs/2005.11956) · [Broaddus](https://arxiv.org/abs/math/0401120)

Run from the project root. The checker compares a fresh computation with the saved output.

```sh
python -m pip install 'snappy==3.3.2' 'low-index==1.3' 'regina==7.4.1' 'spherogram==2.4.1' 'sympy==1.14.0'
python extension13/torus/check.py
```
