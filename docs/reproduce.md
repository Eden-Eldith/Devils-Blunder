# Reproduce the construction

[Project](../README.md) · [Walkthrough](guide.md) · [Proof](../Proof.md) · [Paper](../paper/main.pdf)

All commands start at the repository root. Each check can be run separately. Use Python 3.11 or 3.12 with assertions enabled. The shell scripts use a POSIX shell and expect `python` and `python3` to have the [pinned packages](../requirements.txt).

## 1. Check the certificate

```sh
python -m pip install -r requirements.txt
python independent.py
```

The checker builds each face turn from disjoint sticker cycles. Its only data file is [certificate.txt](../certificate.txt). The file’s SHA-256 is `eb36952205413d39c7ec301dd0a8da8f12bd6b2239e266b1f380fe1dc62533e1`.

| Check | Expected result | Role in the proof |
| --- | --- | --- |
| Maximum order and seed order | Both 1,260 | The seed attains the largest possible number of positions per offset. |
| Even subgroup and derived subgroup | Both 36,741,600 | The transfer in the tile lemma vanishes. |
| Layers | 80 of 80, with 7–157 roots each | Every layer has a starting tile. |
| Distinctness | 9,828,000 root/exponent pairs, 38 exact tests, 0 collisions | Each of the 7,800 pairs starts in a different tile. |
| Final line | `finite certificate checks passed; N = 34326986725785600` | The lower bound and the constructed block length agree. |

[Read the saved output](../replay.log) · [See how the proof uses these values](../Proof.md#2-a-finite-starting-cycle)

## 2. Regenerate the construction

| Command | Additional requirement | Expected result |
| --- | --- | --- |
| `sh reproduce.sh` | g++ with C++17 | Trial 1,046 reproduces every turn of the seed. |
| `sh check.sh` | Shell | 280,800 successors, the certificate checks above and one cycle through 73,483,200 first-tile vertices. |
| `sh initial-bounds/check.sh` | Shell | The [initial construction](../initial-bounds/README.md) gives the intervals from the earlier 80-layer path. |

The [construction notes](../construction/README.md) explain the move table and the first-tile replay. Compare counts and the tensor digest with [replay.log](../replay.log). Elapsed times depend on the machine.

## 3. Compare Wolfram and Python

```sh
python verification/compare.py
```

This offline comparison regenerates the five Wolfram input texts and checks each digest against [results.txt](../verification/results.txt). It also checks the final sticker permutation and the case assigned to every seed tile. Success prints seven labelled hashes.

To recalculate the mathematics in a fresh Wolfram kernel, install Wolfram Language with `wolframscript` and run the following command. The final line is `All Wolfram checks passed.`

```sh
wolframscript -file verification/verify.wls
```

The [Wolfram notes](../verification/README.md) map each calculation to the proof and explain how to reproduce the five separate evaluations.

## 4. Replay the local walks

| Command | What runs |
| --- | --- |
| `python extra-checks/verify_batch.py extra-checks certificate.txt` | Reconcile the recorded CSVs with the certificate and five scalar walks. |
| `sh extra-checks/run.sh certificate.txt` | Run the cubie checker and compile the five reference walks with g++. |
| `sh extra-checks/batch.sh` | Rebuild the 226 distinct walks with C++17 and OpenMP, then compare both CSVs byte for byte. |

The full replay visits **4,340,407,680 vertices** and covers **7,800 seed tiles**. It uses four workers by default. Use `OMP_NUM_THREADS=1 sh extra-checks/batch.sh` to run one worker at a time. See [memory, disk and case accounting](../extra-checks/README.md).

## 5. Rebuild the figures and paper

```sh
python docs/figures.py
python docs/face_boards.py
```

The first command regenerates the construction, switch, layer, connector and walk diagrams. The second rebuilds the six-board illustration and [offline explorer](face-boards.html). The [paper instructions](../paper/README.md) identify each figure source, the inputs to Tables 1–3 and the commands for compiling the PDF and link checklist.
