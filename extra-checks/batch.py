"""Generate exact walker inputs and a partition of the seed in first-use order."""
import sys
from pathlib import Path
from collections import Counter
import numpy as np

if not __debug__:
    raise SystemExit("Assertions must be enabled")
# Run the full cubie checker on argv[1] before building the walk inputs.
from cubie_check import (h, I, roots, w, inv, mul, pw, inK, order, fe,
                         C, EK, M, ec, cm, cor, em, par, check_layers_and_tiles)

check_layers_and_tiles()

out = Path(sys.argv[2])
assert len(roots) * 2 == len(w) and order(h) == 1260
powers = [(j, pw(h, j)) for j in range(1,1261) if 1260 % j == 0]
groups = {}
for i, x in enumerate(roots):
    xi = inv(x)
    # The stabilising exponents form a subgroup of Z/1260. Its least
    # positive generator divides 1260, including 1260 for the trivial case.
    for j, y in powers:
        if any(y[2][x[2][q]] != x[2][q] for q in fe):
            continue  # K fixes these edge slots
        s = mul(mul(xi, y), x)
        if inK(s):
            break
    else:
        raise AssertionError(i)
    assert s[2:] == I[2:] and order(s) == 1260 // j
    groups.setdefault((s, w[2*i]), []).append(i)

corners, edges = sorted(C), sorted(EK)
ci = {c:i for i,c in enumerate(corners)}
ei = {e:i for i,e in enumerate(edges)}
turns = ['U', "U'", 'R', "R'"]
right = []
for t in turns:
    g = pw(M[t[0]], 1 if len(t)==1 else 3)
    right.extend(ci[cm(c, cor(g))] for c in corners)
    right.extend(ei[em(e, g[2])] for e in edges)
parity = [par(c[0]) for c in corners] + [par(e) for e in edges]
common = [len(ci), len(ei), ci[ec], ei[I[2]]]
# These are the exact int32 fields of tables.py. Compare entire byte strings.
inputs = {}
left = {}
for (s, t), ids in groups.items():
    if s not in left:
        left[s] = [ci[cm(cor(s), c)] for c in corners] + list(range(len(edges)))
    data = common + [order(s), turns.index(t)] + right + left[s] + parity
    raw = np.asarray(data, dtype=np.int32).tobytes()
    assert raw not in inputs
    inputs[raw] = ids
    (out / f'{len(inputs)-1}.bin').write_bytes(raw)
assert len(inputs) == len(groups) > 0  # Reference counts are specific to the word.
assert sorted(i for ids in inputs.values() for i in ids) == list(range(len(roots)))
with (out/'tiles.csv').open('w') as f:
    print('case,order,turn,count,seed_tiles_zero_based', file=f)
    for k, ((s,t),ids) in enumerate(groups.items()):
        print(k,order(s),t,len(ids),' '.join(map(str,ids)),sep=',',file=f)
print('Cases by order', sorted(Counter(order(s) for s,t in groups).items()))
