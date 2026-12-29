# Devils-Blunder

**P. C. O’Brien (Eden Eldith)** · Algebra Chess / Blunderbust · Derivation dated 25 December 2026

**How short can a fixed list of turns be if repeating it must solve every legal 3×3×3 scramble?** The construction gives **34,326,986,725,785,600 turns per block** in both the quarter-turn and half-turn metrics. The cube can pass through solved anywhere in a repetition.

[Paper (PDF)](paper/main.pdf) · [LaTeX source](paper/main.tex) · [Illustrated walkthrough](docs/guide.md) · [Proof and deterministic expansion](Proof.md) · [Seed certificate](certificate.txt) · [Recorded checks](replay.log)

[Wolfram verification](verification/README.md) · [Evaluator results](verification/results.txt) · [Provenance and file hashes](docs/provenance.md) · [Research correspondence](docs/research-excerpts.md) · [JSON](docs/research-excerpts.json)

> “each side is just another chessboard gpt”  
> — [Research correspondence, 25 December 2026](docs/research-excerpts.md)

![Six 3×3 boards before and after the first seed turn, R](docs/face-boards.svg)

Each face is a chessboard reduced to **3×3**. The first seed move, `R`, sends the front column **20, 23, 26** to upper addresses **2, 5, 8**. The numbers follow the stickers. Bright squares change occupants.

