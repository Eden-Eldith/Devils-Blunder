# Building the 162-turn certificate

[Project](../README.md) · [All 81 pairs](result/certificate.txt) · [Minimum proof](../Proof.md#8-the-minimum-in-the-paired-format) · [Paper](../paper/main.pdf) · [Solver decisions](result/decisions.csv) · [Every option scored](result/options.csv)

The first 80 pairs return to the initial layer after reaching all 80 layers. The final pair `U' D` closes the word at the initial coset. Its starting tile is different from the first. The seed expands by the original construction to a block of 34,326,986,725,785,600 turns.

## Run from the repository root

```sh
python -m pip install -r controller/requirements.txt
sh reproduce.sh
```

Tested on Linux x86-64 with Python 3.12, g++ with C++17, SSE4.1 and OpenMP. The join table occupies 1 GiB. Four workers run by default. Set `OMP_NUM_THREADS` to change this. The [script](reproduce.sh) stages the search sources in an empty directory. Only after generation does it compare with the recorded files. Running `python independent.py controller/result/certificate.txt` needs only the base Python requirements. The [proof of the seed bound](limit.py) uses the standard library.

## Why 81 pairs?

Edge order 28 forces at least one two-cycle with odd net flip. Each two-step application complements both bits of that pair, giving it period four. A full orientation vector therefore has period four or 28. Exactly 32 even vectors are fixed after four steps. This gives eight layers of size four and 72 of size 28 for every eligible product. The [cycle-type check](limit.py) also enumerates all 2,048 vectors for one representative of each eligible signed edge type. The [proof](../Proof.md#8-the-minimum-in-the-paired-format) explains the unavoidable repeated layer.

## What determines the turns?

P. C. O’Brien supplied the Blunderbust code and specified using the winning function, endgame solver and planning cache together. ChatGPT implemented the cube features, layer targets, meet-in-the-middle search and wiring between the modules.

| Original Blunderbust source | Role before the word is fixed |
| --- | --- |
| [rules.py](blunderbust/rules.py) and [masks.py](blunderbust/masks.py) | Generate the strips, square masks, six binary planes, paired moves and availability masks using O’Brien’s algebra and Bitboard Generating Function. |
| [endgame.py](blunderbust/endgame.py) | The CPU pull loop from `solve_3piece_fast_cpu` computes minimum distances for 1,024 residual masks and solves the 438-node ending tree. Both domains give the opponent one forced identity reply. |
| [applications/plan_filter.py](blunderbust/applications/plan_filter.py) | `DualDomainSequenceCache` supplies the plans at every decision. It intersects the requested length and permitted first symbols with its two bucket masks before scanning. |
| [winning.py](blunderbust/winning.py) | `eval_small_integer_formula` ranks the eligible options with `universal_5int`. The score narrows all 49 decisions that offer alternatives. Three of the five terms distinguish plans on this route. The last 25 pairs are forced. |

These five files participate in generation. The two package initialisers load dependencies. The chess audit, mate algebra, search baselines, pursuit and reliability applications make no move choices here. The [8,192-turn run](../algebra/README.md) used the mate algebra separately. Eleven files in the supplied package are unchanged. In `endgame.py`, the original function and our two cube domains call the same extracted loop. Run `python controller/upstream.py path/to/archive.zip` to undo the extraction in memory and compare all twelve files byte for byte. [MIT licence](../LICENSE-Blunderbust).

## How the route is built

1. [Make the board](../algebra/boards.py). Each pair starts with a signed U or R. Until the closing pair the connector is a signed F or B. These 16 pair operators act on edge orientations with DL fixed. The final connector is D. A bit records which sticker of an edge occupies an address in the set $E$ from the proof.
2. [Choose a target](model.py). Trial 12 sets a signed edge action $g$ with one seven-cycle, two flipped transpositions and one fixed edge. Target its orbits on 2,048 even masks. Its fourth power is a pure rotation of the seven-cycle. The target specifies a partition and allowable endpoints. It leaves all 81 pairs to be chosen. The trial and split were found by experimentation.
3. [Solve local routes](model.py). Pull from the zero residual on the 1,024 masks with DL fixed. Store all distinct shortest initial segments of one to three pairs. Query the cache for the smallest feasible distance to a fresh four-element layer while any remain, then to any fresh layer. Reject paths repeating a layer. Score the candidates and use PCG64 with seed 100012 to break equal minima. Seven two-pair plans and 41 one-pair plans supply the first 110 turns.
4. [Find possible finishes](join.cpp). There are 24 unvisited layers. Search 12 pairs forward and 13 backward from the four possible preimages of $g$ under the final pair. Two paths meet on one layer. Their used layer sets must be complementary apart from the meeting point. Normalise the signed edge state under $g^4$. The 63-bit table keys propose matches. [Python](run.py) tests the exact product against $g^{1+4i}$ and computes the full sticker order. There are 39,196,818 forward endpoints and 366,255,168 backward endpoints. All 21 matches survive the edge comparison. The orders are 84 (10), 252 (4), 420 (4) and 1,260 (3).
5. [Play the endgame](ending.py). Cache the remaining plans of all 21 endings at each prefix. Use order 1,260 as the terminal condition. The solver propagates success to 79 nodes including the three winning leaves. Its winning-child mask and remaining distance restrict the cache queries. Rank the eligible next pairs with the same winning function. The selected edge product $g^9$ generates the target subgroup since $\gcd(9,28)=1$. The sticker checker then verifies the tile condition independently.

### What the winning function sees

Minimise $Q=(151+6m-5c-e+2d+b)/32$. The supplied coefficients stay fixed. The cube adapter maps `mob` to blocked exits among 16 pairs, `chk` to a fresh four-element layer hit, `cen` to the number of distinct open neighbouring layers, `kk` to solver distance and `box` to the remaining four-element layers. Distance targets the next priority layer during the prefix and closure during the ending. The two unused features are zero.

**Which terms affected the result?** The [fixed-position tests](../fitted/evidence.py) remove each term separately and compare the entire set of minimisers. The candidate generator already prioritises four-element layers, so the effect of that rule is separate from the effect of `chk` or `box` in the score.

| Feature | Varies across the 49 decisions with options | Removing it changes the minimum set |
| --- | ---: | ---: |
| Blocked exits `mob` | 49 | 13 |
| Fresh rare layer `chk` | 0 | 0 |
| Open neighbours `cen` | 48 | 16 |
| Distance `kk` | 7 | 2 |
| Remaining rare layers `box` | 0 | 0 |

The two distance decisions start at pairs 1 and 11. The reduced formula `6m − e + 2d` reproduces the same prefix and 21 joins. All five coefficients are evaluated, three distinguish candidates, and the cache screening changes lookup work while preserving the plans. [Run the matched controls and the fitted alternative](../fitted/README.md).

The first run stopped at the first valid join. It produced 162 turns with 34 distinct walk cases. In the final source-only run the endgame chooses the finish. At pair 56 all three contenders have $c=b=0$, $e=2$ and $d=25$.

| First pair of ending | Blocked exits | Q | Result |
| --- | ---: | ---: | --- |
| `U F'` | 12 | 8.46875 | First eligible control |
| `U' F'` | 12 | 8.46875 | Higher cost |
| `U' B'` | 10 | 8.09375 | Selected |

This decision yields a different 162-turn certificate with **22 distinct walk cases**. The score does not count walk cases. The [run record](result/record.json) includes the earlier word’s digest as a control. The [option table](result/options.csv) and [decisions](result/decisions.csv) count pairs from one. Layer numbers and the [case map](result/tiles.csv) start at zero.

## Controls and independent checks

The [controls](controls.py) reconstruct all 162 turns, check the minimum at every decision and check the distance recurrence and all 45,012 plans. The [prefix tests](result/controls.log) keep the target and tie seed fixed. Equal scores change pair 1. A flip-count lower bound in place of the solved distances yields no admissible first plan under the same descent rule. Limiting the horizon to one pair changes pair 3. Emptying the cache stops generation. Linear lookup returns the same prefix. The prefix screen skipped zero buckets. During closure, screening skipped six buckets containing 17 plan entries.

| Check | Reproduce |
| --- | --- |
| [Order, 80 layers, 81 tiles and zero collisions](result/sticker.log) | `python independent.py controller/result/certificate.txt` |
| [Six Wolfram evaluations](result/wolfram.txt) | `python verification/compare.py --controller` compares the inputs, product and partition hashes offline. `python controller/wolfram.py minimum` emits one kernel input. Other choices are `algebra`, `layers`, `distinct`, `partition` and `stabilisers`. |
| [Five scalar walks](result/replay.log) | `sh extra-checks/run.sh controller/result/certificate.txt` |
| [All 22 distinct walks](result/walks.csv) | `sh extra-checks/batch.sh controller` |

The checker examines all 102,060 root/exponent combinations. Wolfram groups 81 roots into 68 signature groups. Both reach 16 exact comparisons and zero collisions. The tile stabilisers have orders one (59 tiles) and three (22 tiles). The 22 walk inputs account for 734,832,000 visits, or 4,874,385,600 vertices weighted by seed-tile multiplicity.
