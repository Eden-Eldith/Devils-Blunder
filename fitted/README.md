# Two ways to use the fitted winning function

[Project](../README.md) · [Paper, Section 10](../paper/main.pdf) · [New 162 turns](result/backup-162.txt) · [396 turns](result/fit-best.txt) · [All results](result)

O’Brien asked for the winning function, endgame solver and planning cache to generate the seed. The first experiment below reproduces the supplied 64 schedules. The second takes the fitted function into the search for a minimum seed. The two experiments have different actions, target sets and ending searches.

## Reproduce

Run from the repository root with Python 3.12 and assertions enabled. Use g++ with OpenMP on Linux x86-64. The paired search needs SSE4.1. The schedule scan selects AVX-512 VBMI at compile time when available and has a scalar fallback.

```sh
python -m pip install -r controller/requirements.txt
sh fitted/reproduce.sh verify
sh fitted/reproduce.sh paired
sh fitted/reproduce.sh study
sh fitted/reproduce.sh targets
```

- **verify** checks the words, statistics, stored Wolfram inputs and products, walk tables, option scores and cache controls. It reruns the fitted 55-pair prefix.
- **paired** regenerates the nine policies on target 12, including every cost in [the new prefix](result/backup-options.csv). The table uses 1 GiB on this target.
- **study** reproduces the 192 searches and compares all prefixes and scan outputs by digest, the three winning files, fitted weights, 4,800 decisions and run table. The scan evaluates roughly 57 million endings per search.
- **targets** repeats both comparisons on targets 96–111. The largest target uses four passes over a 1 GiB table. Equal keys go into the same pass. Each pass replays the same subtree budgets before filtering and counts only its own leaves. This preserves the original candidate counts and exact joins. The script stops on a mismatch. Set `OMP_NUM_THREADS` to adjust the worker count.

[The script](reproduce.sh) stages only source files for the three generation commands. Each command compares its output to the stored results after generation. To check against the original ZIP, use `python fitted/compare_archive.py path/to/archive.zip`. This optional comparison reads the archive as data. The upload's default `certificate.txt` contains the 438-turn backup winner. Its `fit-best.txt` is byte-identical to the separately supplied 396-turn word. Here the files have separate names.

## Where the choices come from

| Operation | Source and effect |
| --- | --- |
| Generate moves | The [six boards](../algebra/boards.py) use O’Brien’s displacement rules, generating function and binary planes. [Signed edge operators](../controller/model.py) come from the resulting sticker addresses. |
| Solve local distances | The [endgame pull loop](../controller/blunderbust/endgame.py) computes the distance to zero in pairs. Each cube action has a single forced identity reply. The terminal, legal states and edges come from the cube. |
| Supply candidates | O’Brien’s [DualDomainSequenceCache](../controller/blunderbust/applications/plan_filter.py) stores plans and screens by length and first action. A linear scan of the same entries gives the same prefix. Emptying the cache stops the run before pair 1. |
| Fit and back up values | [winning.fit_ols](../controller/blunderbust/winning.py) fits 18 features plus an intercept. [values.py](values.py) uses the body of `k_round_backup` with three destination expressions changed for cube addresses. It checks the source substitution and every Bellman update, including convergence to exact distance at the graph diameter. |
| Complete the word | [scan.cpp](scan.cpp) tests scheduled prefixes with cached tails. In the 162-turn experiment [join.cpp](../controller/join.cpp) proposes endings, then the [solver and cache](../controller/ending.py) play a winning path. The independent sticker checker validates full words. |

