# A shortest repeating word for the 3×3×3 cube

P.C. O'Brien (Eden Eldith) · Revised preprint · 29 December 2026

Theorem 1 gives a minimum of 34,326,986,725,785,600 turns per block in both QTM and HTM. Lemma 1 proves the product-preserving substitution used to reach the bound. Section 6 gives the [Wolfram results](../verification/README.md), local walk counts and [file comparisons](../docs/provenance.md) for the 25 December delivery and 26 December Git import. Table 3 links the recorded commits.

[Read the paper](main.pdf) · [Edit the manuscript](main.tex) · [Bibliography](references.bib)

## Rebuild

From this folder, run `sh build.sh` with a full TeX Live installation and Python with PyMuPDF 1.23.6 or later. The script runs pdfLaTeX, BibTeX and two more pdfLaTeX passes to produce main.pdf. The last step generates verify-links.html, an initially unticked checklist. Each click opens one link. Tick it after checking the destination, then open the next unchecked link. To rebuild just the PDF, run the following.

```sh
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

The layout is in paper-style.tex. All typesetting assets are local. The author's crest is embedded as a 300 dpi PDF. The editable switch diagram is figures/switch.svg. To rebuild its PDF, run `inkscape figures/switch.svg --export-filename=figures/switch.pdf`.

## Research records

The LaTeX source and local figures build offline. The [repository](https://github.com/Eden-Eldith/Devils-Blunder) includes the seed, Wolfram programs, Python and C++ checks and the two replay tables. From its root run

```sh
python -m pip install -r requirements.txt
wolframscript -file verification/verify.wls
python verification/compare.py
sh check.sh
python extra-checks/verify_batch.py extra-checks certificate.txt
sh extra-checks/batch.sh
```

The independent checker reads certificate.txt and prints the group orders, coverage and collision checks for Table 1. The shell check adds the tensor scan and first-tile replay. The CSV verifier checks the recorded partition against the seed and the five scalar walks. The batch script needs g++ with OpenMP and regenerates the two CSVs underlying Table 2, checking both byte for byte.

[LICENSE-Blunderbust](../LICENSE-Blunderbust) reproduces the source licence for the board masks. The manuscript and crest paths in its appended note belong to the original Blunderbust project.
