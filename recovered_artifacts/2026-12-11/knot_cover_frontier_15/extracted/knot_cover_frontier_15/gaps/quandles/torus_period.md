# Exact two-strand periods of the fitted seven quandles

The positive two-strand braid acts on ordered colors by the permutation \(B(x,y)=(y,S_y(x))\), with \(S_y(x)=\mathrm{columns}[y][x]\). A coloring of the closure of \(\sigma_1^n\) corresponds to a fixed ordered pair of \(B^n\). For positive odd \(n\), this closure is the torus knot \(T(2,n)\). The one-crossing closure is the unknot. Idempotence gives exactly \(q\) fixed points of \(B\) for a quandle of size \(q\), one for each diagonal pair.

| Fitted table | Size | Distinct cycle lengths of \(B\) | Exact order |
| --- | ---: | --- | ---: |
| `rig-12-3` | 12 | 1, 2, 3, 5 | 30 |
| `rig-20-2` | 20 | 1, 2, 4, 5, 6 | 60 |
| `rig-30-3` | 30 | 1, 2, 3, 4, 5, 6, 10 | 60 |
| `rigclass-1512-779-84-1` | 84 | 1, 2, 3, 6, 9, 12 | 36 |
| `rigclass-288-1025-48-1` | 48 | 1, 3, 6, 12 | 12 |
| `rigclass-576-8652-72-2` | 72 | 1, 2, 4, 8 | 8 |
| `rigclass-720-765-90-2` | 90 | 1, 2, 4, 6, 8, 10 | 120 |

The order of each permutation is the least common multiple of its cycle lengths. The joint order is **\(L=360\)**. Thus \(B^{1+2kL}=B\) for every table and every \(k\ge1\). All knots \(T(2,1+720k)\) have the unknot profile \((12,20,30,84,48,72,90)\). More precisely, if \(c_d\) counts the cycles of length \(d\), the number of fixed points at exponent \(n\) is \(\sum_{d\mid n}d c_d\). The nontrivial odd cycle lengths in the seven tables are 3, 5 and 9. Consequently the seven counts coincide with the unknot profile for **exactly the positive odd \(n\) coprime to 15**. The value 360 measures the order of the joint permutation on all ordered pairs.

For odd positive \(n\), the torus-knot Alexander polynomial is \((t^n+1)/(t+1)\) up to multiplication by a unit, so \(\det T(2,n)=|\Delta(-1)|=n\). This makes the displayed infinite family pairwise distinct. [Ozsváth, Stipsicz and Szabó, *Grid Homology for Knots and Links*, Chapter 2](https://web.math.princeton.edu/~petero/GridHomologyBook.pdf)

Fox colorings provide explicit finite quandles that separate these knots. In the dihedral quandle of modulus \(m\), write the initial colors as \((x,x+d)\). One crossing sends them to \((x+d,x+2d)\), so closing after \(n\) crossings requires \(nd=0\) modulo \(m\). The count is \(m\gcd(m,n)\). With modulus \(m=n>1\), the knot has \(n^2\) colorings and the unknot has \(n\). Taking the larger exponent as the modulus also distinguishes any two different family members. The smallest odd collision above exponent one is \(T(2,7)\). Direct crossing iteration in the fitted tables reproduces the unknot profile, and direct Fox-7 enumeration gives 49 versus 7. Torus-knot quandle colorings and their Fox specializations have been studied by Asami and Kuga, among others. [Asami and Kuga, *Colorings of torus knots and their twist-spins*](https://www.math.s.chiba-u.ac.jp/~xasami/library/coloring.pdf)

The checker enumerates all \(q^2\) ordered pairs in each table and records every cycle multiplicity. It checks powers by binary composition and independently iterates the crossings for the small example. It reads the selected table names from `gaps/results/profile.json` and uses the Python standard library.

```sh
python gaps/quandles/torus_period.py > /tmp/torus_period.json
cmp /tmp/torus_period.json gaps/quandles/torus_period.json
```
