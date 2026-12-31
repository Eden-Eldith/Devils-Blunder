"""Independent checker: explicit disjoint cycles, no geometric move builder.
Computes every possible exponent on all supplied roots; K membership by BSGS.
Run without -O. Products are read left to right."""
if not __debug__:
    raise SystemExit("Verification requires assertions. Remove -O or PYTHONOPTIMIZE.")
from sympy.combinatorics import Permutation as P, PermutationGroup as Group
from pathlib import Path
from collections import Counter
from itertools import product
import numpy as np
from math import lcm,gcd
CYCLES=[
[[0,2,8,6],[1,5,7,3],[9,18,36,45],[10,19,37,46],[11,20,38,47]],
[[2,51,29,20],[5,48,32,23],[8,45,35,26],[9,11,17,15],[10,14,16,12]],
[[6,9,29,44],[7,12,28,41],[8,15,27,38],[18,20,26,24],[19,23,25,21]],
[[15,51,42,24],[16,52,43,25],[17,53,44,26],[27,29,35,33],[28,32,34,30]],
[[0,18,27,53],[3,21,30,50],[6,24,33,47],[36,38,44,42],[37,41,43,39]],
[[0,42,35,11],[1,39,34,14],[2,36,33,17],[45,47,53,51],[46,50,52,48]]]
U,R,F,D,L,B=ops=[P(c,size=54) for c in CYCLES]
K=Group(U,R);A=Group(U,R,D,L);G=Group(*ops)
assert G.order()==43252003274489856000 and K.order()==73483200
assert G.order()==2048*A.order()
E=[1,3,5,7,21,23,28,30,32,34,48,50]
assert all(set(E)=={p(i) for i in E} for p in [U,R,D,L])
def act(x,s):return tuple(sorted(x[i] for i in s))
def closure(start,gens):
    todo=[start];seen={start}
    for a in todo:
        for g in gens:
            b=act(g,a)
            if b not in seen:todo.append(b);seen.add(b)
    return seen
states=closure(tuple(E),[p.array_form for p in ops])
assert len(states)==2048
Q=Group(U*R,R**2)
assert Q.order()*2==K.order() and Q.derived_subgroup().order()==Q.order()
for a,b in product((1,-1),repeat=2):
    for m in [R,U]:
        assert Group(U**a*R**b,m**2).order()==Q.order()
print('group orders G, A, K, K+, [K+,K+]',G.order(),A.order(),K.order(),Q.order(),Q.derived_subgroup().order())
# Bounded recurrence for the order spectrum: a cycle contributes one parity,
# one orientation residue, and a factor in the lcm.
def spectrum(n,m):
    S=[{(0,0,1)}]
    for size in range(1,n+1):
        S.append({((p+k-1)%2,(t+j)%m,lcm(v,k*m//gcd(m,j))) for k in range(1,size+1)
            for p,t,v in S[size-k] for j in range(m)})
    return [(p,v) for p,t,v in S[-1] if not t]
maximum=max(lcm(i,j) for p,i in spectrum(8,3) for q,j in spectrum(12,2) if p==q)
assert maximum==1260
print('maximum order upper bound',maximum)

moves={f+s:p**e for f,p in zip('URFDLB',ops) for s,e in [('',1),("'",-1)]}


class TileCollision(AssertionError):
    """Two distinct seed roots reach the same tile."""


def verify(word, *, reference=False, emit=print):
    """Check the paired seed hypotheses. Pin involution data only on reference runs."""
    assert len(word) > 0 and len(word)%2 == 0
    root=[];h=P(53)
    for i,t in enumerate(word):
        if not i%2:root.append(h)
        assert t[0] in ('FBDL' if i%2 else 'UR')
        assert t in moves
        h=h*moves[t]
    assert h.order()==1260
    if reference:  # The original 15,600-turn file only.
        assert len(word)==15600 and (h**630).cycle_structure == {2:2,1:50}
    assert len((h**630).support()) != 20
    emit('seed order',h.order(),'involution',(h**630).cyclic_form)
    by_layer={}
    for st in sorted(states):
        if st in by_layer:continue
        for t in closure(st,[h.array_form]):by_layer[t]=st
    used=Counter(by_layer[act((~p).array_form,E)] for p in root)
    assert set(used)==set(by_layer.values()) and len(used)==80
    emit('layers total and touched',len(set(by_layer.values())),len(used),'roots per layer range',min(used.values()),max(used.values()))
    # If h^j x K = y K, then (h^j x)^-1 and y^-1 agree at
    # every sticker position fixed by K. Check this necessary condition in
    # batches, then test the exact remaining condition (h^j x)^-1 y in K.
    J=[i for i in range(54) if U(i)==R(i)==i and i%9!=4]
    fixed=np.array([[(~x)(i) for i in J] for x in root],np.uint8)
    def records(a):return np.ascontiguousarray(a).view(f'V{len(J)}').ravel()
    keys=records(fixed);idx=keys.argsort();keys=keys[idx]
    pows=np.array([(h**(-j)).array_form for j in range(1260)],np.uint8)
    tested=collisions=0
    for k in range(0,1260,20):
        match=records(pows[k:k+20,None,:][:,0,fixed])
        lo=np.searchsorted(keys,match);hi=np.searchsorted(keys,match,'right')
        for q in np.flatnonzero(hi>lo):
            offset,i=divmod(int(q),len(root))
            for v in idx[lo[q]:hi[q]]:
                if v<=i:continue
                tested+=1
                g=~(h**(k+offset)*root[i])*root[v]
                assert all(g(t)==t for t in J)
                if K.contains(g):collisions+=1;emit('COLLISION',i,v,k+offset)
    if collisions:
        raise TileCollision(f"{collisions} ordered root/exponent collisions")
    emit('root/exponent pairs',len(root)*1260,'exact off-diagonal K tests',tested,'collisions',collisions)
    emit('finite certificate checks passed; N =',G.order()//maximum)
    return tested, used, len((h**630).support())


if __name__ == '__main__':
    import sys
    custom = len(sys.argv) == 2
    if len(sys.argv) > 2:
        raise SystemExit('Usage: python independent.py [seed]')
    path = Path(sys.argv[1]) if custom else Path(__file__).with_name('certificate.txt')
    word = path.read_text(encoding='ascii').split()
    if not custom:
        assert len(word)==15600
    verify(word, reference=not custom)
