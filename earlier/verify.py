from outer import *
from pathlib import Path
from collections import Counter
seq=Path(__file__).with_name('path.txt').read_text().split()
assert len(seq)==158
o=orbits(h)
assert Counter(Counter(o.values()).values())=={28:72,4:8}
p=P(53)
seen=set()
for j in range(80):
    key=o[act(~p,E)]
    assert key not in seen
    seen.add(key)
    if j==79: break
    for t,letters in zip(seq[2*j:2*j+2],['URDL','FB']):
        assert t[0] in letters and t[1:] in ('',"'")
        p=p*ops[faces.index(t[0])]**(1 if len(t)==1 else -1)
assert len(seen)==len(set(o.values()))==80
# Last tile may be cut at any desired A edge.
p=p*U
N=int(G.order())//1260
print('Outer path verified:',len(seen),'distinct layers, 79 bridges')
print('Quotient path length',N-1)
print('QTM interval',N,N+24,'HTM interval',N,N+19)
