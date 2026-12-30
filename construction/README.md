# Original seed search and first-tile construction

The 25 December search used C++ and a permutation table. No Blunderbust module selected its moves. Two square-mask functions were copied into [bb_masks.py](bb_masks.py) for separate checks. The first-tile computation adapts the Boolean predecessor method. The [30 December search](../algebra/README.md) uses Blunderbust directly to generate turns and choose a new seed.

[Project](../README.md) · [Worked turn](../docs/guide.md#six-chessboards-one-move) · [Reproduction guide](../docs/reproduce.md)

The [certificate](../certificate.txt) specifies 7,800 pairs. Each first move is a signed U or R turn within a tile. Each second move leads to the next seed tile. The [expansion rule](../Proof.md#5-deterministic-expansion-prescription) fixes the much longer paths that replace individual turns.

## Regenerate the seed

Run `sh reproduce.sh original` from the repository root with the [Python dependencies](../requirements.txt) and a C++17 compiler (`g++`). The script writes the twelve signed quarter turns into a temporary directory, compiles [seed.cpp](seed.cpp) and compares every generated turn with the certificate. It prints the zero-based trial number **1046** and a match message. The temporary files are removed on exit.

The search uses the Mersenne Twister seed 43991. It screens candidate words for product order 1,260. The separate [checker](../independent.py) tests tile distinctness and layer coverage for the selected word. The [counting argument](../Proof.md#1-counting-gives-the-lower-bound) supplies the minimum over all possible words.

## Trace the calculation

| Step | Source | What to inspect |
| --- | --- | --- |
| Address the cube | [cube.py](cube.py) | A sticker has a position and an outward normal. A turn rotates both on the selected face layer. |
| Mark moved squares | [bb_masks.py](bb_masks.py) | Bit `i` flags address `i`. Each turn changes 20 of the 54 addresses. These functions come from [Blunderbust](../LICENSE-Blunderbust). |
| Compute successors | [tensors.py](tensors.py) | `T[m,j]` gives the source of destination `j`. The tensor scan evaluates 18 moves at 15,600 prefixes, giving 280,800 possible next states. |
| Merge cycles | [first_tile.py](first_tile.py) | Protect the initial `R` by switching on U squares. Boolean predecessor propagation joins 349,920 cycles using 349,919 switches. Compressed replay visits all 73,483,200 vertices. |

Run `python -m construction.tensors` or `python -m construction.first_tile` from the repository root. The shortcut `sh check.sh` runs both with the independent checker in between. Compare the output with [replay.log](../replay.log).

## Why the checks agree

The move table reads backwards from each destination. The printed permutation lists where each source sticker goes, so it is the inverse of the lookup table. For example `T[R,2] = 20` means that sticker 20 moves to address 2. The [Wolfram comparison](../verification/README.md) uses the forward convention too.
