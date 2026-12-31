# Devil’s Blunder

**How short can one fixed list of turns be if repeating it must solve every scramble of a 3×3×3 cube?**

**34,326,986,725,785,600 turns per block.** The same list attains the minimum in the quarter-turn and half-turn metrics. Start from any legal scramble, repeat the list unchanged and check for solved after every turn, including partway through a copy.

[Phillip Charles O'Brien](https://orcid.org/0009-0007-3961-1182) (Eden Eldith) · [Algebra Chess / Blunderbust](https://doi.org/10.5281/zenodo.25642532) · [Derivation of 25 December 2026](docs/provenance.md)

**Zenodo preprint** · [DOI 10.5281/zenodo.25852323](https://doi.org/10.5281/zenodo.25852323) · [Paper (PDF)](paper/main.pdf) · [Cite this work](CITATION.cff)

[Illustrated walkthrough](docs/guide.md) · [Proof](Proof.md) · [Reproduce the results](docs/reproduce.md) · [Release checks](docs/release.md)

## The shortest seed in this construction

The [integer-score 162-turn certificate](controller/result/certificate.txt) is **81 pairs**. It reaches 80 layers, with exactly one repeated layer. [The proof](Proof.md#8-the-minimum-in-the-paired-format) shows why 80 pairs cannot work in this format. The seed specifies the full block through expansion.

O’Brien’s endgame solver, planning cache and winning function select 55 pairs on six reduced chessboards. A C++ search supplies 21 possible endings. The solver finds three winning continuations and the winning function selects the final route. [See the calculation](controller/README.md) · [Inspect 74 decisions](controller/result/decisions.csv) · [Compare all 628 scored options](controller/result/options.csv)

```sh
python -m pip install -r controller/requirements.txt
python independent.py controller/result/certificate.txt
sh reproduce.sh
```

The independent check needs only the [base requirements](requirements.txt). The search uses Linux x86-64, SSE4.1 and g++ with OpenMP. It starts with source files alone and compares every turn and score after generation.

## What changes when the winning function learns cube distances?

The [fitted function with two Bellman backups](fitted/README.md) generates a [different 162-turn seed](fitted/result/backup-162.txt). It scores 464 plans across 47 decisions before the ending search. Removing both backups rules out the chosen plan at **24 of those positions**. Of 19 exact joins, two win. The endgame solver and cache take the first eligible finish.

The [64-schedule experiment](fitted/result/results.csv) uses a wider set of moves. The fitted score gives the shortest word there, **396 turns**. Two backups give the most successful schedules, **60 of 64**. [Compare the policies, including failed searches](fitted/README.md) · [See every fitted option in the 162-turn search](fitted/result/backup-options.csv)

```sh
sh fitted/reproduce.sh verify
sh fitted/reproduce.sh paired
```

## The two longer certificates

The **[8,192-turn Blunderbust seed](algebra/result/certificate.txt)** comes from a search that starts on the solved cube. O’Brien’s Bitboard Generating Function builds each turn. The search evaluates 18 moves at once, then tests every permitted four-turn ending for 64 prefixes. Of 43,936 endings, 44 satisfy the seed conditions. The Boolean pull and continuation counts choose one.

```sh
python -m pip install -r requirements.txt
sh reproduce.sh algebra
```

This command starts with four source files in a temporary directory, recreates the seed and [search record](algebra/result/record.json), and runs checks that detect a bypass of the method. [Follow the code and the mathematics](algebra/README.md) or [read Section 7 of the paper](paper/main.pdf).

| Construction | Seed turns | Distinct starting tiles | Layers reached | Walk inputs |
| --- | ---: | ---: | ---: | ---: |
| [Integer score](controller/README.md) | 162 | 81 | 80 of 80 | [22](controller/result/walks.csv) |
| [Fit + two backups, target 12](fitted/result/backup-162.txt) | 162 | 81 | 80 of 80 | [36](fitted/result/backup-162/walks.csv) |
| [Fit, schedule 33](fitted/result/fit-best.txt) | 396 | 198 | 80 of 80 | [57](fitted/result/fit-best/walks.csv) |
| [First eligible, schedule 4](fitted/result/novelty-best.txt) | 398 | 199 | 80 of 80 | [48](fitted/result/novelty-best/walks.csv) |
| [Fit + two backups, schedule 51](fitted/result/backup-best.txt) | 438 | 219 | 80 of 80 | [55](fitted/result/backup-best/walks.csv) |
| [Algebra Chess, 30 December](algebra/README.md) | 8,192 | 4,096 | 80 of 80 | [161](algebra/result/walks.csv) |
| [Original C++ search, 25 December](construction/README.md) | 15,600 | 7,800 | 80 of 80 | [226](extra-checks/walks.csv) |

All seven seeds expand to the same optimal block length. The [research record](docs/provenance.md) explains which code ran in each construction. The [PDF](paper/main.pdf) prints the 81 pairs and all six sticker permutations needed to check them.

## Follow one sticker

> “each side is just another chessboard gpt”
>
> — [P. C. O’Brien, 25 December 2026](docs/research-excerpts.md)

Each face is a chessboard reduced to **3×3**. Find sticker **20** on the front face in the top row. The original seed’s first turn, `R`, takes it to address **2** on the upper face. The bright squares show all 20 stickers that move.

![Six boards before and after R. Front stickers 20, 23 and 26 land at upper addresses 2, 5 and 8.](docs/face-boards.svg)

[Open the explorer file](docs/face-boards.html) and choose **Download raw file** on GitHub. Open the saved HTML in a browser to step through any seed or try all 18 turns offline. Choose a binary digit under **Inside a bitboard** to follow its polynomial and packed integer through the turn.

## How a short seed determines the whole list

The original and 8,192-turn certificates start with `R B`. Can we take a longer route in place of `R` and still start `B` from exactly the same position?

The [construction](Proof.md#3-a-product-preserving-cycle-in-any-tile) replaces `R` itself with a path through **73,483,200 vertices** of the first tile. Every sticker ends up exactly where `R` would have put it. We can now take `B` as planned. Repeating this idea fills each seed tile and attaches every remaining tile across 80 layers.

The diagram follows the original 15,600 turns. The same steps apply to every shorter seed.

![The seed reaches all 80 layers. Product-preserving paths fill and connect the tiles into one cycle.](docs/construction.svg)

Why is the result shortest? Pick any offset in a repeating block. The cube can show at most **1,260** different positions there over all repetitions. The expanded block reaches that limit at every offset, with no overlap. Its 1,260 copies cover all **43,252,003,274,489,856,000** positions, including the inverse of every scramble.

## Check a seed

For the integer-score 162-turn seed the [sticker checker](controller/result/sticker.log) and [Wolfram](controller/result/wolfram.txt) find 16 exact comparisons, zero collisions and all 80 layers. Run `sh extra-checks/batch.sh controller` to repeat the [22 distinct walks](controller/result/walks.csv).

For the fitted 162-turn seed the [sticker check](fitted/result/backup-162/sticker.log) and [Wolfram](fitted/result/wolfram.txt) find 43 exact comparisons, zero collisions and all 80 layers. Run `sh extra-checks/batch.sh backup-162` for the [36 distinct walks](fitted/result/backup-162/walks.csv).

For the 8,192-turn construction, `python independent.py algebra/result/certificate.txt` checks the [4,096 tiles](algebra/result/sticker.log). [Wolfram](algebra/result/wolfram.txt) independently obtains the same nine candidate comparisons, zero collisions and 80 layers. Use `sh extra-checks/batch.sh algebra` for the complete local walks.

### Original certificate

The [Wolfram calculations](verification/README.md) and the Python checker both find **7,800 distinct seed tiles in all 80 layers**. The [226 local walks](extra-checks/README.md) visit every vertex of each distinct case and return to the starting cube.

With Python 3.11 or 3.12, run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python independent.py
```

The [checker](independent.py) reads the seed and builds the turns from explicit sticker cycles. The [recorded run](replay.log) ends its certificate check with these lines.

```text
layers total and touched 80 80 roots per layer range 7 157
root/exponent pairs 9828000 exact off-diagonal K tests 38 collisions 0
finite certificate checks passed; N = 34326986725785600
```

## Find the evidence

| Question | Where to look |
| --- | --- |
| How do I read the notation? | [Six-position example and worked cube turn](docs/guide.md) |
| How is the exact word specified? | [Expansion rules](Proof.md#5-deterministic-expansion-prescription) and [81-pair certificate](controller/result/certificate.txt) |
| How were the seed and first tile constructed? | [Blunderbust planning](controller/README.md) · [Bitboard search](algebra/README.md) · [Original search and first tile](construction/README.md) |
| What did Wolfram verify? | [Integer](controller/result/wolfram.txt) · [Fitted and control](fitted/result/wolfram.txt) · [Original calculations](verification/README.md) · [30 December](algebra/result/wolfram.txt) · [29 December](verification/results.txt) |
| How do 226 walks cover 7,800 seed tiles? | [Case map, scalar checks and replay](extra-checks/README.md) |
| What happened on 25–30 December? | [Selected correspondence](docs/research-excerpts.md) · [JSON](docs/research-excerpts.json) · [File hashes and Git history](docs/provenance.md) |
| What changed from the first construction? | [Initial bounds](initial-bounds/README.md) · [Exact proof](Proof.md) |
| How do I rebuild the paper? | [LaTeX source](paper/main.tex) · [Build instructions and figure sources](paper/README.md) |
