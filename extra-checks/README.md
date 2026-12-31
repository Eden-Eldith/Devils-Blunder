# Replay the seed tiles

[Project](../README.md) · [Reproduction guide](../docs/reproduce.md) · [Tile lemma](../Proof.md#3-a-product-preserving-cycle-in-any-tile)

For the **integer-score 162-turn seed**, run `sh extra-checks/batch.sh controller`. The [22 walks](../controller/result/walks.csv) cover [81 tiles](../controller/result/tiles.csv). The [scalar replay](../controller/result/replay.log) checks the first tile and the four signed turns at stabiliser order three. There are no order-five tiles in this seed.

For the **fitted 162-turn seed**, run `sh extra-checks/batch.sh backup-162`. The [36 walks](../fitted/result/backup-162/walks.csv) cover 81 tiles. Its [first tile](../fitted/result/backup-162/tiles.csv) has order-three stabiliser. The scalar replay takes the first five different inputs for each new word. The [schedule winners](../fitted/README.md) have batch names `fit-best`, `novelty-best` and `backup-best`. The checker identifies stored reference data by all the turns, since different words of the same length can require different inputs.

For the **8,192-turn seed**, run `sh extra-checks/batch.sh algebra` from the repository root. The same walker regenerated [161 walks](../algebra/result/walks.csv) covering [4,096 tiles](../algebra/result/tiles.csv). There are 4, 80 and 77 distinct inputs of stabiliser orders 1, 3 and 5 respectively. The [scalar replay](../algebra/result/replay.log) checks tiles 0, 3, 4, 16 and 98. The total is 3,385,126,080 visits or 224,094,366,720 counting repeated uses.

The [record index](records.csv) binds every saved result to the full word, both CSVs and the scalar log. The token digest uses ASCII turns joined by a single space, with no final newline. File digests use text with LF line endings. The summary command checks these digests and the partition. The batch command regenerates the inputs and reruns the walks. For a new word, start with `python independent.py path/to/seed.txt`.

The cubie checker proves the paired generator claim in both coordinates at once. Raising the signed product to the order of the even corner group removes its corner action. Its remaining edge permutation and a conjugate by the selected face square generate all 2,520 even edge permutations on the seven moving edges. The corner projection has order 14,580, giving 36,741,600 combinations.

## Original certificate

A **tile** is a region reachable using U and R turns. The local walker uses the tile’s stabiliser generator and its signed first turn. Several tiles can give it exactly the same input. The 7,800 seed tiles give 226 different inputs.

## Read a case

Find seed index `0` in the last column of [tiles.csv](tiles.csv). The case is `0` and the protected turn is `R`. The same row lists 1,256 seed tiles in total. Now look up case `0` in [walks.csv](walks.csv). Its cycle has 73,483,200 vertices. Counting this walk once measures work done. Multiplying by 1,256 counts all vertices it represents.

## Choose a check

Run from the project root with the [Python dependencies](../requirements.txt). The two replay scripts need g++ and use temporary directories.

```sh
# Reconcile the saved tables with the seed and five scalar runs
python extra-checks/verify_batch.py extra-checks certificate.txt

# Recompute the five reference walks
sh extra-checks/run.sh certificate.txt

# Recompute every distinct input, then compare both CSV files
sh extra-checks/batch.sh
```

## All 7,800 seed tiles

**All 226 distinct walker inputs passed.** The [tile map](tiles.csv) assigns each seed index to exactly one case. The [walk results](walks.csv) record every case. The regenerated files matched both originals byte for byte.

| Stabiliser order | Seed tiles | Distinct inputs | Vertices walked |
| ---: | ---: | ---: | ---: |
| 1 | 4,902 | 4 | 293,932,800 |
| 3 | 2,754 | 80 | 1,959,552,000 |
| 5 | 144 | 142 | 2,086,922,880 |
| **Total** | **7,800** | **226** | **4,340,407,680** |

The walker protects each case’s signed first turn and chooses a spanning tree by merging components as it scans squares. Each cycle visited every tile vertex once and returned to the exact starting cube element. Counting by tile multiplicity gives **429,788,540,160 represented vertices**. [Section 5](../Proof.md#5-deterministic-expansion-prescription) specifies the breadth-first choice of tree for the repeating block.

Run `sh extra-checks/batch.sh` from the repository root with Python 3.11 or 3.12, NumPy, g++ with OpenMP, mktemp and cmp. The script regenerates both CSVs in a temporary directory and compares them byte for byte with the recorded files. It uses four workers by default. Set `OMP_NUM_THREADS=1` for a serial run. The largest case needs about 600 MiB for its cycle and bit arrays. Allow about 180 MiB of temporary disk space for all inputs.

## How the batch works

1. [batch.py](batch.py) runs the cubie checks. For each root x, it finds the least positive j with x⁻¹hʲx in K. These exponents form a subgroup modulo 1,260, so testing divisors in ascending order suffices. The generator s = x⁻¹hʲx has order 1,260/j.
2. Only s and the signed first turn vary between local walker inputs. Equal pairs generate identical tables. The generator compares the full binary inputs of the distinct pairs and checks that they are all different. The turn codes in the results are 0 = U, 1 = U′, 2 = R and 3 = R′.
3. [batch_walk.cpp](batch_walk.cpp) schedules independent cases across OpenMP workers. Every observed s acts trivially on edges. The walker checks this and indexes corner orbits by their least member, preserving the scalar switch order. It tracks the unreduced corner and edge coordinates throughout the walk.
4. [verify_batch.py](verify_batch.py) checks the partition, signed turns, expected tile sizes, switch counts and results. All five original scalar walks agree in vertex, cycle, switch and traversal counts.

## Original five scalar walks

Claude’s [cubie implementation](cubie_check.py) represents pieces and orientations. It found 2,898 seed tiles with nontrivial stabilisers. All [five scalar replays](replay.log) returned to the starting element after one visit per quotient vertex.

| Seed tile (zero-based) | First turn | Symmetry order | Vertices visited |
| ---: | :---: | ---: | ---: |
| 0 | R | 1 | 73,483,200 |
| 97 | R | 5 | 14,696,640 |
| 8 | U' | 5 | 14,696,640 |
| 11 | R' | 3 | 24,494,400 |
| 1 | U | 3 | 24,494,400 |
| **Total** | | | **151,865,280** |

The program checks the visit count, uniqueness of each vertex and equality of the initial and final group elements.



[Return to the construction](../docs/guide.md#why-preserve-the-exact-product) · [Wolfram case comparison](../verification/README.md#5-direct-replay-of-the-seed-tiles)
