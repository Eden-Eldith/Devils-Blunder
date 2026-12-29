from cube import *
from fractions import Fraction as Q
from math import gcd,comb
from collections import Counter
# For a length-k cubie cycle: choose net twist/flip, not individual stickers.
def types(n,m,start=1):
    if not n:yield (0,0,1);return
    for k in range(start,n+1):
        for parity,twist,order in types(n-k,m,k):
            for t in range(m):
                yield ((parity+k-1)%2,(twist+t)%m,lcm(order,k*m//gcd(t,m)))
def orders(n,m):return {(p,o) for p,t,o in types(n,m) if not t}
ab={(p,lcm(c,e)) for p,c in orders(8,3) for q,e in orders(12,2) if p==q}
print('max order by parity', [max(o for q,o in ab if q==p) for p in (0,1)])
assert max(o for p,o in ab)==h.order()==1260
assert G.order()==43252003274489856000 and K.order()==73483200
assert Group(U*R,U**2,R**2).order()*2==K.order()
def projection(t):
    ids=sorted(set(x for x,n in S if sum(map(abs,x))==t))
    def pr(p):return P([ids.index(S[p(next(i for i,(y,n) in enumerate(S) if y==x))][0]) for x in ids])
    return pr,Group(pr(U),pr(R))
pc,C=projection(3);pe,E=projection(2)
counts=Counter(tuple(sorted(map(len,g.cyclic_form))) for g in C.generate_schreier_sims())
print('K corner types',counts)
assert C.order()==120 and E.order()==5040 and counts[(5,)]==24 and not counts[(3,)]
assert K.order()==C.order()*E.order()*3**5//2
assert (pc(h).order(),pe(h).order())==(15,14)
assert (h**630).cycle_structure=={2:2,1:50} and pe(h**630).is_identity
assert all(sum(map(abs,S[i][0]))==2 for i in (h**630).support())
assert (h**420).cycle_structure=={3:3,1:45} and pc(h**420).is_identity
print('h^420 twists', (h**420).cyclic_form)
assert (U*R).order()==105
