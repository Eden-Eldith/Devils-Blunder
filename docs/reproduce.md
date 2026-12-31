# Reproduce the construction

[Project](../README.md) · [Walkthrough](guide.md) · [Proof](../Proof.md) · [Paper](../paper/main.pdf)

For a single command that checks the complete release, see [Release checks](release.md). All commands start at the repository root. Each check can be run separately. Use Python 3.11 or 3.12 with assertions enabled. The shell scripts use a POSIX shell and expect `python` and `python3` to have the [pinned packages](../requirements.txt).

## Reproduce the 162-turn construction

```sh
python -m pip install -r controller/requirements.txt
sh reproduce.sh
```

The [controller](../controller/README.md) uses a 1 GiB join table, g++ with OpenMP and an x86-64 CPU with SSE4.1. The source-only run regenerates the word and option scores. For the seed check alone use `python independent.py controller/result/certificate.txt` with the base requirements. Run `sh extra-checks/batch.sh controller` to regenerate all 22 walks and `python verification/compare.py --controller` for the six evaluator inputs and two output digests.

## Reproduce the fitted search

Use the same controller requirements. Start with `sh fitted/reproduce.sh verify` for checks of all four additional words. Rebuild the 162-turn word and controls with `sh fitted/reproduce.sh paired`, all 192 schedule runs with `sh fitted/reproduce.sh study` and the two further 16-target comparisons with `sh fitted/reproduce.sh targets`. [Inputs, results and memory requirements](../fitted/README.md).

Each word has its own walk partition. Run `sh extra-checks/batch.sh backup-162` for the 36 cases of the fitted minimum seed. Other identifiers are `fit-best`, `novelty-best` and `backup-best`.

## Reproduce the 8,192-turn search

```sh
python -m pip install -r requirements.txt
sh reproduce.sh algebra
```

The [command](../algebra/reproduce.sh) generates the [8,192-turn seed](../algebra/result/certificate.txt) from an empty working directory containing only four source files. It compares every turn and the full search record, runs the sticker and first-tile checks, reconciles the stored walks and Wolfram hashes, tests both disabled operations and the count-only selector and cross-checks all 43,936 endings. Expect the final counts `43936 116 116 97 44`.

| Separate task | Command |
| --- | --- |
| Keep a new copy of the search outputs | `python algebra/discover.py new-run` |
| Check just the new seed | `python independent.py algebra/result/certificate.txt` |
| Rerun the five cubie walks | `sh extra-checks/run.sh algebra/result/certificate.txt` |
| Recompute all 161 walk inputs and outputs | `sh extra-checks/batch.sh algebra` |
| Check the second set of Wolfram hashes | `python verification/compare.py --algebra-seed` |

[Read the discovery algorithm and controls](../algebra/README.md). The next four sections reproduce the **25 December construction** and its subsequent checks.

## 1. Check the original certificate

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
| `sh reproduce.sh original` | g++ with C++17 | Trial 1,046 reproduces every turn of the seed. |
| `sh check.sh` | Shell | All seven seed checks, the 8,192- and 15,600-turn first tiles and the original scan of 280,800 successors. |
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
