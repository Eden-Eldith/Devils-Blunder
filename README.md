# Devil’s Blunder

**How short can one fixed list of turns be if repeating it must solve every scramble of a 3×3×3 cube?**

**34,326,986,725,785,600 turns per block.** The same list attains the minimum in the quarter-turn and half-turn metrics. Start from any legal scramble, repeat the list unchanged and check for solved after every turn, including partway through a copy.

P. C. O’Brien (Eden Eldith) · Algebra Chess / Blunderbust · [Derivation of 25 December 2026](docs/provenance.md)

[Illustrated walkthrough](docs/guide.md) · [Paper (PDF)](paper/main.pdf) · [Proof](Proof.md) · [Reproduce the results](docs/reproduce.md)

## Generate the seed from six boards

The **[8,192-turn Blunderbust seed](algebra/result/certificate.txt)** comes from a search that starts on the solved cube. O’Brien’s Bitboard Generating Function builds each turn. The search evaluates 18 moves at once, then tests every permitted four-turn ending for 64 prefixes. Of 43,936 endings, 44 satisfy the seed conditions. The Boolean pull and continuation counts choose one.

```sh
python -m pip install -r requirements.txt
sh reproduce.sh
```

This command starts with four source files in a temporary directory, recreates the seed and [search record](algebra/result/record.json), and runs checks that detect a bypass of the method. [Follow the code and the mathematics](algebra/README.md) or [read Section 7 of the paper](paper/main.pdf).

| Construction | Seed turns | Distinct starting tiles | Layers reached | Walk inputs |
| --- | ---: | ---: | ---: | ---: |
| [Algebra Chess, 30 December](algebra/README.md) | 8,192 | 4,096 | 80 of 80 | [161](algebra/result/walks.csv) |
| [Original C++ search, 25 December](construction/README.md) | 15,600 | 7,800 | 80 of 80 | [226](extra-checks/walks.csv) |

Both seeds expand to the same optimal block length. The [research record](docs/provenance.md) explains exactly which code ran in each construction.

## Follow one sticker

> “each side is just another chessboard gpt”
>
> — [P. C. O’Brien, 25 December 2026](docs/research-excerpts.md)

Each face is a chessboard reduced to **3×3**. Find sticker **20** on the front face in the top row. The first turn, `R`, takes it to address **2** on the upper face. The bright squares show all 20 stickers that move.

![Six boards before and after R. Front stickers 20, 23 and 26 land at upper addresses 2, 5 and 8.](docs/face-boards.svg)

[Open the explorer file](docs/face-boards.html) and choose **Download raw file** on GitHub. Open the saved HTML in a browser to step through either seed or try all 18 turns offline. Choose a binary digit under **Inside a bitboard** to follow its polynomial and packed integer through the turn.

## How a short seed determines the whole list

Both certificates start with `R B`. Can we take a longer route in place of `R` and still start `B` from exactly the same position?

The [construction](Proof.md#3-a-product-preserving-cycle-in-any-tile) replaces `R` itself with a path through **73,483,200 vertices** of the first tile. Every sticker ends up exactly where `R` would have put it. We can now take `B` as planned. Repeating this idea fills each seed tile and attaches every remaining tile across 80 layers.

The diagram follows the original 15,600 turns. The same steps apply to the 8,192-turn seed.

![The seed reaches all 80 layers. Product-preserving paths fill and connect the tiles into one cycle.](docs/construction.svg)

Why is the result shortest? Pick any offset in a repeating block. The cube can show at most **1,260** different positions there over all repetitions. The expanded block reaches that limit at every offset, with no overlap. Its 1,260 copies cover all **43,252,003,274,489,856,000** positions, including the inverse of every scramble.

## Check a seed

For the new construction, `python independent.py algebra/result/certificate.txt` checks the [4,096 tiles](algebra/result/sticker.log). [Wolfram](algebra/result/wolfram.txt) independently obtains the same nine candidate comparisons, zero collisions and 80 layers. Use `sh extra-checks/batch.sh algebra` for the complete local walks.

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
| How is the exact word specified? | [Expansion rules](Proof.md#5-deterministic-expansion-prescription) and [either seed](algebra/README.md) |
| How were the seed and first tile constructed? | [Blunderbust search](algebra/README.md) · [Original search and first tile](construction/README.md) |
| What did Wolfram verify? | [Five calculations and their role in the proof](verification/README.md) · [30 December](algebra/result/wolfram.txt) · [29 December](verification/results.txt) |
| How do 226 walks cover 7,800 seed tiles? | [Case map, scalar checks and replay](extra-checks/README.md) |
| What happened on 25–30 December? | [Selected correspondence](docs/research-excerpts.md) · [JSON](docs/research-excerpts.json) · [File hashes and Git history](docs/provenance.md) |
| What changed from the first construction? | [Initial bounds](initial-bounds/README.md) · [Exact proof](Proof.md) |
| How do I rebuild the paper? | [LaTeX source](paper/main.tex) · [Build instructions and figure sources](paper/README.md) |
