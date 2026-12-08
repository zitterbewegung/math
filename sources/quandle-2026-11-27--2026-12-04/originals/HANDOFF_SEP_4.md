# Checkpoint 4 — prime separators for all mixed signed right combs

Use this checkpoint alongside the original Checkpoint 3. The current run began with its pasted text; its original eight-page module and scripts y12–y15 were not available in the searches performed here. This package contains a new proof note and new checks. It does not replace or certify those original files.

## Main theorem for the manuscript

**All mixed signed right combs admit a linear prime bound in triangular SL₃.** Take any number of switches between a and b, either sign at each layer, and maximum step length N. Every prime p>100(N+1) admits an upper triangular SL₃(F_p) assignment separating each given unequal pair. In particular one prime below 200(N+1) suffices, with generator images chosen for the pair. Read Theorem 3 and allmixed/all_mixed_combs.md. The input family has a leaf at each left operand. A generic upper triangular matrix has ten parameters per generator *pair* in this proof; this is a broader certificate model than prescribing τ in SL₂.

The induction uses regular upper triangular centralizers when the outer operations agree. When final signs differ, the central coordinate's first-order term at q=1 records the sign independently of the inner subtrees. Terminal runs of length two require a different specialization. All of this takes place first over rational functions of characteristic p; polynomial degree then bounds the field size required. For unrestricted trees or DAGs which are distinguishable over generic upper triangular GL_d in characteristic zero, a separate theorem in the note gives p=O_d(n+1) at fixed d. Words in the third derived subgroup give explicit-in-principle obstructions to covering all free expressions with triangular 3×3 matrices.

## Sharper theorem for one switch

Start at a; repeatedly conjugate the left leaf b by the current value or its inverse in L≥1 signed steps, then similarly use the left leaf a for M≥0 signed steps. Compare any two different such descriptions with N=max(L+M,L′+M′). For **every prime p>6N+9**, an assignment of a,b to upper triangular matrices in SL₃(F_p) distinguishes the outputs. Some prime below 12N+18 therefore suffices. Both run lengths and both sign lists can differ. In the common-core case the prime can instead depend only on the outer length: the core can be any common b-headed term, of arbitrary size and shape. The explicit core construction uses A=diag(2v,2/v²,v/4) and B=I+E12+E23+E13/2. The central coordinate records the parities of suffixes of the sign list; they recover the order information that the first two coordinates lose.

Read Theorems 1 and 2 in one-switch-separation.tex/pdf and the full notes in sl3/. Case handling for unequal prefixes is essential. These are existence theorems for a matrix assignment for each pair. They neither prove the original rank-two transvection conjecture nor classify unrestricted free TREE-QEQ. This concerns free expressions; equality modulo knot-diagram relations is a separate problem.

## Other new results

- In ordered, end-padded, inside-out step lists, **all** leaf-left signed mixed combs have a canonical representation. Delete initial self-steps and compare the seed and surviving signed list. Worst-case sequential symbol-access time is Θ(n); comparison is DLOGTIME-uniform AC⁰ in that encoding. The proof uses centralizers in a free group and a separate opposite-sign argument. See comb/.
- For the original arithmetic lacomp, a polynomial prime exists for a fixed-width window of changed outer positions, regardless of its location. It also exists when (2^L−1) log(max(2,|supp a|))=O(log(L+M+2)), including every fixed L. Proofs are in the PDF. Neither restriction follows from merely bounding the number of changed positions in an arbitrarily wide window.
- For a common b-run, the methods in dual/ give a prime-square witness in SL₂(Z/p²) and a dual-number witness in SL₄(F_p) for any p>4M+8. For ordinary SL₂(F_p) with broader generator choices, rank2/ proves a polynomial cutoff if the raw prefix signs after the first sum to zero. These are distinct certificate models.
- At τ=2 the integral determinant of the transported vectors has an O(n)-operation straight-line program using a constant number of coordinates per node. An arbitrary short program giving a multiple of the primorial is insufficient to reverse the implication: determinant zero modulo p is only proportionality, and a whole twist family must be handled. Counting gives an Ω(j log j) node obstruction to simulating all j-operation integer programs up to fixed injective value recoding with linear node overhead. Polynomial-overhead simulation remains open.
- See Theorem 1.2 of https://arxiv.org/abs/2610.28338. It asserts unconditional B^{o(1)} arithmetic circuits for some positive multiple of B! for every sufficiently large B. Its circuit model is compatible up to additive constant cost. That statement conflicts with the proposed lower bound B^ε for *all* nonzero multiples of B#. Cheng's earlier paper, DOI 10.1016/j.tcs.2004.06.020, gives a conditional subpolynomial bound. We verified the 2026 theorem statement, not its full proof. Any viable lower-bound conjecture must account for the structure of the programs, output family or modular kernels.

