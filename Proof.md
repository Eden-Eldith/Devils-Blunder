# A shortest repeating word for the 3×3×3 cube

**Research derivation and finite certificate · 25 December 2026**  
Algebra Chess / Blunderbust methodology by P. C. O'Brien (Eden Eldith). This construction was developed in the accompanying research session. It has computational checks and a mathematical proof below. It has not been externally reviewed or formally verified. No priority claim is made.

## Claim and conventions

Use the ordinary fixed-centre cube with indistinguishable centre orientations. A word is a fixed list of legal turns, repeated unchanged. The cube may reach solved after **any individual turn**, including inside a repetition. Let D be the least possible number of turns in the list, with a guarantee for every legal scramble.

$$D_{QTM}=D_{HTM}=34,326,986,725,785,600.$$

QTM allows the twelve signed quarter turns. HTM also allows the six half turns at unit cost. The construction uses only quarter turns. The number above counts one repeating block. It is not the time to first success, a description length, or the length of the seed file.

The decisive step is to preserve the **product in the full cube group** while filling in the intermediate positions. Preserving only the final quotient vertex would not suffice. The seed provided here defines the large word by the expansion below. A full expansion is unnecessary for the proof.

## 1. Counting gives the lower bound

Write group products in execution order, with positions multiplied on the right by moves. Let G be the cube group. Its size is 43,252,003,274,489,856,000. For a block of length l and product g the prefixes of the infinite repetition are precisely

$$g^j p_i,\quad 0\le i<l,\quad j\ge0,$$

where the p's are the prefixes of one block, beginning with the identity. To solve every initial position they must include every element of G, since the prefix required from x is its inverse. Hence l times the order of g is at least the size of G.

Every element has order at most 1,260. Here is a small exhaustive test of that bound. For n pieces with orientation modulus m, start with the triple (parity, residue, order) = (0,0,1) at size zero. Extend each size n−k triple by a k-cycle with net orientation j, for every k and residue j. Add k−1 to parity modulo two, add j to residue modulo m, and take the least common multiple of the old order and km/gcd(m,j). The cycle contribution follows because k applications return the pieces to place with orientation shifted by j. Keep zero final residue for (8,3) corners and (12,2) edges, and combine only equal parities by least common multiple. The maximum is 1,260. This exhausts the types even if some were unrealizable. The supplied seed attains the maximum. The checker also obtains the size of G from its generators.

Thus define N = |G|/1260 = 34,326,986,725,785,600. It remains to give a word of exactly N moves.

## 2. A finite starting cycle

Read certificate.txt in order. It has 7,800 pairs. The first move of each pair is a signed U or R turn. The second is a signed D, L, F or B turn. Let h be the product of this word and H the cyclic subgroup it generates. Use the labelled graph with vertices Hx and moves Hx → Hxs. These are right cosets, with H on the left. There are N vertices. The seed is closed in this graph, and its lift from the identity ends at h.

Define K = ⟨U,R⟩ and A = ⟨U,R,D,L⟩. Inside the graph call the sets of vertices HxK **tiles** and HxA **layers**. These are orbits under right multiplication. They need not have common sizes. Write x_i for the prefix just before pair i. The following finite statements are checked in independent.py.

| Fact | Result |
|---|---:|
| Order of h | 1,260 |
| Number of tiles Hx_i K touched by the seed | 7,800 |
| Number of layers in the graph | 80 |
| Layers touched by the seed | 80 |
| Smallest and largest numbers of seed tiles per layer | 7 and 157 |
| Size of K | 73,483,200 |
| Size of A | 21,119,142,223,872,000 |

Each pair's first edge lies in its own tile. Its second edge leads to the next tile, including the wrap to the start. Consequently the seed visits two vertices of each of its tiles and no other vertices. A face square has four distinct vertices everywhere. Otherwise some square of a face turn would be conjugate into H. The only involution in H is h raised to 630, moving four stickers, while a squared face turn moves twenty.

