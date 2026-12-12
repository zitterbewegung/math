# Prior art and research interpretation

1. W. Edwin Clark, Mohamed Elhamdadi, Masahico Saito and Timothy Yeatman, *Quandle Colorings of Knots and Applications*, Journal of Knot Theory and Its Ramifications 23 (2014), 1450035. https://arxiv.org/abs/1312.3307 and https://doi.org/10.1142/S0218216514500357. The abstract reports 26 finite quandles distinguishing all 2,977 prime oriented knots through 12 crossings up to mirror and reversal. The study examines 431 connected quandles of order at most 35. This is the nearest direct baseline for completeness on this finite census.

2. Benjamin A. Burton, *The Next 350 Million Knots*, SoCG 2020, 25:1–25:17. https://doi.org/10.4230/LIPIcs.SoCG.2020.25. Describes the census and its algorithm engineering, including polynomial filters and stronger topological computations. Large census processing and invariant cascades already have precedent.

3. Regina supporting data. https://regina-normal.github.io/data.html. The full classical census contains 352,152,252 nontrivial prime knots through 19 crossings. The complete 3–12 crossing subset is small enough for an initial experiment. Knot signatures identify diagrams up to specified symmetries. They do not canonically identify a knot type across Reidemeister moves.

4. Regina Link API. https://regina-normal.github.io/engine-docs/classregina_1_1Link.html. The experiment uses the installed 7.4 binding and inspects its methods. The online current documentation describes 7.4.1. Computed polynomial properties are cached, so cold timings explicitly use copies with cloneProps=False.

5. Sergei Gukov, James Halverson, Fabian Ruehle and Piotr Sułkowski, *Learning to Unknot*, https://arxiv.org/abs/2010.16263. Uses reinforcement learning to choose Markov and braid moves and produces explicit simplifying action sequences. Learned move selection therefore has close precedent as well.

Accessed 2026-11-28. Potential research value would be demonstrated lower cost at matched discrimination, larger-scale validated performance, stronger checkable certificate search, or generalization to heldout crossing ranges and knot families. This pilot makes no novelty claim and no universal completeness claim.