## Corrections and numerical audit

With both indices starting at 1, full lacomp allows every nonzero ternary coefficient list a. The largest least prime through L≤5, 2≤M≤5 is 17 (22,072 triples); it is 11 on restricting to a_M=0 (7,192 triples). The witness c=(−1,−1,1,1), a=(−1,0,0,0,1) has its first successful specialization at p=17, τ=2. Appending a zero preserves the arithmetic question and changes the finite depth range. Through L≤8, 2≤M≤8 the unrestricted maximum is 23 among 5,013,300 triples. No sign symmetries were removed. This enumerates the stated arithmetic predicate; it makes no claim about all mixed tree pairs.

For equal outer lengths and ρ≠0 the raw vector sign d_M is relevant to exact signed-vector equality. Transvection matrices identify v with −v. The vectors (−1,−1) and (1,1) in the example at τ=1,c=(1),d=(1,−1),d′=(−1,1) show the distinction. Normalization of independent nonzero transvection parameters uses simultaneous GL₂ conjugacy. Clarify whether a one-parameter specialization attains all products or just a square class. Sparse polynomial statements must account for exponent bit length.

## Reproduce

Run the following from the extracted package root with Python 3.8+ supporting modular inverses in pow (use Python 3.10+ for int.bit_count).

    python3 allmixed/mixed_triangular_sweep.py
    python3 allmixed/test_all_mixed.py
    python3 allmixed/test_all_mixed.py --p 17 --depth 9
    python3 sl3/verify_sl3.py
    python3 sl3/test_uniform_separator.py
    python3 sl3/test_one_switch.py
    python3 checks/audit_lacomp.py --max-l 5 --max-m 5
    python3 checks/audit_lacomp.py --max-l 8 --max-m 8
    python3 comb/check_mixed_combs.py --depth 7
    python3 dual/verify_one_switch.py
    python3 rank2/check_braid_separator.py

At p=11, the independent triangular sweeps separated all 21,846 normalized mixed combs through depth 7 (11 assignments for seed 120126 and seven for seed 20261201). At p=17, six assignments separated all 349,526 normalized combs through depth nine. None of these sample counts is claimed minimal. The SL₃ checks also verified 17,360 coordinate predictions against direct matrix multiplication; 63 different suffix lists separated for each of five common cores at p=47. In the varying-prefix test, seven assignments at p=53 distinguished all 210 words (21,945 pairs) with initial length 1–3 and outer length 0–3. The canonical-list check compared 43,690 syntactic inputs with their reduced free-group words. The note compiles with standard pdflatex; run it twice. No Lean formalization or claim of publication priority is included.

## Prompt for the next manuscript chat

Integrate the all-mixed SL₃ theorem, the two more specialized SL₃ theorems, the canonical-list theorem, the two restricted rank-two arithmetic proofs and the corrected census in the appropriate LaTeX modules. Recheck the matrix proof against both matrix checkers, including unequal lengths, short first runs, and opposite signs. Keep the fixed-τ, twisted-transvection, unrestricted-SL₂, triangular-SL₃ and prime-square results in distinct rows. Verify primary prior art for the precise quantitative theorem. For Lean, start with the class-two product formula, the two conjugation updates, the suffix-parity recovery and the root-count argument. Beyond this checkpoint, the key tests are (i) arbitrary first-run imbalance with unrestricted ordinary SL₂ prime-field generators, (ii) a polynomial bound in the original scalar family for arbitrary run lengths and widely spaced changes, and (iii) a prime-witness proof for genuinely branching trees. The number of letter switches is already unrestricted for the triangular SL₃ comb result. Look for a larger class of branching trees visible in a fixed solvable matrix group, using the derived-series obstruction to delimit the claim. Preserve the unrestricted TREE-QEQ bounds and open status.
