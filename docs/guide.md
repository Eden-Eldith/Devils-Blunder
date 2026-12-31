# Why repeating one word can solve every scramble

[Project](../README.md) · [Paper](../paper/main.pdf) · [Proof](../Proof.md) · [Run the checks](reproduce.md)

Imagine a cube hidden behind a screen. You can send turns through the screen, but you get no information back. Can you write one list, loop it forever, and guarantee that the cube passes through solved? The observer can stop after any turn. Asking for a solution only at the end of a list would change the problem.

The shortest block has **34,326,986,725,785,600 turns**. To understand how a file of 162, 8,192 or 15,600 turns can specify it, start with a dial, then follow the first two turns on the cube.

## Try it with a six-position dial

On a dial numbered 0 through 5, let a click advance one place. Loop a block of **two clicks**. Starting at zero, look at the position just before each click.

| Copy | Before click 1 | Before click 2 |
| --- | ---: | ---: |
| First | 0 | 1 |
| Second | 2 | 3 |
| Third | 4 | 5 |

At the block boundaries you see only 0, 2 and 4. The intermediate clicks supply the missing positions. Starting from 3 shifts the whole table by 3 modulo 6. You reach 0 after three clicks, halfway through the second copy. This example illustrates coverage. A single click would also work on this dial.

For the cube, replace adding 2 by applying the product of one block, called **h**. A prefix is the part of the block already executed. The same prefix in successive copies visits positions related by powers of h. The order of h counts how many copies pass before the boundary repeats. At most 1,260 distinct positions can occur at any one offset. To reach all 43,252,003,274,489,856,000 positions, a block needs at least **34,326,986,725,785,600 offsets**. Every scramble has a unique inverse, so covering all positions supplies the inverse of every scramble.

## Six chessboards, one move

> “each side is just another chessboard gpt”  
> — [Research correspondence, 25 December 2026](research-excerpts.md)

Each face is a chessboard reduced to 3×3. Number the boards in storage order U, R, F, D, L, B from 0 to 5. Within each board, count rows and columns from 0 to 2. The single address of square $(f,r,c)$ is $9f+3r+c$. In the diagram the faces appear in transfer order so you can follow the arrows.

![Six numbered boards showing the clockwise right turn](face-boards.svg)

Read the upper row first. Each number identifies a sticker by its original address. In the lower row the same numbers show where those stickers landed. The first move in the original certificate is a clockwise turn of the right face. Its four moving strips are

| Source addresses | Destination addresses in matching order |
| --- | --- |
| Front · 20, 23, 26 | Up · 2, 5, 8 |
| Up · 2, 5, 8 | Back · 51, 48, 45 |
| Back · 45, 48, 51 | Down · 35, 32, 29 |
| Down · 29, 32, 35 | Front · 20, 23, 26 |

The reversals follow from looking straight at each face. The right board also rotates, moving eight stickers around its fixed centre. That gives 12 transfers and 8 rotations. The other 34 addresses stay fixed.

### Turn a column into a bitboard

The right column of the front face is a polynomial $x^{20}+x^{23}+x^{26}$. Put $x=2$ and its three coefficients become a single integer mask. On each of six planes, keep those bits and shift right by 18. The exponents become 2, 5 and 8, the upper face’s right column. This is one term of the turn used by the [Blunderbust search](../algebra/boards.py).

Why six planes? Sticker 20 is binary `010100`. On the solved cube its address has a bit in planes 2 and 4, counting from zero. After `R` those two bits sit at address 2. Reading all six digits there gives sticker 20. One plane can track many stickers at once.

In [the search](../algebra/discover.py), all 18 successors exist before a choice is made. For each of 64 lanes, the code chooses the allowed successor closest in bits to a fresh target. It branches over all legal endings of two more pairs and pulls the successful choices back. [The record](../algebra/result/record.json) gives the intermediate counts.

### Check the same turn with a lookup table

Let $X$ be a vector of 54 sticker IDs or colours. For move $m$ and destination $j$, the table $T[m,j]$ gives the source address. The entire update is

$$
Y_{m,j}=X_{T[m,j]}.
$$

For example, $T[R,2]=20$, so the new upper square reads the old front square. Follow that same sticker through repeated right turns and its addresses are $20 \to 2 \to 51 \to 29 \to 20$.

The equivalent dense tensor has shape $(18,6,9,6,9)$. It has a single 1 per destination for each move. The lookup table stores just the address selected by each 1. The following runs from the repository root.

```python
import numpy as np
from construction.tensors import T, tokens

state = np.arange(54)
next_states = state[T]                    # 18 moves × 54 addresses
right = next_states[tokens.index("R")]
assert right[2] == 20
changed = (right != state).reshape(6, 9)
assert changed.sum() == 20
```

Distinct IDs make every displacement visible. Colours alone can conceal movement within a solid face. In [tensors.py](../construction/tensors.py), indexing all 15,600 pre-move positions with the same table computes 280,800 candidate successors in one batch. The [Wolfram calculation](../verification/README.md) rebuilds the turns from three-dimensional face normals and obtains the same final permutation.

### Try the explorer

