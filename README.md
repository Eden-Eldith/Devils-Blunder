# Algebra Chess • minimum repeating cube word

Read **Proof.md** for the argument and the deterministic expansion. **certificate.txt** is the 15,600-turn seed, not the final word. Its SHA-256 is eb36952205413d39c7ec301dd0a8da8f12bd6b2239e266b1f380fe1dc62533e1.

## Verify

Use Python 3.10+ with NumPy and SymPy. Run without -O so assertions are active. Tested with NumPy 2.3.5 and SymPy 1.14.0. From this folder run:

    python tensors.py
    python independent.py
    python first_tile.py

The equivalent shell command is `sh check.sh`. The most important check is independent.py, which takes only the seed as data. It uses a second implementation of the turns. A passing run validates the finite inputs to the proof, not every statement of the proof. See replay.log for recorded results.

- cube.py and tensors.py construct 18 move tensors on six face boards, execute a parallel prefix scan, and evaluate every legal turn on each seed prefix. The two original mask functions are from Blunderbust under LICENSE-Blunderbust.
- independent.py computes the order bound and group facts. It performs 9,828,000 root/exponent comparisons against a sorted array of signatures, then exact subgroup checks for the remaining candidates. All 80 layers and 7,800 distinct tiles are required.
- first_tile.py tests the expanded root tile by Boolean predecessor propagation and compressed permutation replay. Its first face R is protected. The variables U and R are swapped locally so the general code can switch on the second generator. It tests the cycle before the protected edge is cut.
- seed.cpp is the auxiliary deterministic C++17 trial generator. Its screen is sequential, using a table of individual permutation actions. The Python tensor evaluation and the certificate checks are separate. To reproduce trial 1046 (zero-based) run `sh reproduce.sh` with g++ available. This writes moves, seed and found.bin locally. None of the checks require this step.

The random trial family is sufficient for a witness, not a restriction of the lower bound. No exhaustive tensor of every expanded position was allocated. The expansion uses exact local substitutions proved for all tiles, including those with nontrivial stabilizers.

Blunderbust's original files were not changed. This directory is a separate experiment.

## Research history and additional checks

- [Earlier construction](earlier/README.md) preserves the initial interval bounds and batch experiments. Run `sh earlier/check.sh` to replay them. Its modules and input data are separate from the later construction.
- [Later derivation](Proof.md) gives the proposed exact result for both metrics. Its finite checks do not constitute an independent review of the proof.
- [Additional checks](extra-checks/) use a cubie representation and replay five tile cases. From the repository root, run `sh extra-checks/run.sh certificate.txt` with Python 3, NumPy, GNU grep and g++ available. Run this in a clean checkout because the script removes temporary files matching `extra-checks/t*.bin` and `extra-checks/walk`.
