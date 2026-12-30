# Finding a seed with Blunderbust

[Project](../README.md) · [Proof](../Proof.md) · [Paper, Section 7](../paper/main.pdf) · [New certificate](result/certificate.txt) · [Search record](result/record.json)

**The search starts with a solved cube.** It constructs turns from six reduced chessboards, compares the resulting bitboards and pulls successful continuations back to their starting positions. The selected seed has **8,192 quarter turns**. Substituting it into the proof gives **34,326,986,725,785,600 turns per repeating block**. The minimisation concerns the block length. The seed is a compact specification.

## Reproduce the result

From the repository root with Python 3.11 or 3.12, run

```sh
python -m pip install -r requirements.txt
sh reproduce.sh algebra
```

[The script](reproduce.sh) creates an empty directory and copies exactly four files into it. They are [blunderbust.py](blunderbust.py), [boards.py](boards.py), [targets.py](targets.py) and [discover.py](discover.py). The search reads only the staged sources. After it writes the seed and record, the script compares both byte for byte, runs the sticker checker and first-tile construction, checks the saved walks and Wolfram digests, tests the method dependencies and recomputes the complete set of successful endings using geometry.

To retain a fresh run, `python algebra/discover.py new-run` writes both outputs into a new directory. The recorded run used Python 3.12, NumPy 2.3.5 on CPU and one fixed batch. Each target word is drawn uniformly from zero through $2^{54}-1$ in lane order and then digit order. The search uses integer arithmetic throughout.

## Which code determines the result?

P. C. O’Brien supplied the Algebra Chess representation and Blunderbust implementation. The [source excerpt](blunderbust.py) preserves ten definitions from three of the twelve Python modules, with the [MIT licence](../LICENSE-Blunderbust). [upstream.py](upstream.py) extracts the same definitions including their bodies and docstrings for a comparison of the extracted source. Both the December 25 archive and the later supplied code archive passed this comparison. With either source zip, run `python algebra/upstream.py path/to/archive.zip`.

| Supplied source | Definitions used in discovery | Decision they control |
| --- | --- | --- |
| `rules.py` | `a`, `poly`, `geom` | Read coefficients, select a line on a board and test first-turn availability. |
| `masks.py` | `bitboard_from_squares`, `squares_from_bitboard` | Build and read the state, strip masks, shift masks, layer sets and subgroup projections. |
| `masks.py` | `compose_length_mask`, `bucket_screen` | Propagate successful lengths and check a permitted class. On this fixed-depth tree the screen accepts every live bucket. |
| `mate.py` | `QuantifierAlgebra`, `BooleanAlgebra`, `ProofCountAlgebra` | Supply the interface, existential pull and counts that select the prefix and ending. |

The cube-specific work adds the face orientations, six binary digits per sticker label, the batch sampling rule, the group conditions and witness extraction. The cube has one decision maker, so the pull uses the attacking (existential) branch at every step. The 3×3 board stride is three. Chess piece legality, endgame solvers, search baselines and application examples are outside this calculation.

## Follow one turn

A face numbered $f$ in $U,R,F,D,L,B$ has square polynomial

$$G_f(x)=x^{9f}(1+x+x^2)(1+x^3+x^6).$$

At $x=2$ the unshifted board is 511. For the solved cube, digit $j$ of sticker $n$ is the coefficient of $x^n$ in plane $j$. Six planes distinguish every sticker, even when colours coincide. Each plane is a 54-bit integer and a turn acts on all six.

From the probe $(c,r)=(2,-1)$, the rook condition $(c-2)(r+1)=0$ picks the right column on the front board. Its addresses are $20,23,26$. A clockwise `R` sends them to $2,5,8$. The source polynomial is $x^{20}+x^{23}+x^{26}$, so mask those three bits and shift right by 18. The other strips and face rotation use the same rule. A displacement of zero retains all fixed cells. Since the destination masks are disjoint, bitwise OR combines the terms exactly.

[boards.py](boards.py) gives the six oriented strip rings. Looking straight at each neighbouring face, `t,b,l,r` mean top, bottom, left and right. A minus sign reverses reading order. To compose a shift $d$ on source mask $S$ with a shift $e$ on $T$, intersect $S$ with $T$ shifted by $-d$ and use displacement $d+e$. This generates the half-turn and inverse from the quarter turn. The [explorer](../docs/face-boards.html) displays a chosen plane's polynomial and both packed integers for every step.

## How the search chooses a word

