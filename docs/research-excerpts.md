# Devil’s Blunder — research correspondence, 25–26 December 2026

Selected verbatim excerpts from a conversation between the researcher and ChatGPT. Each quotation is a contiguous passage. Separate passages can omit intervening text. Attachments and unrelated conversation are excluded. The early upper bound belongs to an exploratory construction superseded by the later seed.

The export records delivery of `Devils-Algorithm-Proof.md` and `Algebra-Chess-Devils-Algorithm.zip` at **25 December 2026, 06:14:33 UTC**. These are the original filenames recorded in the chat. The export lists the files without their contents, so this record cannot establish byte-for-byte identity with later Git revisions.

Times reproduce the export’s created_at fields, which carry no time-zone offset. The reply containing the exact result groups several progress reports with the answer. Its updated_at field converts to 25 December 2026 at 06:32:37 UTC, to the second. Neither field establishes when the proof was completed or publicly released.

GitHub records the import of Proof.md, certificate.txt and independent.py on 26 December 2026 at 13:57:15 UTC. This is a separate record of a private commit. [View the commit](https://github.com/Eden-Eldith/Devils-Blunder/commit/dfacb433119e402076a55c45f6c02633a5abeb6c).

## 25 December 2026

### 05:49:25 · Researcher · The conjecture

> conjecture: there exists a set of moves in which if repeated endlessly will eventually solve the rubik's cube
>
> disprove or prove this hypothesis

### 05:55:55 · Researcher · Choosing the method

> try to solve the devils algo with algebra chess

### 05:57:08 · Researcher · Move representation

> its already a tensor gpt

### 05:57:34 · ChatGPT · Permutation tensors

> Each face turn already acts as a permutation tensor. I can work directly with those operators and use Blunderbust’s masks to certify which states a repeated block covers.

### 05:57:34 · Researcher · The six faces

> each side is just another chessboard gpt

### 06:02:16 · ChatGPT · An exploratory upper bound

> The 80-group path passed an independent replay using the full face permutations. The construction now gives a candidate upper bound just 24 quarter-turns above the counting minimum. I’ll check the proof for the joins and package the path, code and tests. The exact minimum is still open in this attempt.

### 06:02:51 · Researcher · Request to check batching

> you are not batching it correctly

### 06:02:54 · ChatGPT · Where the first implementation was sequential

> I used sequential loops to traverse cycles and a depth-first search to connect the 80 groups.

> I represented the faces as tensors but didn't carry that representation through the entire computation.

### 06:09:20 · Researcher · The exact optimisation target

> batch the individual moves as tensors and use algebra chess to find the exact shortest devils algo

### 06:14:33 · ChatGPT · The candidate, product argument and reported result

> I found a way to test the exact lower bound directly. Instead of following the previous 80-group route, I’m generating new move sequences and checking whether their expansion can preserve the final cube permutation. If one passes, the counting bound itself proves optimality.

> I found a candidate whose product has order 1,260. Its 7,800 starting positions pass the first distinctness check and reach every required layer. I’ll now check all 1,260 powers independently and verify that expanding the sequence preserves its product. That last condition decides whether it reaches the exact minimum.

> The second checker tested all 9,828,000 start-and-power combinations. It found zero duplicate tiles and confirmed all 80 layers are covered. I also found a proof that the internal joins preserve the final permutation. I’m checking the first full tile against the new certificate and writing up the construction so you can audit it.

> The new seed regenerated exactly. The first tile also passed a separate run covering 73,483,200 positions. The proof now matches the lower bound in both move metrics. I’ll include the seed, the expansion rule and both checks, with the seed clearly labelled so it isn’t mistaken for the complete repeating word.

> The proof is written. The key step is that every replacement path has exactly the same cube permutation as the individual turn it replaces. That lets the expanded word cover all positions while keeping the seed’s order of 1,260. I’ll check the packaged files and make the proof available separately.

> $$
> \boxed{D_{3\times3\times3}=34,326,986,725,785,600}
> $$
>
> | Metric | Lower bound | Constructed upper bound | Gap |
> |---|---:|---:|---:|
> | Quarter turns | 34,326,986,725,785,600 | 34,326,986,725,785,600 | **0** |
> | Face turns | 34,326,986,725,785,600 | 34,326,986,725,785,600 | **0** |

> | Test | Result |
> |---|---:|
> | Individual move operators | 18 |
> | Tensor dimensions | 18 × 6 × 9 × 6 × 9 |
> | Seed moves | 15,600 |
> | Seed transformation order | 1,260 |
> | Distinct starting tiles | 7,800 |
> | Coverage | 80/80 layers |
> | Root/exponent combinations checked | 9,828,000 |
> | Collisions | **0** |
> | First expanded tile verified | 73,483,200 positions |
> | Boolean propagation rounds | **7** |

> **Verification status:** All implemented computational checks passed, including a clean rerun from the packaged archive. The complete 34-quadrillion-move word is specified through mathematical expansion. It has not been individually materialised or exhaustively replayed. The general proof still needs independent verification.
>
> The candidate generator used a sequential C++ permutation screen alongside the batched Algebra Chess calculations. I've documented that distinction in the repository.

### 06:46:28 · ChatGPT · Cubie checks and five scalar walks

> I've just downloaded and executed Claude's additional verification code myself.

> It independently reconstructed the cube using physical pieces and orientations instead of our sticker-permutation representation.

> | Test | Result |
> |---|---:|
> | Seed transformation order | 1,260 ✅ |
> | Layers covered | 80/80 ✅ |
> | Distinct seed tiles | 7,800/7,800 ✅ |
> | Tiles possessing self-symmetry | 2,898 |
> | Collisions | 0 ✅ |
> | Individual positions walked | **151,865,280** |
> | Repeated positions within each walk | 0 ✅ |
> | Exact identity products | 5/5 ✅ |

### 22:27:42 · Researcher · Naming the project

> why not "Devil's Blunder" ?

## 26 December 2026

### 13:53:56 · Researcher · Request to archive the work

> can we push what we have for the devils algo already to github?

### 13:57:37 · ChatGPT · Repository handoff

> The seed generator reproduced all 15,600 turns, and the main certificate checks passed.
