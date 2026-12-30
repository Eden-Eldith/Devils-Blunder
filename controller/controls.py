"""Repeat the controller decisions with one intervention at a time."""
from unittest.mock import patch
from pathlib import Path
from itertools import zip_longest
import csv
import sys
import numpy as np
import model
from model import PAIRS, Planning, DualDomainSequenceCache, prefix, objective, signed_edges

if not __debug__:
    raise SystemExit('Enable assertions')

plans, ops = signed_edges()
goal, q = objective(12, ops)
trial = 12
base = Planning(ops)
w, rows, used = prefix(base, trial, 55, goal)
folder = Path(sys.argv[1])
tokens = (folder/'certificate.txt').read_text().split()
record = list(csv.DictReader((folder/'decisions.csv').open()))
assert [t for r in record for t in r['turns'].split()] == tokens
assert [t for i in w for t in PAIRS[i]] == tokens[:110]
assert all(int(r['options']) > int(r['minima']) for r in record[:49])
assert all(int(r['options']) == 1 for r in record[49:])
options = list(csv.DictReader((folder/'options.csv').open()))
start = 1
for row in record:
    group = [r for r in options if int(r['first_pair'])==start]
    best = min(float(r['Q']) for r in group)
    assert len(group)==int(row['options'])
    assert sum(float(r['Q'])==best for r in group)==int(row['minima'])
    chosen, = [r for r in group if int(r['chosen'])]
    assert chosen['turns']==row['turns'] and best==float(chosen['Q'])==float(row['Q'])
    start += len(row['turns'].split())//2
    assert start==1+int(row['through_pair'])
assert start==82 and len(options)==628
for row in record+options:
    feats = [int(row[f]) for f in ['mob','chk','cen','kk','box']]
    assert 32*float(row['Q']) == 151 + sum(a*b for a,b in zip(feats,[6,-5,-1,2,1]))
d = base.d
assert d[0] == 0
for r in base.nodes[1:]:
    assert d[r] == 1 + min(d[base.step[r]])
    for plan in base.cache.buckets[r].plans:
        x = r
        for k in plan:
            x = base.step[x,k]
        assert d[x] == d[r]-len(plan)
assert sum(len(b.plans) for b in base.cache.buckets) == 45012
assert len(record)==74 and len(tokens)==162
print('Distance recurrence checked on all 1024 legal masks. All 45012 cached plans descend.')
print('All 162 turns reconstructed from the 74 decisions. Q narrowed 49 choices, 25 forced steps.')


def compare(name, work, expected_same=False):
    result = prefix(work, trial, 55, goal)
    other = [k for row in work.trace for k in row[4]]
    first = next((i for i,(a,b) in enumerate(zip_longest(w,other),1) if a!=b),None)
    assert (first is None) == expected_same
    print(name, '| pairs emitted', len(other), '| eligible prefix', bool(result),
          '| first difference', first, '| opening', ' '.join(t for k in other[:2] for t in PAIRS[k]) or '(none)')


with patch.object(model.bb,'eval_small_integer_formula',lambda X,key: np.zeros(len(X))):
    compare('All Q costs equal',base)

# Ablate the fixed point by substituting the lower bound of four flips per pair.
# Retain the same recurrence for building plans and the same Q and cache interface.
def flips(*args):
    return None, np.where(args[2],(model.BITS.sum(1)+3)//4,-1)


with patch.object(model,'solve_pull_cpu',flips):
    compare('Flip bound in place of pull distances',Planning(ops))

screen = DualDomainSequenceCache.query_screened
with patch.object(DualDomainSequenceCache,'query_screened',
                  lambda self,key,L,A: screen(self,key,2,A)):
    compare('Replan after every pair',base)
with patch.object(DualDomainSequenceCache,'query_screened',DualDomainSequenceCache.query_linear):
    compare('Linear lookup of identical plans',base,True)
with patch.object(DualDomainSequenceCache,'query_screened',lambda *args: ([],0)):
    compare('Empty cache',base)
