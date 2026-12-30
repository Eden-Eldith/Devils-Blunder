"""Change one input at the positions reached by the fitted 162-turn policy."""
from collections import Counter
import csv
from pathlib import Path
from unittest.mock import patch

import numpy as np

from paired import policy, tokens, fit, objective, prefix, Planning, signed_edges
from model import DualDomainSequenceCache

if not __debug__:
    raise SystemExit('Enable assertions')

result = Path(__file__).resolve().parent/'result'
_,ops = signed_edges()
work = Planning(ops)
goal,_ = objective(12,ops)
nodes = work.nodes
g = np.searchsorted(nodes,work.step[nodes].T)
q,_,_ = fit(nodes,g,work.d[nodes])
tables = {}
for key, values in [('fit',q[0]),('backup',q[2]),('exact',work.d[nodes])]:
    tables[key] = np.full(4096,np.nan)
    tables[key][nodes] = values

count = Counter()


def trace(options,features,visited,labels,rng):
    args = (options,features,visited,labels)
    # Counterfactuals cannot advance the live tie-breaking stream.
    costs,chosen = policy('backup',work,tables)(*args,rng)
    count.update(decisions=1, alternatives=len(costs)>1, scored=len(costs),
                 first_strictly_worse=int(costs[0]>costs.min()),
                 reduces_set=int(costs.max()>costs.min()),
                 unique_minimum=int((costs==costs.min()).sum()==1))
    for key in ['fit','exact']:
        other,_ = policy(key,work,tables)(*args,np.random.default_rng(0))
        count[key+'_changes_minima'] += int(not np.array_equal(other==other.min(),costs==costs.min()))
        count[key+'_excludes_selection'] += int(other[chosen]>other.min())
    return costs,chosen


w,_,_ = prefix(work,12,55,goal,rank=trace)
assert tokens(w).split()==(result/'backup-162.txt').read_text().split()[:110]
with (result/'backup-options.csv').open() as data:
    assert list(csv.reader(data))[1:]==[[str(pos),tokens(path),str(cost),str(int(chosen))]
        for pos,path,cost,chosen,_ in work.scores]
for k,v in sorted(count.items()):
    print(k,int(v))
print('Prefix cache',dict(work.stats))
rank = policy('backup',work,tables)
with patch.object(DualDomainSequenceCache,'query_screened',DualDomainSequenceCache.query_linear):
    assert prefix(work,12,55,goal,rank=rank)[0]==w
with patch.object(DualDomainSequenceCache,'query_screened',lambda *args:([],0)):
    assert prefix(work,12,55,goal,rank=rank) is None and work.trace==[]
print('Linear lookup preserves all 55 pairs. An empty cache prevents the first move.')