Open [face-boards.html](face-boards.html) locally. On GitHub, use **Download raw file** first. The file includes the shift masks, seven seeds and their walk case maps. It runs offline.

In **Blunderbust · 162**, enter turn **111**. Three winning continuations are available. The [scores](../controller/result/options.csv) show why the winning function chooses `U′ B′`. At turn **161** all 80 layers have been reached and the last pair starts in layer zero. [Why is this repeat necessary?](../Proof.md#8-the-minimum-in-the-paired-format)

Switch to **Fitted + 2 backups · 162**. Turn **1** starts the four-turn plan `U F U′ F′`, the unique minimum among eight plans. Turn **111** starts the first eligible finish from two winning continuations. [Compare all alternatives](../fitted/result/backup-options.csv). The case numbers belong to the selected seed.

1. In **Blunderbust · 8,192**, leave the tracked sticker at 20. The first turn shows it moving from Front 20 to Up 2. Press **Next**. The lower row from turn 1 becomes the upper row for turn 2. Find the face by name, since the boards rearrange to follow the transfers.
2. Set the digit to **2** under **Inside a bitboard**. Try **4** to see the other plane carrying sticker 20. Switch to **Original · 15,600** and enter turn **195**. This starts pair **98** at tile index **97**, one of the [five original scalar walks](../extra-checks/README.md#original-five-scalar-walks). The paper and explorer count pairs from one. The CSV tile index $i$ starts at zero, so its turn number is $2i+1$.
3. Switch to **Try a single move** to compare all 18 outcomes from the same solved cube. Select any sticker from 0 to 53 to see which source address supplies its destination.

Run `python docs/face_boards.py` to rebuild the illustration and explorer from their [generator](face_boards.py) and [page template](explorer.html.in).

## Read the actual seed

The [8,192-turn seed](../algebra/result/certificate.txt) opens with `R B U L' U' D`. The original agrees through turn five and then takes the opposite turn. The examples and charts below follow the original.

[The certificate](../certificate.txt) starts with `R B U L' U' D'`. Divide it into pairs.

| Tile index | Inside a tile | Connector |
| --- | --- | --- |
| 0 | R | B |
| 1 | U | L′ |
| 2 | U′ | D′ |

A prime means a reverse quarter turn. U and R turn the top and right faces. D, L, F and B turn the bottom, left, front and back.

![Counts of the eight signed connectors](connectors.svg)

Group together positions that differ by complete repetitions on the left. Each group becomes a vertex in a smaller graph. Within that graph a **tile** consists of all vertices reachable from one vertex using U and R, including inverses. Allow D and L too and you get a **layer**. A connector always changes the seed tile here. It can stay in the same layer.

![Seed tiles in each of the 80 layers, ranked by count](layers.svg)

The shortest bar matters. Even that layer contains seven seed tiles. A layer with zero would have no starting point for the attachment procedure.

## How to make one cycle from two

![Two separate cycles become one after switching the edges of a face square](switch.svg)

Read the left diagram as A → B, then an outside path back to A. The second loop runs C → D and back to C. Replace A → B and C → D by A → D and C → B. Now follow A → D → C → B → A. The curved paths can contain many vertices. Nothing inside either path changes.

On the cube the four corners belong to a square traced by four turns of one face. The switch changes the sum of the directed displacements by zero because four quarter turns return the face to its starting position. The [product argument](../Proof.md) establishes that the initial sum vanishes too. That second fact matters even when several cube positions share a graph vertex.

## Why preserve the exact product?

Protect the first R in pair 0 while joining cycles. Once the tile cycle has identity product, write it as R followed by a path P. Then RP is the identity, so walking P backwards, reversing each turn, has product R. That long detour visits the whole tile. The next B starts from exactly the cube position it would have reached after the original R.

Here is the extra length you get from this one change. The first tile has **73,483,200 vertices**. Cutting one edge leaves **73,483,199 turns** in the path. Those turns replace the original single turn, so the block grows by **73,483,198 turns**. The next turn still sees the same 54 stickers in the same places.

To attach a fresh tile, replace a U edge by D, a path with product U in the new tile, then D′. Opposite faces commute, so D U D′ equals U. The same trick uses L with R. A forest rooted at the seed tiles tells us which fresh tile to attach next. The proof shows why a usable edge remains available for every attachment.

## What to count

![Seed frequency, distinct walker inputs and physical visits by stabiliser order](orders.svg)

A symmetry of order 5 reduces a tile to 73,483,200 ÷ 5 = 14,696,640 vertices. Yet the 144 such seed tiles require 142 distinct inputs. By contrast, 4,902 tiles of order 1 share four inputs. This explains why the most common tile type accounts for the smallest share of the walk computation.

The [226 walks](../extra-checks/walks.csv) cover all 7,800 seed tiles. Wolfram reconstructed exactly the same assignment of tiles to cases. The [proof](../Proof.md) extends the construction to every layer and preserves h throughout. The final block visits one representative per vertex. Its 1,260 copies fill out every position. Since the lower bound applies even when half turns cost one move, and the construction uses only quarter turns, the two minima coincide.

[Read the full proof](../Proof.md) · [Reproduce the results](reproduce.md) · [Back to the project](../README.md)
