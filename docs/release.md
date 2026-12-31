# Checking a release

[Project](../README.md) · [Preprint](../paper/main.pdf) · [Reproduce one result](reproduce.md) · [Provenance](provenance.md)

## Start with the printed word

The preprint prints the 81 pairs in Section 8. The appendix lists all six turn permutations. To check the mathematical certificate alone, use the [base dependencies](../requirements.txt).

```sh
python -m pip install -r requirements.txt
python independent.py controller/result/certificate.txt
```

Look for order 1,260, 80 layers reached, 102,060 root and exponent combinations, 16 exact membership tests and zero collisions. The [other 162-turn seed](../fitted/result/backup-162.txt) gives 43 exact tests and zero collisions.

## Check the whole release

Run from the repository root on Linux x86-64 with Python 3.12, a C++17 compiler named `g++`, OpenMP and SSE4.1. PyMuPDF reads the actual PDF. The script runs the large jobs one at a time. The native join stores at most 1 GiB at once. Allow additional space for Python and the walkers. Three OpenMP workers are the default.

```sh
python -m pip install -r controller/requirements.txt "PyMuPDF>=1.23.6"
sh release-check.sh
```

The [tests](../tests/release.py) extract the byline, ORCID, sticker cycles and 162 turns from the PDF. They check internal destinations, local Markdown links, the explorer's 18 move operators and each seed's walk map. A negative test replaces the first connector `B` with `L` while leaving every protected turn intact. The saved-walk checker must reject it. A small suffix with a known join exercises the one-pass and four-pass implementations, both with and without a search budget. Other tests cover a corrupt result, disabled Python assertions and malformed native input.

The [script](../release-check.sh) checks the seven words with sticker permutations, repeats the tensor and first-tile calculations, validates the fitted experiment and checks the initial bounds. It compares regenerated Wolfram Language inputs and computed digests against the saved evaluations. A [Python comparison](../verification/reconcile.py) recalculates all 20 recorded outputs. The [Wolfram instructions](../verification/README.md) describe live kernel evaluation.

## Regenerate the searches and walks

```sh
sh release-check.sh full
```

This includes the preceding checks. It regenerates the original, bitboard and controller searches, the 192 schedule runs, the nine-policy comparison and the two 16-target comparisons. It then reconstructs the cubie inputs and compares five scalar walks for each word, plus all the batch walks, with their recorded outputs. The scripts use temporary directories. A failed command stops the run.

| Reproduction target | Expected result |
| --- | --- |
| [Integer score](../controller/result/record.json) | 55 prefix pairs, 21 joins, 3 winning continuations, 81 pairs in total |
| [Fitted score with two backups](../fitted/result/paired.csv) | 19 joins and 2 winning continuations on target 12 |
| [Schedule comparison](../fitted/result/results.csv) | 57, 56 and 60 successes in 64 trials for first eligible, fitted and two backups |
| [Reference walks](../extra-checks/records.csv) | 35 scalar walks and 605 batch cases summed across seven words |
| [Expansion](../Proof.md) | 34,326,986,725,785,600 turns in each block for both metrics |

The case counts sum the separate runs. Different seeds can use the same local input. The proof applies the tile lemma to every other tile and joins them by a directed forest.

## Rebuild the presentation

Use `python docs/figures.py` and `python docs/face_boards.py` to regenerate the figures and interactive explorer. Run `sh paper/build.sh` with the [TeX dependencies](../paper/README.md) to rebuild the PDF and link checklist. Run `python tests/release.py` after rebuilding to check the rendered seed.
