# A shortest repeating word for the 3×3×3 cube

P.C. O'Brien (Eden Eldith) · Revised preprint · 28 December 2026

Theorem 1 gives a minimum of 34,326,986,725,785,600 turns per block in both QTM and HTM. Lemma 1 proves the product-preserving substitution used to reach the bound. Section 6.2 distinguishes the chat delivery on 25 December 2026 at 06:14:33 UTC from the private Git import. Table 3 links the GitHub history of the proof, certificate and verification code.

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

The [repository at the recorded merge](https://github.com/Eden-Eldith/Devils-Blunder/tree/18e3e731c4f17380bed82a89efd88641d5c27d93) contains the certificate, code and data for the computations. The standalone paper archive builds offline. Replaying the research requires that repository. From its root, use Python 3.12 and run

```sh
python -m pip install -r requirements.txt
python independent.py
sh check.sh
python extra-checks/verify_batch.py extra-checks certificate.txt
sh extra-checks/batch.sh
```

The independent checker reads certificate.txt and prints the group orders, coverage and collision checks for Table 1. The shell check adds the tensor scan and first-tile replay. The CSV verifier checks the recorded partition against the seed and the five scalar walks. The batch script needs g++ with OpenMP and regenerates the two CSVs underlying Table 2, checking both byte for byte. The original Blunderbust licence remains with the code. No new licence is assigned here.
