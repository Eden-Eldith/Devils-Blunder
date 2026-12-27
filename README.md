# Algebra Chess • minimum repeating cube word

Read **Proof.md** for the argument and the deterministic expansion. **certificate.txt** is the 15,600-turn seed, not the final word. Its SHA-256 is eb36952205413d39c7ec301dd0a8da8f12bd6b2239e266b1f380fe1dc62533e1.

## Verify

Use Python 3.10+ with NumPy and SymPy. Run without -O so assertions are active. Tested with NumPy 2.3.5 and SymPy 1.14.0. From this folder run:

    python tensors.py
    python independent.py
    python first_tile.py

The equivalent shell command is `sh check.sh`. The most important check is independent.py, which takes only the seed as data. It uses a second implementation of the turns. A passing run validates the finite inputs to the proof, not every statement of the proof. See replay.log for recorded results.

- cube.py and tensors.py construct 18 move tensors on six face boards, execute a parallel prefix scan, and evaluate every legal turn on each seed prefix. The two original mask functions are from Blunderbust under LICENSE-Blunderbust.
- independent.py computes the order bound and group facts. It performs 9,828,000 root/exponent comparisons against a sorted array of signatures, then exact subgroup checks for the remaining candidates. All 80 layers and 7,800 distinct tiles are required.
- first_tile.py tests the expanded root tile by Boolean predecessor propagation and compressed permutation replay. Its first face R is protected. The variables U and R are swapped locally so the general code can switch on the second generator. It tests the cycle before the protected edge is cut.
- seed.cpp is the auxiliary deterministic C++17 trial generator. Its screen is sequential, using a table of individual permutation actions. The Python tensor evaluation and the certificate checks are separate. To reproduce trial 1046 (zero-based) run `sh reproduce.sh` with g++ available. This writes moves, seed and found.bin locally. None of the checks require this step.

The random trial family is sufficient for a witness, not a restriction of the lower bound. No exhaustive tensor of every expanded position was allocated. The expansion uses exact local substitutions proved for all tiles, including those with nontrivial stabilizers.

Blunderbust's original files were not changed. This directory is a separate experiment.

## Verification results

The [certificate checks](replay.log) found that the seed product has order 1,260 and that the seed reaches all 80 layers. Its 7,800 entries occupy distinct tiles. Of 9,828,000 root/exponent pairs, 38 required exact off-diagonal subgroup tests. None produced a collision. Dividing the group order by 1,260 gives **34,326,986,725,785,600**.

### All 7,800 seed tiles

**226 of 226 distinct walker inputs passed.** The [tile map](extra-checks/tiles.csv) assigns each zero-based seed index to exactly one case. The [walk results](extra-checks/walks.csv) record the cycles, switches and vertex counts for every case.

| Stabiliser order | Seed tiles | Distinct inputs | Vertices walked |
| ---: | ---: | ---: | ---: |
| 1 | 4,902 | 4 | 293,932,800 |
| 3 | 2,754 | 80 | 1,959,552,000 |
| 5 | 144 | 142 | 2,086,922,880 |
| **Total** | **7,800** | **226** | **4,340,407,680** |

Each walk began with the specified seed turn, visited every quotient vertex exactly once and returned to the exact starting cube element. Counting each case once per assigned seed tile gives **429,788,540,160 represented vertices**. The run physically traversed 4,340,407,680 vertices. This verifies the local cycles of the seed tiles before cutting their protected edges. [Proof.md](Proof.md) gives the argument for the other tiles and the layer connections.

Run `sh extra-checks/batch.sh` from the repository root with Python 3.10+, NumPy, g++ with OpenMP, mktemp and cmp. The script regenerates both CSVs in a temporary directory and compares them byte for byte with the recorded files. It uses four workers by default. Set `OMP_NUM_THREADS=1` for a serial run. The largest case needs about 600 MiB for its cycle and bit arrays. Allow about 180 MiB of temporary disk space for all inputs.

#### How the batch works

1. [batch.py](extra-checks/batch.py) runs the cubie checks. For each root x, it finds the least positive j with x⁻¹hʲx in K. These exponents form a subgroup modulo 1,260, so testing divisors in ascending order suffices. The generator s = x⁻¹hʲx has order 1,260/j.
2. Only s and the signed first turn vary between local walker inputs. Equal pairs generate identical tables. The generator compares the full binary inputs of the distinct pairs and checks that they are all different. The turn codes in the results are 0 = U, 1 = U′, 2 = R and 3 = R′.
3. [batch_walk.cpp](extra-checks/batch_walk.cpp) schedules independent cases across OpenMP workers. Every observed s acts trivially on edges. The walker checks this and indexes corner orbits by their least member, preserving the scalar switch order. It tracks the unreduced corner and edge coordinates throughout the walk.
4. [verify_batch.py](extra-checks/verify_batch.py) checks the partition, signed turns, expected tile sizes, switch counts and results. All five original scalar walks agree in vertex, cycle, switch and traversal counts.

### Original five scalar walks

The [cubie checker and tile walks](extra-checks/replay.log) found 2,898 seed tiles with nontrivial self-symmetry. The walker replayed five complete tile cycles before cutting the protected edge. Each walk visited every quotient vertex exactly once and returned to the starting cube element.

| Seed tile (zero-based) | First turn | Symmetry order | Vertices visited |
| ---: | :---: | ---: | ---: |
| 0 | R | 1 | 73,483,200 |
| 97 | R | 5 | 14,696,640 |
| 8 | U' | 5 | 14,696,640 |
| 11 | R' | 3 | 24,494,400 |
| 1 | U | 3 | 24,494,400 |
| **Total** | | | **151,865,280** |

The walker exits with status 1 if it detects a repeat, misses vertices or fails to return to the exact starting element. [Proof.md](Proof.md) gives the general argument for all tiles.

## Research history and additional checks

- [Earlier construction](earlier/README.md) preserves the initial interval bounds and batch experiments. Run `sh earlier/check.sh` to replay them. Its modules and input data are separate from the later construction.
- [Later derivation](Proof.md) gives the proposed exact result for both metrics. Its finite checks do not constitute an independent review of the proof.
- [Additional checks](extra-checks/) use a cubie representation and replay five tile cases. From the repository root, run `sh extra-checks/run.sh certificate.txt` with Python 3, NumPy, GNU grep and g++ available. Run this in a clean checkout because the script removes temporary files matching `extra-checks/t*.bin` and `extra-checks/walk`.