1. **Generate 64 prefixes together.** At each of 8,188 steps form the 18 successor states of each lane. Draw six 54-bit target words per lane with NumPy PCG64 seeded with 54. Sum the population counts of the XORs against these targets. Choose the eligible successor with the smallest distance. Ties use face order $U,R,F,D,L,B$, positive before inverse. Fix the first turn to `R` so the worked example starts on the same face. This gives **9,432,576 successor states**. The sampling rule explores prefixes. Optimality comes from the separate counting bound.
2. **Enumerate two more pairs.** The first turn of a pair is a signed U or R. The second is a signed F, D, L or B. Exclude a connector inverse to the preceding connector, including the last-to-first join. The numbers of nodes at depths 0 to 4 are 64, 256, 1,792, 7,168 and 43,936. The search covers every ending for the sampled prefixes under these rules.
3. **Mark successful leaves.** The six packed words of the product act by substitution. Binary powering requires $h^{1260}=1$ and nonidentity at exponents 630, 420, 252 and 180. The support of $h^{630}$ must differ from the 20 moved stickers of a face half-turn. [targets.py](targets.py) then tests layer coverage and tile separation before a choice is made.
4. **Pull to the root.** A terminal success has length mask 1 and a failure 0. A parent takes the OR of child masks shifted up one bit. Its Boolean value is $1-\prod_c(1-w_c)$. Keep the branch only if the required length and a legal first symbol are present. The sum of child counts gives its number of successful endings. Prefer the largest count at each choice, breaking ties by first occurrence. The live node counts from leaves to roots are **44, 41, 39, 33, 19**. Lane 16 (zero-based) has six successful endings. Its selected ending is `R D U D`.

| Cumulative condition | Endings remaining |
| --- | ---: |
| Permitted endings | 43,936 |
| Exact order 1,260 | 116 |
| Involution support differs from 20 | 116 |
| All 80 layers reached | 97 |
| Distinct starting tiles | 44 |

For coverage, start with the 12-address mask $E$ in [the proof](../Proof.md#2-a-finite-starting-cycle). Generate its 2,048 images by masked turns. The product partitions these into 80 orbits. Mark each root by the original sticker labels occupying $E$. All orbits must be marked.

For separation, group roots by the product orbits of their labels at the 16 non-centre addresses fixed by U and R. Intersect the 1,260-bit sets of matching exponents for each surviving pair. For each remaining exponent the difference must lie in $K$ to give a collision. Generate the edge and corner projections of $K$ by applying U and R to the corresponding planes. Failure in either projection excludes membership. If both projections pass, discard that candidate conservatively. The [separate replay](crosscheck.py) tests exact group membership and finds the same 44 successful leaves, matching every bit of the saved success vector digest.

## What would expose a bypass?

[The dependency tests](test_method.py) and their [recorded results](result/controls.log) show what happens when we disable the rook polynomial, geometry and square-mask operations separately. Each removal stops compilation. Forcing Boolean, length or screening results to zero stops the pipeline. A matched test holds the 44 successful leaves fixed and lets every bucket pass. The same 8,192 turns result. Direct counts of winning descendants alone reproduce the selected lane and all four suffix indices. The screen checks eligibility and the counts decide the ranking. Removing the chosen success changes the selected leaf from 11,354 to 11,375. Giving all surviving branches equal weight changes the selected lane from 16 to 8 and changes the word.

## Check the selected certificate

| Evidence | Recorded result |
| --- | --- |
| [Sticker representation](result/sticker.log) | Order 1,260, 5,160,960 root/exponent pairs, nine exact membership tests, zero collisions. |
| [Cubie representation and scalar checks](result/replay.log) | 2,048 flip patterns, 80 layers, 2–84 roots per layer, five complete reference walks. |
| [Wolfram inputs](../verification/export.py) and [five outputs](result/wolfram.txt) | Same group orders, nine exclusions, layer counts, stabilisers, case-map digest and product digest. |
| [Tile assignment](result/tiles.csv) and [walks](result/walks.csv) | 161 distinct walks, 3,385,126,080 vertices visited, 224,094,366,720 represented with multiplicities. |

The involution moves **eight** stickers here and **four** for the original seed. The face-square argument only needs the support to differ from twenty. The [expansion rules](../Proof.md#5-deterministic-expansion-prescription) use the product of the selected seed throughout.

```sh
python independent.py algebra/result/certificate.txt
sh extra-checks/run.sh algebra/result/certificate.txt
sh extra-checks/batch.sh algebra
python verification/compare.py --algebra-seed
```

The two shell replays require g++ and the batch replay uses OpenMP. The last command compares locally reconstructed input and output hashes. To rerun a Wolfram calculation, use [the evaluation instructions](../verification/README.md).