**How to check tile distinctness.** A collision for i and v requires some j with (h^j x_i) inverse times x_v in K. The inverse preimages under h^j x_i and x_v of every individually K-fixed address must therefore agree. The checker tests all 9,828,000 pairs (i,j), retaining all matching v. It tests actual subgroup membership for the 38 surviving comparisons with v greater than i. None pass. Reversing indices just inverts the exponent. There is no probabilistic hash comparison.

**How to check layer coverage.** The explicit 12-address set E in the checker is invariant as a set under A. Its orbit under G has 2,048 sets, equal to the index of A, so its stabilizer is exactly A. With products in execution order, xA is identified by the preimage of E under x. Multiplication on the left by H acts on those preimages by powers of h. Partition the 2,048 sets under that action and mark the layer of every x_i. All 80 orbits are marked.

## 3. A product-preserving cycle in any tile

Fix a tile and a particular U or R edge in it. We will construct a cycle through every vertex in that tile exactly once which contains this edge and whose lift has identity product. This works even if the tile has a nontrivial stabilizer.

The corner permutation parity is well-defined at Hx, since h is a product of an even number of quarter turns. Let K+ be the even subgroup of K. Generator calculations in independent.py give

$$|K^+|=36,741,600,\qquad [K^+,K^+]=K^+.$$

For either sign u of U and either sign r of R the two groups generated respectively by (ur,U²) and (ur,R²) both have that same order. They lie in K+, hence equal it. The commutator equality follows by computing the derived subgroup of ⟨UR,R²⟩. These are finite permutation-group calculations on 54 addresses.

**Cycle cover.** At every even vertex take u, at every odd vertex take r. This is a bijective successor map, since each opposite-parity target has a unique predecessor. Choose the sign to include the specified edge, regardless of its requested direction. The even vertices on one cycle are an orbit under ur. Each U square and each R square has two opposite selected edges.

**Switches.** If protecting a U edge, switch only on R squares, and conversely. On a square of the switching face replace the two selected edges by the other pair. In the directed cover this swaps the two destinations and merges two cycles when the edges lie on separate cycles. Contract the initial cycles. Two even positions related by the square of the switching turn belong to cycles joined by such a switch. The contracted graph is connected because ur and that square generate K+, which acts transitively on the tile's even positions. Use one switch per edge of a spanning tree. Different squares of that face are disjoint. Each tree edge merges two still-separate components. The result is a single cycle. On every square of either face there are still two opposite selected edges.

**Product proof.** Choose a representative t_v of each vertex v in the tile. For a path with label product b from v to w define its displacement d modulo 1,260 by

$$t_v b=h^d t_w.$$

This is unique, adds along paths and changes sign on reversal. For any k in K+ define

$$V(k)=\sum_{v\ \mathrm{even}} d(v,k).$$

Here d(v,k) uses w = vk. Since k permutes the even vertices, composition gives V(kk') = V(k) + V(k'). Thus V is a homomorphism into an abelian group. Every commutator has zero image and K+ equals its commutator subgroup, so V vanishes identically. In particular V(ur) is zero. This is exactly the sum of all directed edge displacements in the initial cycle cover, grouping each even-to-odd step with the following odd-to-even step.

Each switch preserves that sum. The old pair of directed edges followed in the difference by the reverses of the new pair forms a face square, whose label product is the fourth power of a quarter turn, the identity. The resulting single cycle therefore has displacement zero. Being closed, its actual product is the identity as claimed.

**Consequence.** Remove the protected edge. The complementary path between its endpoints, taken in the direction of the removed edge, has exactly the same group product as that edge. It visits every vertex in the tile. This is an exact substitution of individual legal moves.

## 4. Expand the seed, then include all remaining tiles

Replace the first turn of each seed pair by the complementary path of Section 3. The seed tiles are disjoint. Their paths plus the original inter-tile moves form one simple cycle with product h when started at the original boundary. All seed tiles are now filled.