[How the tensor computes all 18 outcomes](docs/guide.md#six-chessboards-one-move) · [Download the move explorer and open it locally](docs/face-boards.html)

![From 7,800 seed pairs to one cycle through the quotient](docs/construction.svg)

The [15,600-turn seed](certificate.txt) and [expansion rules](Proof.md) specify one fixed block. Each substitution replaces a turn with a path through an entire tile and preserves the turn’s exact effect on the cube. This gives one representative of each coset. The 1,260 repetitions then visit every cube position exactly once before returning.

## Verification on 29 December 2026

Wolfram Language computed the maximum order of **1,260**, confirmed the subgroup equalities in the tile lemma and found **7,800 distinct seed tiles across 80 layers, with zero collisions**. Its seed product and every assignment of a tile to one of 226 walk cases matched the Python and cubie implementations. The [verification record](verification/README.md) connects these calculations and the symbolic checks to the proof.

## Reproduce the results

Run the Python checker from the repository root with assertions enabled. The versions in [requirements.txt](requirements.txt) support Python 3.11 and 3.12.

```sh
python -m pip install -r requirements.txt
python independent.py
```

Look for 80 layers reached, zero collisions and the final length above. The checker reads only the seed as external data. Its SHA-256 is `eb36952205413d39c7ec301dd0a8da8f12bd6b2239e266b1f380fe1dc62533e1`.

| To reproduce | Command |
| --- | --- |
| Tensor scan, independent check and first tile | `sh check.sh` |
| Recompute in a fresh Wolfram Language kernel | `wolframscript -file verification/verify.wls` |
| Check the five evaluator input hashes, case map and seed product | `python verification/compare.py` |
| Validate the saved CSVs against the seed and scalar log | `python extra-checks/verify_batch.py extra-checks certificate.txt` |
| Regenerate all 226 walks with C++17 and OpenMP | `sh extra-checks/batch.sh` |
| Rebuild five SVG figures from the seed and recorded results | `python docs/figures.py` |

![Seed tile counts, distinct inputs and physical visits grouped by stabiliser order](docs/orders.svg)

### What each program checks

- [cube.py](cube.py) and [tensors.py](tensors.py) construct 18 turn operators on six reduced boards, compute the seed prefixes and evaluate 280,800 successors. O’Brien’s [Blunderbust masks](bb_masks.py) implement the board representation under the [upstream licence](LICENSE-Blunderbust).
- [independent.py](independent.py) builds the turns from disjoint cycles. It computes the order bound and subgroup orders, checks all 9,828,000 root/exponent combinations and tests each surviving pair for exact membership in the two-face subgroup.
- [first_tile.py](first_tile.py) uses Boolean predecessor propagation to merge 349,920 cycles with 349,919 switches. Compressed replay checks all 73,483,200 vertices of this tile. Swapping the local generator roles protects the initial R turn.
- [seed.cpp](seed.cpp) screens alternating words with a sequential permutation table. Run `sh reproduce.sh` with g++ to regenerate trial 1,046 (zero-based) and compare all 15,600 turns with the certificate. This writes `moves`, `seed` and `found.bin` locally.

The counting argument covers every legal repeating word. One construction attaining its bound establishes optimality. The [tile lemma](Proof.md#3-a-product-preserving-cycle-in-any-tile) covers arbitrary stabilisers.

O’Brien proposed using each face as a chessboard, identified the batching issue and directed the batched move evaluation and complete seed-tile replay. The [research record](docs/provenance.md) documents the contributions of ChatGPT, Claude, Grok and Gemini Neon.

## Verification results

The [recorded run](replay.log) and the [Wolfram calculation](verification/results.txt) agree. The fixed-address test leaves 38 exact subgroup comparisons and zero collisions. Dividing the group order by 1,260 gives **34,326,986,725,785,600**.

### All 7,800 seed tiles

**All 226 distinct walker inputs passed.** The [tile map](extra-checks/tiles.csv) assigns each seed index to exactly one case. The [walk results](extra-checks/walks.csv) record every case. The regenerated files matched both originals byte for byte.

| Stabiliser order | Seed tiles | Distinct inputs | Vertices walked |
| ---: | ---: | ---: | ---: |
| 1 | 4,902 | 4 | 293,932,800 |
| 3 | 2,754 | 80 | 1,959,552,000 |
| 5 | 144 | 142 | 2,086,922,880 |
| **Total** | **7,800** | **226** | **4,340,407,680** |

The walker protects each case’s signed first turn and chooses a spanning tree by merging components as it scans squares. Each cycle visited every tile vertex once and returned to the exact starting cube element. Counting by tile multiplicity gives **429,788,540,160 represented vertices**. [Section 5](Proof.md#5-deterministic-expansion-prescription) specifies the breadth-first choice of tree for the repeating block.

Run `sh extra-checks/batch.sh` from the repository root with Python 3.11 or 3.12, NumPy, g++ with OpenMP, mktemp and cmp. The script regenerates both CSVs in a temporary directory and compares them byte for byte with the recorded files. It uses four workers by default. Set `OMP_NUM_THREADS=1` for a serial run. The largest case needs about 600 MiB for its cycle and bit arrays. Allow about 180 MiB of temporary disk space for all inputs.

#### How the batch works

1. [batch.py](extra-checks/batch.py) runs the cubie checks. For each root x, it finds the least positive j with x⁻¹hʲx in K. These exponents form a subgroup modulo 1,260, so testing divisors in ascending order suffices. The generator s = x⁻¹hʲx has order 1,260/j.
2. Only s and the signed first turn vary between local walker inputs. Equal pairs generate identical tables. The generator compares the full binary inputs of the distinct pairs and checks that they are all different. The turn codes in the results are 0 = U, 1 = U′, 2 = R and 3 = R′.
3. [batch_walk.cpp](extra-checks/batch_walk.cpp) schedules independent cases across OpenMP workers. Every observed s acts trivially on edges. The walker checks this and indexes corner orbits by their least member, preserving the scalar switch order. It tracks the unreduced corner and edge coordinates throughout the walk.
4. [verify_batch.py](extra-checks/verify_batch.py) checks the partition, signed turns, expected tile sizes, switch counts and results. All five original scalar walks agree in vertex, cycle, switch and traversal counts.

### Original five scalar walks

Claude’s [cubie implementation](extra-checks/cubie_check.py) represents pieces and orientations. It found 2,898 seed tiles with nontrivial stabilisers. All [five scalar replays](extra-checks/replay.log) returned to the starting element after one visit per quotient vertex.

| Seed tile (zero-based) | First turn | Symmetry order | Vertices visited |
| ---: | :---: | ---: | ---: |
| 0 | R | 1 | 73,483,200 |
| 97 | R | 5 | 14,696,640 |
| 8 | U' | 5 | 14,696,640 |
| 11 | R' | 3 | 24,494,400 |
| 1 | U | 3 | 24,494,400 |
| **Total** | | | **151,865,280** |

The program checks the visit count, uniqueness of each vertex and equality of the initial and final group elements.

## Construction history

- [Initial bounds](initial-bounds/README.md) records the first 80-layer path and derives the intervals for QTM and HTM. Run `sh initial-bounds/check.sh` to replay this construction.
- [Exact construction](Proof.md) reaches the common lower bound by preserving the seed product. The [delivery record and file comparison](docs/provenance.md) connect the 25 December proof with the 26 December Git import.
- [Cubie checks and scalar walks](extra-checks/) run with `sh extra-checks/run.sh certificate.txt`. The script builds the walker and its inputs in a temporary directory.
