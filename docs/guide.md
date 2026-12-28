# Why repeating one word can solve every scramble

Imagine a cube hidden behind a screen. You can send turns through the screen, but you get no information back. Can you write one list, loop it forever, and guarantee that the cube passes through solved? The observer can stop after any turn. Asking for a solution only at the end of a list would change the problem.

## Try it with a six-position dial

On a dial numbered 0 through 5, let a click advance one place. Loop a block of **two clicks**. Starting at zero, look at the position just before each click.

| Copy | Before click 1 | Before click 2 |
| --- | ---: | ---: |
| First | 0 | 1 |
| Second | 2 | 3 |
| Third | 4 | 5 |

At the block boundaries you see only 0, 2 and 4. The intermediate clicks supply the missing positions. Starting from 3 shifts the whole table by 3 modulo 6. You reach 0 after three clicks, halfway through the second copy. This example illustrates coverage. A single click would also work on this dial.

For the cube, replace adding 2 by applying the product of one block, called **h**. A prefix is the part of the block already executed. The same prefix in successive copies visits positions related by powers of h. The order of h counts how many copies pass before the boundary repeats. At most 1,260 distinct positions can occur at any one offset. To reach all 43,252,003,274,489,856,000 positions, a block needs at least **34,326,986,725,785,600 offsets**. Every scramble has a unique inverse, so covering all positions supplies the inverse of every scramble.

## Read the actual seed

[The certificate](../certificate.txt) starts with `R B U L' U' D'`. Divide it into pairs.

| Pair | Inside a tile | Connector |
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

To attach a fresh tile, replace a U edge by D, a path with product U in the new tile, then D′. Opposite faces commute, so D U D′ equals U. The same trick uses L with R. A forest rooted at the seed tiles tells us which fresh tile to attach next. The proof shows why a usable edge remains available for every attachment.

## What to count

![Seed frequency, distinct walker inputs and physical visits by stabiliser order](orders.svg)

A symmetry of order 5 reduces a tile to 73,483,200 ÷ 5 = 14,696,640 vertices. Yet the 144 such seed tiles require 142 distinct inputs. By contrast, 4,902 tiles of order 1 share four inputs. This explains why the most common tile type accounts for the smallest share of the walk computation.

The [batch records](../extra-checks/walks.csv) check local cycles. The [proof](../Proof.md) extends the construction to every layer and preserves h throughout. The final block visits one representative per vertex. Its 1,260 copies fill out every position. Since the lower bound applies even when half turns cost one move, and the construction uses only quarter turns, the two minima coincide.

[Return to verification instructions](../README.md)