In each layer form a directed graph on tiles by allowing only forward D and forward L as connectors, at any vertex of a tile. Within a tile one can use all of K. This directed graph is strongly connected because K, D and L generate A, and inverse D and L can each be effected by three positive turns. Take a directed spanning forest growing outward from all already filled tiles in that layer. Such roots exist by Section 2. A multi-source breadth-first traversal suffices.

Attach a child via D as follows. The parent retains a U edge on the U square at the chosen connector. Either of the two opposite selected U edges on that square leads to the very same child tile since U and D commute. If the edge runs from v to vU with either sign understood, replace it by D, the spanning path on the child from vD to vUD, and inverse D. The middle path has precisely the corresponding U product by Section 3. The replacement has the original product, and its only new vertices are the entire fresh child tile. Use the commuting pair R and L for an L connector.

**Why an edge is always available.** A root or attached tile has lost just one protected internal edge upon admission, leaving at least one selected edge per face square. On any one U square every positive D connector leads to the same tile. A forest never adds the same child twice. Thus that square is asked for at most one outgoing edge. The identical argument applies to R squares and positive L. Cuts of one face do not remove edges of the other face. This argument is why only forward connectors are used.

After all forest edges have been processed there is one cycle through all N vertices. Each substitution preserves the exact group product, so the final word still multiplies to h. Starting at H, execute it repeatedly. Its N prefixes of lengths zero through N−1 give one representative per H coset. The 1,260 successive left multiples by powers of h give every cube position exactly once before returning. This achieves the lower bound, even using quarter turns alone. The two claimed minima follow.

## 5. Deterministic expansion prescription

For a single fixed choice of the construction, order vertices by the lexicographically least 54-image permutation in their H coset. Order tiles and cycles by least vertex. Order move labels U, U inverse, R, R inverse, D, L, F, B. Use the given seed order and keep its starting boundary. When a sign is free use the positive sign. Use breadth-first trees with ties broken by the listed order of vertices and then moves. For each contracted pair keep the least witnessing square, ordered by sorted vertices. In the layer forest take the least witnessing face square for the directed connection. When an edge is needed take the least available selected edge on that square by sorted endpoints and traverse it in the current cycle direction. Expand in breadth-first order, inserting all children at their designated edges. All choices depend only on the supplied group and seed. There is no consultation of the user's scramble.

The certificate is a short mathematical specification with a finite verifier. This package does not materialize the 34 quadrillion moves or implement a practical random-access generator for them. The small seed on its own is not the universal repeating word.

## 6. Computational scope and provenance

The tensor implementation uses six 3×3 address boards and 18 exact turn operators. It batches the 18 successors of every seed prefix. The structural proof accounts for the expanded word. The Blunderbust contribution is the board masks and the Boolean predecessor calculation on move tensors, adapted from P. C. O'Brien's supplied Algebra Chess framework. The group argument and certificate search are additional steps. The fast candidate generator samples alternating words and screens their products. No inference of optimality depends on exhaustive sampling. A single successful upper-bound witness is enough because the independent lower bound permits all legal moves.

The earlier 80-layer path and its closing-cost estimate are not used. The new seed defines its own h, and hence its own quotient. The first tile has trivial H stabilizer and 73,483,200 positions. The Boolean pull code computes 349,919 switches on 349,920 initial cycles. The remaining tiles are covered by the uniform proof. independent.py uses a second move representation and checks the finite conditions. Both implementations were written in this session.

Background: [Bruce Norskog's Hamiltonian circuit](https://bruce.cubing.net/ham333/rubikhamiltonexplanation.html) gives the full-group UR cycle and nested-subgroup approach. The [repeating-word counting argument](https://puzzling.stackexchange.com/questions/11797/solving-rubiks-cube-with-one-algorithm/11802) supplies the starting lower bound. Neither reference is being cited as independent verification of the new certificate.
