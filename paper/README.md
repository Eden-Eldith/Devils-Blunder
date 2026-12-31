# A shortest repeating word for the 3×3×3 cube

[Phillip Charles O'Brien](https://orcid.org/0009-0007-3961-1182) (Eden Eldith) · Revised preprint · 31 December 2026

The minimum is **34,326,986,725,785,600 turns per block** in both the quarter-turn and half-turn metrics. Theorem 1 states the result. Lemma 1 shows how to replace a turn by a path with exactly the same effect. Section 4 uses these paths to build a single cycle.

[Read the PDF](main.pdf) · [Edit the manuscript](main.tex) · [Bibliography](references.bib) · [Illustrated walkthrough](../docs/guide.md)

Sections 8 and 9 give the [162-turn seed](../controller/result/certificate.txt), its minimum proof and [decision trace](../controller/result/decisions.csv). Run `sh reproduce.sh` with the [controller dependencies](../controller/README.md). Section 7 derives the [second certificate](../algebra/result/certificate.txt) using the Bitboard Generating Function. Run `sh reproduce.sh algebra` for the discovery and dependency checks. The original certificate and historical tables appear in Sections 2 and 6.

Section 10 compares the [64 schedules](../fitted/result/results.csv) and the [second 162-turn certificate](../fitted/result/backup-162.txt). [Search code, data and verification](../fitted/README.md) include the 47 scoring decisions and the two experiments on targets 96–111.

The appendix *Checking the printed certificate* gives the six permutations, subgroup checks, fixed addresses and orbit counts for Section 8. Run `python independent.py controller/result/certificate.txt` to repeat that calculation. The [release checks](../docs/release.md) also extract the moves from the rendered PDF and compare them with the certificate.

## Build the PDF

From the repository root, use a TeX distribution with pdfLaTeX, BibTeX, Latin Modern, TikZ and the packages in [paper-style.tex](paper-style.tex). A full TeX Live installation includes them. PyMuPDF generates the link checklist.

```sh
python -m pip install "PyMuPDF>=1.23.6"
sh paper/build.sh
```

The script runs pdfLaTeX, BibTeX and two more pdfLaTeX passes, then reads the PDF to create [verify-links.html](verify-links.html). Open that file locally to check web destinations one at a time. Page numbers in the checklist count the cover as page 1.

The paper folder is self-contained. If you copy it elsewhere, run `sh build.sh` inside the copy. The stylesheet uses biblatex with the BibTeX backend when available. A smaller TeX installation can use the included fallback based on BibTeX’s `abbrv` style and page backlinks. Both use the same bibliography. To build just the paper, run the following commands inside this folder.

```sh
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

## Trace each result

Run the commands below from the repository root after [installing the research dependencies](../docs/reproduce.md).

| In the paper | Source and reproduction |
| --- | --- |
| Figure 1 · First turn | [TikZ board drawing](figures/boards.tex) uses the first `R` of [certificate.txt](../certificate.txt). Compare it with the [six-board diagram](../docs/face-boards.svg) and the move table in [tensors.py](../construction/tensors.py). |
| Figure 2 · Cycle switch | [Editable SVG](figures/switch.svg) and [vector PDF](figures/switch.pdf). The same switch appears in the [walkthrough](../docs/guide.md#how-to-make-one-cycle-from-two). |
| Table 1 · Finite checks | `python independent.py` prints the group sizes, seed order, layer counts and collision tests. [Wolfram results](../verification/results.txt) give the second calculation. |
| Table 2 · Local walks | `sh extra-checks/batch.sh` rebuilds [tiles.csv](../extra-checks/tiles.csv) and [walks.csv](../extra-checks/walks.csv) in a temporary directory and compares both with the recorded files. |
| Table 3 · Dated commits | The [provenance record](../docs/provenance.md) links each revision and gives the [import manifest](../docs/import-manifest.csv). |

For Section 7 the [search record](../algebra/result/record.json), [Wolfram results](../algebra/result/wolfram.txt) and [walk data](../algebra/result/walks.csv) give the counts. The original search remains available with `sh reproduce.sh original`.

To regenerate the switch artwork, run these commands at the root with Inkscape installed. The first command also rebuilds the charts in the walkthrough.

```sh
python docs/figures.py
cp docs/switch.svg paper/figures/switch.svg
inkscape paper/figures/switch.svg --export-filename=paper/figures/switch.pdf
```

The manuscript and its figures are licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/), © 2026 Phillip Charles O'Brien. This excludes the author's personal crest. [Citation metadata](../CITATION.cff).

The [cover crest](figures/crest.pdf) is supplied locally at 300 dpi. [LICENSE-Blunderbust](../LICENSE-Blunderbust) accompanies the reused Blunderbust definitions. Its manuscript and crest note refers to the original Blunderbust project.

[Project overview](../README.md) · [Proof in Markdown](../Proof.md) · [Full reproduction guide](../docs/reproduce.md)