O’Brien supplied Blunderbust and directed its use. ChatGPT implemented the cube feature definitions, ordering of targets, look-ahead cost, adapters, scans and joins. [Original source and licence](../controller/README.md#what-determines-the-turns) · [MIT text](../LICENSE-Blunderbust)

## 1. Reproducing the 64 schedules

[study.py](study.py) uses all 32 allowed pairs. On 2,048 even edge masks the pull distances 0 through 5 have counts 1, 8, 149, 1,108, 772 and 10. The cache contains 139,448 shortest plans. To build the ending pool, take lengths three through five and extend length five by one compatible pair. This gives 463,272 tails.

The predictors are twelve mismatch bits, the square of their sum and five summaries of neighbouring bit counts (minimum, maximum, standard deviation, number smaller and number equal). The [weights](result/weights.txt) fit the full distance table. Each backup fixes zero and sets every other value to one plus the minimum successor value.

Each schedule permutes the masks with NumPy PCG64, seeds 0 to 63. Query four-pair plans to a target at distance four. Reject previously seen orientations and repeats within a plan. All eligible plans reach that target. Rank them by their mean cost to eight upcoming unseen targets, giving zero cost for a hit on the way. The control takes the first eligible plan. Each policy generates its own 300 pairs. The scan uses cuts 74 through 260, applies the connector restrictions and checks order and coverage. The sticker checker takes the shortest valid result in scan order.

| Policy | Succeeded | Median among successes | Best length | Schedule | Walk cases |
| --- | ---: | ---: | ---: | ---: | ---: |
| First eligible (`novelty`) | 57/64 | 488 | [398](result/novelty-best.txt) | 4 | [48](result/novelty-best/walks.csv) |
| Fitted | 56/64 | 476 | [396](result/fit-best.txt) | 33 | [57](result/fit-best/walks.csv) |
| Fitted + two backups | 60/64 | 483 | [438](result/backup-best.txt) | 51 | [55](result/backup-best/walks.csv) |

All [192 prefix and scan digests](result/digests.csv) match the supplied files. [Run table](result/results.csv) · [Comparison code](evidence.py)

For each pair of policies, shorter wins and a missing result ranks last. Ties are excluded from two-sided exact sign tests.

| Comparison | Wins | Losses | Ties | p |
| --- | ---: | ---: | ---: | ---: |
| Fitted vs first | 33 | 30 | 1 | 0.8013 |
| Two backups vs first | 38 | 24 | 2 | 0.0980 |
| Two backups vs fitted | 29 | 32 | 3 | 0.7982 |

**Three different measurements.** At [4,800 positions](result/local.csv) along the first-eligible trajectories, mean exact future cost is 3.3081 for first, 3.1986 for fitted, 3.1355 for two backups and 3.0590 when ranking by exact distance. Fit and backups choose differently 3,360 times. These are 75 positions per control trajectory, including positions beyond the final scan cut. Option indices refer to the candidate array before filtering. The control always takes the first eligible plan. The full-table distance RMSE with zero clamped is 0.4962 before backups, 0.6343 after one and 0.8863 after two. Better local choices can coexist with larger distance errors. For complete certificates the fit gives the shortest single result and the backups succeed most often in this sample.

## 2. A second 162-turn seed

The [original 162-turn policy](../controller/README.md) uses the supplied integer coefficients. For the [controlled comparison](paired.py) keep its target 12, novelty rule, cache, 55-pair prefix, 12 forward and 13 backward pairs, final connector and tie seed. The target was selected in the original search. Here all successful arms use the same first solver-eligible ending. The original controller scores its ending at pair 56, so its published word differs from the integer control here.

Fit again on the 1,024 even masks with DL fixed and 16 available prefix actions. For the next eight unvisited layers in index order, take the minimum value over reachable representatives in the proposed frame, scoring a layer visited en route as zero. Average, round to ten decimal places and choose a minimiser with the common tie stream. This uses the new fit during generation. The branch's 396 turns and its fitted weights are never loaded.

| Prefix policy | Exact joins | Verified endings |
| --- | ---: | ---: |
| Original integer | 21 | 3 |
| Reduced integer, `6m − e + 2d` | 21 | 3 |
| First eligible, equal random, blocked exits alone, blocked plus open exits, raw fit, exact local distance | 0 each | 0 each |
| Fitted + two backups | 19 | 2 |

[All nine rows and work counts](result/paired.csv). Identical prefixes reuse their join result. An empty frontier is recorded as zero leaves. The reduced and original integer runs agree on every prefix turn.

**What changed the new word?** [controls.py](controls.py) recomputes the [464 scored alternatives](result/backup-options.csv) at all 47 decisions. Two backups narrow 46 candidate sets, give 34 unique minima and strictly beat taking the first option 36 times. On these same positions, removing both backups changes 28 minimising sets and excludes the chosen plan 24 times. The controller uses the score through pair 55. After that the solver and cache take the first winning path out of 19 joins. [Recorded counters](result/controls.log)

### Sixteen additional targets

For targets 96 through 111, all four policies have the same limits within each row of the [comparison](result/targets.csv). In the initial uncapped 55-pair attempt on 96, the integer run found one valid ending, first eligible had none, the fitted table reached its memory limit and the backup run did not finish. That partial trial is excluded from both complete grids. It motivated a bounded comparison and a separate full search with one more prefix pair.

| Search | Integer | First eligible | Fit | Two backups |
| --- | ---: | ---: | ---: | ---: |
| 55 pairs, capped, targets solved | 0 | 0 | 0 | 0 |
| 55 pairs, incomplete prefixes | 0 | 6 | 1 | 0 |
| 56 pairs, full joins, targets solved | 0 | 0 | 1 | 2 |
| 56 pairs, incomplete prefixes | 0 | 6 | 1 | 1 |
| 56 pairs, verified endings | 0 | 0 | 4 | 3 |

The capped run divides at most $2^{24}$ forward and $2^{25}$ backward leaves across depth-four subtrees in fixed order. The full run joins 11 forward to 13 backward pairs plus the closing pair. The fit succeeded on 96 and the backups on 96 and 104. Actual work differed. In the full run the backup policy visited 287,237,006 forward and 1,796,953,984 backward leaves, compared with 63,692,448 and 669,510,144 for the fit. Each row retains the selected word when successful. The generation run also checks every other order-1,260 ending before counting it.

## Verification

[The new 162-turn word](result/backup-162.txt) has order 1,260, 81 distinct tiles and all 80 layers. [Wolfram](result/wolfram.txt) and [independent.py](../independent.py) agree on the product and 43 exact comparisons with zero collisions. The [first tile](result/backup-162/tiles.csv) has stabiliser order three. Its [36 walks](result/backup-162/walks.csv) visit 1,028,764,800 vertices. The [other minimum seed](../controller/result/certificate.txt) has a trivial first stabiliser and 22 walks. The [proof](../Proof.md#8-the-minimum-in-the-paired-format) applies to each.

```sh
python independent.py fitted/result/backup-162.txt
python fitted/wolfram.py backup-162
sh extra-checks/run.sh fitted/result/backup-162.txt
sh extra-checks/batch.sh backup-162
```

For the schedule winners use `fit-best`, `novelty-best` or `backup-best` in the paths and batch command. The Wolfram input generator takes `fit`, `novelty` or `backup`. The offline checks compare the saved evaluations with regenerated inputs and sticker products. The batch command recomputes every walk for the selected word.
