"""Exhaust a real U,R tile on H\\G, using separate corner and edge tensors."""
from cube import *
import numpy as np
from math import gcd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import breadth_first_order
assert K.contains(h**420)
assert all(not K.contains(h**(1260//p)) for p in [2,5,7])
# 9 cannot occur because h^140 has a lone corner 3-cycle.
assert not K.contains(h**140)
def parts(t):
    ids=[i for i,(x,n) in enumerate(S) if sum(map(abs,x))==t]
    def perm(p): return tuple(ids.index(p(i)) for i in ids)
    u,r,z=map(perm,[U,R,h**420])
    def mul(a,b): return tuple(b[i] for i in a)
    def canon(a):return min(a,mul(z,a),mul(z,mul(z,a)))
    rows=[canon(tuple(range(len(ids))))]; seen={rows[0]:0}; parity=[0]
    for i,a in enumerate(rows):
        for b in (u,r):
            w=canon(mul(a,b))
            if w not in seen:
                seen[w]=len(rows);rows.append(w);parity.append(1-parity[i])
            assert parity[seen[w]]!=parity[i]
    even=[a for i,a in enumerate(rows) if parity[i]==0]
    ix={a:i for i,a in enumerate(even)}
    return [np.array([ix[canon(mul(a,b))] for a in even],dtype=np.int32)
            for b in [mul(u,r),mul(u,u),mul(r,r)]]
C,E=parts(3),parts(2)
n,m=len(C[0]),len(E[0])
print('even factors',n,m,flush=True)
def joint(k):return (C[k][:,None]*m+E[k]).ravel()
# Each even position represents the pair x, xU. Contract the alternating cycles.
step=joint(0)
labels=np.full(n*m,-1,np.int32)
count=0
for i in range(n*m):
    if labels[i]>=0: continue
    j=i
    while labels[j]<0:
        labels[j]=count;j=step[j]
    assert j==i
    count+=1
print('initial cycles',count,flush=True)
# Rule-derived switch tensor. A square is eligible only across different cycles.
# Pull one witness per newly reached cycle, then replay the chosen switches.
A=csr_matrix((np.ones(2*n*m,np.int32),(np.tile(labels,2),
    np.concatenate([labels[joint(k)] for k in (1,2)]))),shape=(count,count))
order,parent=breadth_first_order(A,0,directed=True)
assert len(order)==count
del A
witness=np.full(count,-1,np.int32)
for k in (1,2):
    s=joint(k)
    x=np.flatnonzero(labels[s]==parent[labels])
    witness[labels[x]]=x+(k-1)*n*m
assert (witness[1:]>=0).all()
# Odd vertices indexed by xU. Starting matchings U and inverse R.
# Opposite-edge switching swaps destinations of two even vertices.
M=[np.arange(n*m,dtype=np.int32),np.argsort(step).astype(np.int32)]
for k in (1,2):
    x=witness[1:];x=x[x//(n*m)==k-1]%(n*m);y=joint(k)[x]
    assert len(np.unique(np.r_[x,y]))==2*len(x)
    a=M[k-1];a[x],a[y]=a[y],a[x]
    print('UR'[k-1],'switches',len(x))
succ=np.argsort(M[1]).astype(np.int32)[M[0]]
j=0
for i in range(n*m):
    j=succ[j]
    if j==0: break
assert i+1==n*m==12247200
print('single quotient cycle, vertices',2*(i+1))
