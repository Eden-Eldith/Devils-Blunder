# Research record and file comparison

**Phillip Charles O'Brien (Eden Eldith) · Devil’s Blunder**

[Derivation as imported](https://github.com/Eden-Eldith/Devils-Blunder/blob/dfacb433119e402076a55c45f6c02633a5abeb6c/Proof.md) · [Current proof](../Proof.md) · [Paper](../paper/main.pdf) · [Wolfram verification](../verification/README.md)

## 25 December 2026

O’Brien posed the repeating-word problem, chose Algebra Chess and described each face as a chessboard. He identified a batching problem and requested the exact shortest block using batched move tensors. The [selected correspondence](research-excerpts.md) records this progression. The initial interval construction used an 80-layer path. The exact construction uses a 15,600-turn seed and substitutions preserving its group product.

The author’s saved file metadata and exported conversation record the following events on **25 December 2026**. The first two times are the creation fields of the original files. The file hashes below identify the material checked on 31 December.

| Time (UTC) | Record |
| --- | --- |
| 06:14:29.972661 | Creation of `Devils-Algorithm-Proof.md` |
| 06:14:31.151506 | Creation of `Algebra-Chess-Devils-Algorithm.zip` containing the proof, seed and verifier |
| 06:14:33 | Creation time of the grouped reply naming both files in the [conversation export](research-excerpts.md) |
| 06:32:37 | Update time of that reply |

## File comparison against the private Git import

The GitHub commit at **13:57:15 UTC on 26 December 2026** contains the proof, certificate and checker. The saved standalone proof, the archive member `Proof.md` and the [imported proof](https://github.com/Eden-Eldith/Devils-Blunder/blob/dfacb433119e402076a55c45f6c02633a5abeb6c/Proof.md) are byte-identical. Twelve of the archive’s thirteen files match the import. GitHub's initial README contains the archived text followed by an additional history section.

| Saved file or archive member | SHA-256 of file bytes |
| --- | --- |
| Algebra-Chess-Devils-Algorithm.zip | `f3a99f13b4c5c067b3618c48d59312fda1bc14cf9d3161d1f7b0616b3c94a698` |
| Original derivation | `4c691c45bb9ac71182cc73954f1c108026a5a40d02613fd54f25d77583735560` |
| certificate.txt | `eb36952205413d39c7ec301dd0a8da8f12bd6b2239e266b1f380fe1dc62533e1` |
| Original independent.py | `9c694e455933016e4667d8e93b6e9fa318a2135e8410d46cd8ba0678bbc97e8b` |

The [manifest](import-manifest.csv) gives each archive member’s SHA-256, its Git blob ID and the corresponding import blob ID. The comparison uses uncompressed bytes with the original line endings. Reproduce an import digest with `git show dfacb433119e402076a55c45f6c02633a5abeb6c:Proof.md | sha256sum`. The revised proof and strengthened verifier have their own history.

## GitHub history

Times are the Git commit timestamps in UTC, December 2026. The first row records the private import of the research files.

| Date and time | Revision | Change |
| --- | --- | --- |
| 26 Dec 13:57:15 | [dfacb433](https://github.com/Eden-Eldith/Devils-Blunder/commit/dfacb433119e402076a55c45f6c02633a5abeb6c) | Proof, seed, tensor code, original verifier and initial interval construction |
| 27 Dec 01:27:28 | [5e996668](https://github.com/Eden-Eldith/Devils-Blunder/commit/5e996668a37fe385f757075ab453f13453d7e9f1) | Five scalar replays and certificate results |
| 27 Dec 01:58:37 | [7173704b](https://github.com/Eden-Eldith/Devils-Blunder/commit/7173704b6c33dbf8d2a458b99c9aedb21bb3008b) | 226 batch walks covering all 7,800 seed tiles |
| 28 Dec 14:42:54 | [42f713c9](https://github.com/Eden-Eldith/Devils-Blunder/commit/42f713c9e5ad8d8ab9b6274419e9666fbece6f86) | Illustrated guide and stronger verifier checks |
| 28 Dec 14:47:13 | [18e3e731](https://github.com/Eden-Eldith/Devils-Blunder/commit/18e3e731c4f17380bed82a89efd88641d5c27d93) | Documentation merge |
| 28 Dec 15:00:20 | [ea2772b6](https://github.com/Eden-Eldith/Devils-Blunder/commit/ea2772b69abc2912f9ebbd1c6c643ace04f5d676) | PDF, LaTeX sources and linked commit history |
| 28 Dec 15:08:42 | [a2906ff0](https://github.com/Eden-Eldith/Devils-Blunder/commit/a2906ff0f4cbbc78e57098e84d0cdbe858f57105) | Research correspondence and delivery record |
| 28 Dec 15:10:49 | [6a13142f](https://github.com/Eden-Eldith/Devils-Blunder/commit/6a13142ffc3377a86a66db85b3aaaea6642776ed) | Research correspondence merge |
| 28 Dec 15:11:41 | [4b491dc9](https://github.com/Eden-Eldith/Devils-Blunder/commit/4b491dc9018aa41fda61a3f9cb568e644ba5ebf5) | Delivery link and checklist changes |
| 28 Dec 15:12:17 | [30ae4856](https://github.com/Eden-Eldith/Devils-Blunder/commit/30ae4856c01a966dea335290411ef4bff640c301) | Paper merge |
| 28 Dec 22:32:40 | [ee394884](https://github.com/Eden-Eldith/Devils-Blunder/commit/ee3948845656af29f180341e73b38fdb66dad698) | Six reduced boards and 18 turn outcomes |
| 29 Dec 00:48:44 | [92e261d5](https://github.com/Eden-Eldith/Devils-Blunder/commit/92e261d581d96642bb14d3d33b2c9da10e0cd8d5) | Wolfram evaluations, case map, revised proof and preprint |
| 29 Dec 21:48:49 | [716c1cde](https://github.com/Eden-Eldith/Devils-Blunder/commit/716c1cdeb743fc78b97078119e99f75cbb42d895) | Illustrated preprint, board explorer and reproduction guide |
| 30 Dec 02:35:29 | [16d217c1](https://github.com/Eden-Eldith/Devils-Blunder/commit/16d217c1a9d8c56e56fdec489aa14d6ee34241bd) | 8,192 turns generated from the six boards |
| 30 Dec 03:18:19 | [bcd8bafe](https://github.com/Eden-Eldith/Devils-Blunder/commit/bcd8bafec999e1e72d3b0965de6da7577af61596) | Minimum paired seed and proof of the 81-pair bound |
| 30 Dec 12:50:40 | [1311c660](https://github.com/Eden-Eldith/Devils-Blunder/commit/1311c66018004ece0a406b2223bd610fc0e3689a) | Fitted score, second 162-turn seed and paired trials |

## How each search used Blunderbust

O’Brien describes the method in [Blunderbust, version 1.3](https://doi.org/10.5281/zenodo.25642532). The [source comparison](../controller/upstream.py) recovers the supplied endgame loop before comparing the twelve Python files.

On **25 December** the [original C++ search](../construction/seed.cpp) used permutation tables and Mersenne Twister sampling. None of the twelve Blunderbust Python modules drove that search. The tensor scan used the copied square-mask code to check support after generation. The first-tile implementation adapted the Boolean predecessor idea. The archived certificate and the original derivation retain their dates and hashes.

On **30 December** O’Brien requested a search driven by his framework. The [new implementation](../algebra/README.md) uses ten definitions from `rules.py`, `masks.py` and `mate.py`. Its [record](../algebra/result/record.json) identifies the batch of 64 prefixes, the full set of suffix states, the success vector and the selected 8,192 turns by digest. The rerun starts with no certificate. The fixed initial `R` keeps the same worked example. The [Wolfram evaluations](../algebra/result/wolfram.txt) and 161 new walks relate to this second certificate.

The **162-turn construction on 30 December** follows O’Brien’s request to generate the word with his winning function, endgame solver and planning cache. The [controller](../controller/README.md) builds the first 55 pairs, a C++ join supplies candidate continuations and the controller chooses the final 26 pairs. The first experiment selected the first feasible join and required 34 walk inputs. The final run selects a different ending at pair 56 and requires 22. The [record](../controller/result/record.json) includes the first word’s digest. The final seed has SHA-256 `611aee634fd39bee7db8590fe4cd4081729a35dc769da09ba6b1ae2cbd08a29a`. This work extends the [8,192-turn revision](https://github.com/Eden-Eldith/Devils-Blunder/commit/16d217c1a9d8c56e56fdec489aa14d6ee34241bd). The 25 December files remain separate.

## Fitted search and matched comparisons on 30 December

The [integer-score revision](https://github.com/Eden-Eldith/Devils-Blunder/commit/bcd8bafec999e1e72d3b0965de6da7577af61596) precedes the integration of the separate 64-schedule experiment. O’Brien supplied the experiment and its [396-turn word](../fitted/result/fit-best.txt) for comparison. The [regeneration](../fitted/README.md) matched all 192 generated prefixes and scans byte for byte. It also matched the three winners, all 4,800 decision rows and the 192 schedule outcomes. The supplied ZIP has SHA-256 `74c59c478d3cb56cf6b780f5f6eb8d4a30dd3701abd9831e0aa7788b4691fe26`. Its fitted winner and the separate text file share SHA-256 `e29bbe0b3db3d47d46dc50e8459c692daea4fb230aa52ff6879179156e94f098`.

The earlier 594-turn comparison varied the rule that steered the search to unseen orientations. In the correspondence, keeping that rule fixed and replacing the three selector operations reproduced 316 of 316 decisions and 594 of 594 turns. That comparison measures the novelty rule. The 64-schedule study holds it fixed. The [matched 162-turn study](../fitted/result/paired.csv) also fixes the target and ending policy. Its [new fitted word](../fitted/result/backup-162.txt) has SHA-256 `2e972f378e0e2230bc3968301d1015504017362e252a2fc8fe6a698a181916a7`. [Four additional Wolfram evaluations](../fitted/result/wolfram.txt) cover this word and the three schedule winners.

## Contributions and subsequent verification

- **Phillip Charles O'Brien (Eden Eldith)** authored the research, developed the Blunderbust masks and Boolean predecessor method, directed the move batching and requested coverage of all 7,800 seed tiles and Wolfram verification.
- **ChatGPT** assisted in developing the group construction, searching for the seed, writing the proof, implementing checks and batch replay, and preparing the paper and diagrams.
- **Claude** supplied the separate cubie implementation and five scalar walk checks. **Grok** reported reproducing the seed and first-tile checks. **Gemini Neon** reviewed the mathematics in the draft PDF and suggested clarifications.
- **29 December 2026** · Five Wolfram Language evaluations reproduced the order bound, generating and commutator subgroup orders, seed product, tile distinctness, layer coverage and walk partition, and checked local identities. The C++ replay regenerated the two CSVs byte for byte. The [verification record](../verification/README.md) gives the calculations and their role in the proof.

The original Blunderbust licence accompanies the reused source definitions. The source project’s manuscript note refers to its own paper and crest.
