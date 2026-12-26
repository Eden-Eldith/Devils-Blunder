from cube import *
import numpy as np
from math import gcd
A=Group(U,R,D,L)
assert A.order()*2048==G.order()
for a,b in product((1,-1),repeat=2):
    for p in (U,R):assert Group(U**a*R**b,p**2).order()*2==K.order()
E=[i for i,(x,n) in enumerate(S) if sum(map(abs,x))==2 and (n[1] or (x[1]==0 and n[2]))]
other=[next(j for j,(x,n) in enumerate(S) if x==S[i][0] and i!=j) for i in E]
assert all({p(i) for i in E}==set(E) for p in (U,R,D,L))
masks={frozenset(E[j] if i>>j&1 else other[j] for j in range(12)) for i in range(4096) if i.bit_count()%2==0}
def act(p,s):return frozenset(p(i) for i in s)
def orbits(p):
    seen={}
    for s in sorted(masks,key=sorted):
        if s in seen:continue
        x=s
        while x not in seen:
            assert x in masks
            seen[x]=s;x=act(p,x)
        assert x==s
    return seen
if __name__=='__main__':
    from collections import Counter
    lengths=Counter(Counter(orbits(h).values()).values())
    print(lengths)
