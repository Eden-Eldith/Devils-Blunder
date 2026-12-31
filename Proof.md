# A shortest repeating word for the 3×3×3 cube

**Phillip Charles O'Brien (Eden Eldith) · 25 December 2026 · Revised 31 December 2026**

[Project](README.md) · [Illustrated guide](docs/guide.md) · [Original derivation](https://github.com/Eden-Eldith/Devils-Blunder/blob/dfacb433119e402076a55c45f6c02633a5abeb6c/Proof.md) · [Paper](paper/main.pdf) · [Wolfram calculations and proof checks](verification/README.md) · [Research record](docs/research-excerpts.md)

## Theorem and conventions

Use the ordinary fixed-centre cube with indistinguishable centre orientations. A word is a fixed list of legal turns, repeated unchanged. The cube may reach solved after **any individual turn**, including inside a repetition. Let $D$ be the least possible number of turns in the list, with a guarantee for every legal scramble.

$$
D_{\mathrm{QTM}}=D_{\mathrm{HTM}}=34{,}326{,}986{,}725{,}785{,}600.
$$

The quarter-turn metric (QTM) permits the twelve signed quarter turns. The half-turn metric (HTM) also permits the six half turns at unit cost. The minimum counts the turns in one repeating block. A single quarter-turn construction attains both minima.

The [integer](controller/result/certificate.txt) and [fitted](fitted/result/backup-162.txt) 162-turn certificates, [8,192-turn certificate](algebra/result/certificate.txt) and [original 15,600-turn certificate](certificate.txt) each specify a block by the deterministic substitutions in Sections 3–5. Use one certificate throughout. Each substitution fills a tile while preserving the **product in the full cube group**. That product determines how successive repetitions move between representatives of the same coset.

## 1. Counting gives the lower bound

Write products in execution order, multiplying positions on the right. Let $G$ be the cube group, of order $43{,}252{,}003{,}274{,}489{,}856{,}000$. For a block of length $\ell$ and product $g$, write $p_i$ for its length-$i$ prefix, with $p_0=1$. Every prefix of the repetition has the form

$$
g^j p_i,\qquad 0\le i\le\ell-1,\qquad j\ge0.
$$

Starting from $x$ requires a prefix equal to $x^{-1}$. Each offset supplies at most $\operatorname{ord}(g)$ distinct prefixes, so $\ell\operatorname{ord}(g)\ge |G|$. This holds for every legal move set, including QTM and HTM.

For $n$ pieces with orientation modulus $m$, start at size zero with the triple (parity, residue, order) equal to $(0,0,1)$. For each $k$ and residue $j$, extend a triple at size $n-k$ by a $k$-cycle of net orientation $j$. Add $k-1$ to parity modulo two, add $j$ to residue modulo $m$, and take the lcm of the old order and $km/\gcd(m,j)$. After $k$ applications each piece returns to its place with orientation shifted by $j$. Every legal cube state has zero total twist, zero total flip and matching corner and edge parities. Keep zero final residue for corners $(8,3)$ and edges $(12,2)$ and combine equal parities by lcm. [Direct enumeration of partitions](verification/bounds.wl) and the [recurrence](independent.py) give a maximum of 1,260. The [seed permutation](replay.log) has six fixed centres and nontrivial cycle lengths $2,2,2,4,7,7,9,15$. Their least common multiple is $1{,}260$, so the seed attains the maximum.

Thus $N=|G|/1260=34{,}326{,}986{,}725{,}785{,}600$ is a lower bound in both metrics. Every quarter turn also has unit cost in HTM.

## 2. A finite starting cycle

Read the selected file in order. The four certificates above contain 81, 81, 4,096 and 7,800 pairs, respectively. The first move of each pair is a signed $U$ or $R$ turn. The second is a signed $D$, $L$, $F$ or $B$ turn. Let $h$ be the product of this word and $H=\langle h\rangle$. Use the labelled graph with vertices $Hx$ and moves $Hx\to Hxs$. These are right cosets, with $H$ on the left. Keep edges of different face labels distinct even if their endpoints coincide. There are $N$ vertices. The seed is closed in this graph, and its lift from the identity ends at $h$.

Define $K=\langle U,R\rangle$ and $A=\langle U,R,D,L\rangle$. Their orbits under right multiplication are **tiles** $HxK$ and **layers** $HxA$. Write $x_i$ for the prefix just before pair $i$. The [Python checker](independent.py) and [Wolfram calculations](verification/README.md) give the following values. The fitted 162-turn witness has the same entries in this table. Its comparison and walk counts appear in [Section 8](#8-the-minimum-in-the-paired-format).

| Fact | 15,600 turns | 8,192 turns | 162 turns (integer score) |
| --- | ---: | ---: | ---: |
| Order of $h$ | 1,260 | 1,260 | 1,260 |
| Stickers moved by $h^{630}$ | 4 | 8 | 8 |
| Distinct tiles $Hx_i K$ | 7,800 | 4,096 | 81 |
| Layers reached out of 80 | 80 | 80 | 80 |
| Fewest and most seed tiles in a layer | 7 and 157 | 2 and 84 | 1 and 2 |
| Size of $K$ | 73,483,200 | 73,483,200 | 73,483,200 |
| Size of $A$ | 21,119,142,223,872,000 | 21,119,142,223,872,000 | 21,119,142,223,872,000 |

**Face squares.** If two vertices among $Hx,Hxs,Hxs^2,Hxs^3$ coincide, then $xs^kx^{-1}\in H$ for some $k\in\{1,2,3\}$. Squaring for odd $k$ gives $xs^2x^{-1}\in H$ in every case. This would equal the unique involution $h^{630}$. The former moves twenty stickers and the latter moves four or eight, contradicting conjugacy. Thus every face square has four vertices. Each pair visits two vertices of its own tile and moves to the next, closing at the start. Since every pair starts in a different tile, this is a simple cycle.

**Tile distinctness.** A collision requires $x_v=pk$, with $p=h^jx_i$ and $k\in K$. At every address $a$ fixed by $K$, the preimages agree because $(pk)^{-1}(a)=p^{-1}(k^{-1}(a))=p^{-1}(a)$. Python scans all 9,828,000, 5,160,960 or 102,060 root/exponent combinations respectively. Wolfram groups the roots by the $H$-orbits of the 16 fixed non-centre preimages and intersects the admissible exponents at every address. The methods agree on 38, nine and 16 comparisons respectively with $v>i$ and find zero instances of $p^{-1}x_v\in K$. Exchanging indices negates the exponent.

**Layer coverage.** The 12-address set $E$ in [the checker](independent.py) is invariant under $A$. Its orbit under $G$ has size $2{,}048=[G:A]$, so its stabiliser is $A$. The preimage of $E$ under $x$ identifies $xA$. Left multiplication by powers of $h$ permutes those preimages. The 2,048 sets split into eight orbits of size four and 72 of size 28. Each seed reaches all 80.

## 3. A product-preserving cycle in any tile

**Tile lemma.** In any tile, fix a signed $U$- or $R$-edge $v\to vs$. There is a Hamiltonian cycle of identity product containing the edge in one direction. Cutting it gives a spanning path from $v$ to $vs$ of product $s$.

**Proof.** Corner parity is well defined at $Hx$ because the seed has even length. The stabiliser $S=x^{-1}Hx\cap K$ lies in the even subgroup $K^+$ by conjugation invariance of parity. Two vertices of the same parity differ by an even element of $K$. Each parity class is therefore one $K^+$-orbit of size $|K^+|/|S|$. The [group calculations](verification/groups.wl) give

$$
|K^+|=36,741,600,\qquad [K^+,K^+]=K^+.
$$

For each sign $u$ of $U$ and $r$ of $R$, both $\langle ur,U^2\rangle$ and $\langle ur,R^2\rangle$ lie in $K^+$ and have its full order. Conjugates of the commutator of $UR$ and $R^2$ already generate a group of order 36,741,600. Since these lie in the derived subgroup, this proves perfectness.

**Cycle cover.** From each even vertex take $u$, and from each odd vertex take $r$. Each target has a unique predecessor. For a protected $U$-edge take $u=s$ at an even start and $u=s^{-1}$ at an odd start, in which case $vs$ points back to $v$. For an $R$-edge take $r=s$ at an odd start and $r=s^{-1}$ at an even start. Each cycle's even vertices are an orbit under $ur$. Each face square of either type has two opposite selected edges.

**Switches.** If protecting a $U$-edge, switch only on $R$-squares, and conversely. On a square of the switching face replace the two selected edges by the other pair. In the directed cover this swaps the two destinations and merges two cycles when the edges lie on separate cycles. Contract the initial cycles. Two even positions related by the square of the switching turn lie on the same cycle or on two cycles joined by such a switch. The contracted graph is connected because $ur$ and that squared turn generate $K^+$, which acts transitively on the tile's even positions. Use one switch per edge of a spanning tree. Different squares of that face are disjoint. Each tree edge merges two still-separate components. The result is a single cycle. On every square of either face there are still two opposite selected edges.

**Product proof.** Choose a representative $t_v$ of each vertex $v$ in the tile. For a path with label product $b$ from $v$ to $w$ define its displacement $d$ modulo 1,260 by

$$
t_v b=h^d t_w.
$$

This is unique, adds along paths and changes sign on reversal. For any $k\in K^+$ define

$$
V(k)=\sum_{v\ \mathrm{even}} d(v,k).
$$

Here $d(v,k)$ uses $w=vk$. Since $k$ permutes the even vertices, composition gives $V(kk')=\sum_{v\ \mathrm{even}}(d(v,k)+d(vk,k'))=V(k)+V(k')$. Thus $V$ is a homomorphism into an abelian group. Every commutator has zero image and $K^+$ equals its commutator subgroup, so $V$ vanishes identically. In particular $V(ur)=0$. This is exactly the sum of all directed edge displacements in the initial cycle cover, grouping each even-to-odd step with the following odd-to-even step.

![Switching the two selected edges merges the cycles while preserving the outside paths.](docs/switch.svg)

**Switch invariance.** Label the square in cyclic order $A,B,C,D$ with signed turn $s$. Switching $A\to B,C\to D$ to $A\to D,C\to B$ changes the displacement sum by zero. Reversing the new edges gives

$$
(d_{AB}+d_{CD})-(d_{AD}+d_{CB})
=d_{AB}+d_{BC}+d_{CD}+d_{DA}
=d(A,s^4)\equiv0\pmod{1260}.
$$

Thus the final cycle has displacement zero. Its product $b$ satisfies $t_v b=t_v$, so $b=1$.

**Cutting the cycle.** If the protected edge is directed from $v$ to $vs$, the rest has product $s^{-1}$. Reverse that path to obtain product $s$. If it runs from $vs$ to $v$, the remainder $P$ already runs from $v$ to $vs$ and $s^{-1}\operatorname{prod}(P)=1$. In both cases the path spans the tile and has product $s$.

## 4. Expand the seed, then include all remaining tiles

Replace the first turn of each seed pair by the complementary path of Section 3. The seed tiles are disjoint. Their paths plus the original inter-tile moves form one simple cycle with product $h$ when started at the original boundary. All seed tiles are now filled.

In each layer form a directed graph on tiles by allowing only forward $D$ and forward $L$ as connectors, at any vertex of a tile. Within a tile one can use all of $K$. This directed graph is strongly connected because $K$, $D$ and $L$ generate $A$, and the inverses of $D$ and $L$ can each be effected by three positive turns. Take a directed spanning forest growing outward from all already filled tiles in that layer. Such roots exist by Section 2. A multi-source breadth-first traversal suffices.

For a forward $D$ connection take a selected edge $v\to vu$ with $u\in\{U,U^{-1}\}$ on the witnessing square. Commutation sends all four vertices under $D$ to the same child tile. Replace the edge by $D$, the child's spanning path from $vD$ to $vDu=vuD$, and $D^{-1}$. Its product is $DuD^{-1}=u$. For forward $L$ use an $R$-square and $LrL^{-1}=r$ for either sign $r$. Each insertion visits exactly the fresh child's vertices and preserves the parent traversal.

**Why an edge is always available.** A root or attached tile has lost just one protected internal edge upon admission, leaving at least one selected edge per face square. Reversing a path preserves its undirected edges. On any one $U$-square every positive $D$ connector leads to the same tile. A forest never adds the same child twice. Thus that square is asked for at most one outgoing edge. The identical argument applies to $R$-squares and positive $L$. Cuts of one face do not remove edges of the other face. This argument is why only forward connectors are used.

After all attachments, one cycle visits all $N$ vertices and retains product $h$ at the seed boundary. Its prefixes of lengths zero through $N-1$ give one representative per right coset of $H$. If $h^j p_i=h^k p_t$, equality of cosets forces $i=t$, then cancellation forces $j\equiv k\pmod{1260}$. Thus 1,260 copies visit every group element exactly once before returning, including the inverse of every scramble. The $N$ quarter turns per block attain the lower bound in QTM and HTM.

## 5. Deterministic expansion prescription

Keep the seed order and starting boundary. Represent a vertex by the lexicographically least 54-image permutation in its $H$-coset, using the address order in [independent.py](independent.py). Order tiles and cycles by their least vertex, squares by sorted vertices and edges by sorted endpoints. Use move order $U,U^{-1},R,R^{-1},D,L,F,B$ and choose the positive sign whenever free.

Inside a tile start at the least contracted cycle. At each breadth-first level, process cycles in order of least vertex. Give each child the least eligible parent in the previous level. Retain the least witnessing square per pair of cycles. Apply switches in tree order and orient the path as in Section 3.

Between tiles, process each breadth-first level in tile order, starting with all seed tiles. Choose the first eligible parent per child. If both $D$ and $L$ connect that parent to the child, choose $D$ first, then the least square for the chosen connector. Select its least available edge in the current cycle direction. Insert children in breadth-first order, breaking ties for a given parent by child order. The certificate and these rules determine one fixed block for every scramble.

## 6. Computation and provenance

P. C. O’Brien (Eden Eldith) posed the problem, applied Algebra Chess to six reduced 3×3 boards and directed the batching of individual moves and the replay of all seed tiles. The [research record](docs/research-excerpts.md) traces the construction from the [initial bounds](initial-bounds/README.md) to this exact result. The [paper](paper/main.pdf) documents the AI contributions and commit history.

For the original seed [the sequential search](construction/seed.cpp) used permutation tables. Afterwards the 18 turn operators gave 280,800 successors over the seed prefixes and the board masks checked support. On the first tile, Boolean predecessor propagation joins 349,920 cycles with 349,919 switches. [Wolfram](verification/README.md) reconstructs the seed product, tile partition and layer coverage. The [226 distinct C++ walks](extra-checks/walks.csv) span all 7,800 seed cases and return to the starting group element. Sections 3 and 4 prove the substitution for arbitrary tiles and assemble the full cycle.

[Bruce Norskog’s Hamiltonian circuit](https://bruce.cubing.net/ham333/rubikhamiltonexplanation.html) supplies the two-face cycle and nested-subgroup approach in the full group. Raziman T V’s [repeating-word counting argument](https://puzzling.stackexchange.com/questions/11797/solving-rubiks-cube-with-one-algorithm/11800#11800) gives the lower bound.

## 7. Generating a seed with Algebra Chess

In O’Brien’s [Blunderbust](https://doi.org/10.5281/zenodo.25642532) representation, each face is a reduced chessboard. Face $f$ has generating function $x^{9f}(1+x+x^2)(1+x^3+x^6)$. The [30 December construction](algebra/README.md) encodes the sticker at each address in six binary digits. Each digit plane is an integer obtained by evaluating its square polynomial at two. On the front board a rook probe at $(2,-1)$ selects $(c-2)(r+1)=0$, the right column. During $R$ the contribution of that column to each plane is the value masked by $2^{20}+2^{23}+2^{26}$ and shifted right 18 bits. Combine all such disjoint terms to obtain each successor.

The [search](algebra/discover.py) samples 64 prefixes using distances to target bits, then enumerates 43,936 four-turn endings. Of these, 116 attain order 1,260 and satisfy the face-square condition, 97 also cover all layers, and 44 also have distinct starting tiles. Pull success back by $w_p=1-\prod_c(1-w_c)$ and lengths by $L_p=\bigvee_c (L_c\ll 1)$. Among eligible children prefer the largest number of successful completions, taking the first tie. This selects lane 16 and the ending $R\,D\,U\,D$. The [record](algebra/result/record.json) and [independent calculation](algebra/crosscheck.py) agree on the full success set.

The [selected word](algebra/result/certificate.txt) has its own product $h$ and hence its own subgroup $H$. The second column of results in Section 2 and the [five Wolfram evaluations](algebra/result/wolfram.txt) establish the seed conditions. All [161 distinct local walks](algebra/result/walks.csv) passed. Sections 3–5 depend only on those seed conditions and the group facts, so this construction also gives a block of $34{,}326{,}986{,}725{,}785{,}600$ turns.

## 8. The minimum in the paired format

**Theorem.** Under the conditions of Section 2, a seed requires at least 81 pairs. The [Blunderbust controller](controller/README.md) attains that minimum in 162 quarter turns.

**Proof.** Each pair is even on corners and on edges. Retain the partitions in Section 1 with even parity, zero orientation residue and combined order 1,260. The [Python enumeration](controller/limit.py) and [Wolfram calculation](controller/minimum.wl) leave only corner order 45, edge order 28 and edge cycle lengths 7, 2, 2, 1.

A preimage of $E$ chooses one sticker from each edge. Relative to $E$ this gives an even vector of twelve bits. All $2^{11}$ vectors occur by the orbit count. On the five positions outside the seven-cycle, $h^4$ is the identity. On the seven-cycle it acts by a single seven-cycle with net flip zero. Choosing one bit fixes the other six for an invariant vector. Even parity therefore gives $2^{5+1-1}=32$ vectors fixed by $h^4$. For the edge order to have a factor of four, at least one transposition must have odd net flip. Squaring its action complements both bits, so every assignment to this pair has period four. The period of the entire vector is divisible by four and divides 28. It is four for the 32 vectors fixed by $h^4$ and 28 for the remaining 2,016. Thus every eligible product has exactly $32/4+(2048-32)/28=80$ layers.

If all connectors used only $F$ and $B$ with either sign, every turn would fix address 30, the down sticker of the down-left edge. All marked preimages of $E$ and all their $H$-translates would contain that sticker. Flipping this edge and one other gives an even vector missing from the marked layers. Thus at least one connector uses $D$ or $L$. The whole pair lies in $A$, so two consecutive roots share a layer, also if the pair is last. At least 81 starts are required.

In the [integer-score 162-turn word](controller/result/certificate.txt), the first 80 roots represent 80 distinct layers. The final pair $U^{-1}D$ starts in the initial layer on a different tile and closes at $H$. The [sticker checker](controller/result/sticker.log) and [Wolfram](controller/result/wolfram.txt) verify all hypotheses, proving attainability. The [22 local walks](controller/result/walks.csv) cover the 81 tiles. Sections 3–5 then give the same minimum repeating-block length $N$. The 162-turn minimum applies specifically to the paired seed format.

### A second minimum witness

The [fitted search](fitted/README.md) gives a [different 81-pair word](fitted/result/backup-162.txt). Its product has order 1,260 and its involution moves eight stickers. The [sticker checker](fitted/result/backup-162/sticker.log) and [Wolfram](fitted/result/wolfram.txt) reach 43 exact comparisons with zero collisions and 80 layers. The first tile has stabiliser order three. The [36 walk inputs](fitted/result/backup-162/tiles.csv) account for all 81 starting tiles. Thus the same substitutions apply to this word. The two seeds share the minimum length even though their tile partitions differ.
