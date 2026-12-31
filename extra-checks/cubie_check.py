"""From-scratch check. Cubie model (pieces+orientations), no sympy, no stickers.
Structure used instead of Schreier-Sims:
  A=<U,R,D,L> : cosets xA are read off the 12 edge flips (F/B-flip convention)
  K=<U,R>     : 6 corners x 7 edges; corner part enumerated by BFS, edges = S7, parities tied."""
if not __debug__:
    raise SystemExit("Verification requires assertions. Remove -O or PYTHONOPTIMIZE.")
import sys, numpy as np
from math import gcd
from collections import Counter
# corners URF UFL ULB UBR DFR DLF DBL DRB ; edges UR UF UL UB DR DF DL DB FR FL BL BR  (Kociemba)
M={
'U':([3,0,1,2,4,5,6,7],[0]*8,[3,0,1,2,4,5,6,7,8,9,10,11],[0]*12),
'R':([4,1,2,0,7,5,6,3],[2,0,0,1,1,0,0,2],[8,1,2,3,11,5,6,7,4,9,10,0],[0]*12),
'F':([1,5,2,3,0,4,6,7],[1,2,0,0,2,1,0,0],[0,9,2,3,4,8,6,7,1,5,10,11],[0,1,0,0,0,1,0,0,1,1,0,0]),
'D':([0,1,2,3,5,6,7,4],[0]*8,[0,1,2,3,5,6,7,4,8,9,10,11],[0]*12),
'L':([0,2,6,3,4,1,5,7],[0,1,2,0,0,2,1,0],[0,1,10,3,4,5,9,7,8,2,6,11],[0]*12),
'B':([0,1,3,7,4,5,2,6],[0,0,1,2,0,0,2,1],[0,1,2,11,4,5,6,10,8,9,3,7],[0,0,0,1,0,0,0,1,0,0,1,1])}
M={k:tuple(tuple(x) for x in v) for k,v in M.items()}
def mul(a,b): # a then b
    return (tuple(a[0][i] for i in b[0]), tuple((a[1][i]+o)%3 for i,o in zip(b[0],b[1])),
            tuple(a[2][i] for i in b[2]), tuple((a[3][i]+o)%2 for i,o in zip(b[2],b[3])))
I=(tuple(range(8)),(0,)*8,tuple(range(12)),(0,)*12)
def pw(a,n):
    r=I
    while n:
        if n&1:r=mul(r,a)
        a=mul(a,a);n>>=1
    return r
def inv(a):
    cp=[0]*8;co=[0]*8;ep=[0]*12;eo=[0]*12
    for i in range(8):cp[a[0][i]]=i;co[a[0][i]]=-a[1][i]%3
    for i in range(12):ep[a[2][i]]=i;eo[a[2][i]]=a[3][i]
    return tuple(map(tuple,(cp,co,ep,eo)))
for k in M: assert pw(M[k],4)==I and pw(M[k],2)!=I
# commuting opposite faces, and the famous order-1260 element as model sanity: R U2 D' B D'
assert all(mul(M[a],M[b])==mul(M[b],M[a]) for a,b in ('UD','LR','FB'))
g=I
for m,n in (('R',1),('U',2),('D',3),('B',1),('D',3)): g=mul(g,pw(M[m],n))
def order(a):
    n=1;x=a
    while x!=I:x=mul(x,a);n+=1
    return n
assert order(g)==1260; assert order(mul(M['R'],M['U']))==105
from pathlib import Path
if len(sys.argv) < 2:
    raise SystemExit("Usage: python extra-checks/cubie_check.py certificate.txt")
w = Path(sys.argv[1]).read_text(encoding="ascii").split()
assert len(w) > 0 and len(w) % 2 == 0
mv={f+s:(pw(M[f],3) if s else M[f]) for f in M for s in("","'")}
roots=[];h=I
for i,t in enumerate(w):
    assert t[0] in('FBDL' if i%2 else 'UR')
    if i%2==0:roots.append(h)
    h=mul(h,mv[t])
assert order(h) == 1260
print('order of h',order(h))
def par(p):return sum(p[i]>p[j] for i in range(len(p)) for j in range(i+1,len(p)))%2
assert par(h[0]) == par(h[2]) == 0
half = pw(h, 630)
def moved(slots, orientations):
    return sum(i != j or t != 0 for i, (j,t) in enumerate(zip(slots, orientations)))
assert 3*moved(*half[:2]) + 2*moved(*half[2:]) != 20
# ---- K structure
kc=[0,1,2,3,4,7]; fc=[5,6]; ke=[0,1,2,3,4,8,11]; fe=[5,6,7,9,10]
def cor(a):return (a[0],a[1])
def cm(a,b):return (tuple(a[0][i] for i in b[0]),tuple((a[1][i]+o)%3 for i,o in zip(b[0],b[1])))
def bfs(gens,mu,e):
    s={e};q=[e]
    for a in q:
        for g in gens:
            b=mu(a,g)
            if b not in s:s.add(b);q.append(b)
    return s
ec=cor(I);CU,CR=cor(M['U']),cor(M['R'])
C=bfs([CU,CR],cm,ec); em=lambda a,b:tuple(a[i] for i in b)
EK=bfs([M['U'][2],M['R'][2]],em,I[2])
assert all(M[m][3]==I[3] for m in 'URDL')
assert (len(C), len(EK)) == (29160, 5040)
print('corner part',len(C),'edge part',len(EK),'|K|=',len(C)*len(EK)//2)
def cpow(a,n):
    r=ec
    for _ in range(n):r=cm(r,a)
    return r
def epow(a,n):
    r=I[2]
    for _ in range(n):r=em(r,a)
    return r
Cp={c for c in C if par(c[0])==0}
for a in(1,3):
  for b in(1,3):
    for F in 'UR':
      ur=mul(pw(M['U'],a),pw(M['R'],b))
      square=pw(M[F],2)
      assert bfs([cor(ur),cor(square)],cm,ec)==Cp
      # Kill the corner projection. Both the resulting pure edge element
      # and its conjugate belong to the generated group. Together they
      # generate A7, so the two coordinates can be chosen independently.
      pure=pw(ur,len(Cp))
      conj=mul(mul(square,pure),square)
      assert cor(pure)==cor(conj)==ec and pure[3]==conj[3]==I[3]
      assert len(bfs([pure[2],conj[2]],em,I[2]))==2520
# perfect? commutator subgroup of corner part, closed under conjugation
def cinv(a):
    v=inv((a[0],a[1],I[2],I[3]));return (v[0],v[1])
g1,g2=cm(CU,CR),cpow(CU,2)
gens=[cm(cm(cinv(g1),cinv(g2)),cm(g1,g2))]
while True:
    D=bfs(gens,cm,ec);new=[c for d in gens for g in(g1,g2) if (c:=cm(cm(cinv(g),d),g)) not in D]
    if not new:break
    gens.append(new[0])
assert D == Cp
print('corner K+',len(Cp),'its commutator subgroup',len(D),'(edge part A7 is perfect)')
def inK(a):
    return all(a[0][i]==i and a[1][i]==0 for i in fc) and all(a[2][i]==i for i in fe) and a[3]==I[3] and cor(a) in C and par(a[0])==par(a[2])
# ---- layers: coset xA <-> flips indexed by PIECE
def flip(a):
    r=[0]*12
    for i in range(12):r[a[2][i]]=a[3][i]
    return tuple(r)
# (h x): piece h2[p] gets flip_x[p]+h3[p]
def act(v):
    r=[0]*12
    for p in range(12):r[h[2][p]]=(v[p]+h[3][p])%2
    return tuple(r)


def check_layers_and_tiles():
    assert all(act(flip(x))==flip(mul(h,x)) for x in roots)
    from itertools import product
    lab={};n=0
    for v in product((0,1),repeat=12):
        if sum(v)%2 or v in lab:continue
        while v not in lab:lab[v]=n;v=act(v)
        n+=1
    c=Counter(lab[flip(x)] for x in roots)
    assert len(lab) == 2048 and n == len(c) == 80
    print('flip patterns',len(lab),'layers',n,'touched',len(c),'min/max',min(c.values()),max(c.values()))
    # ---- tiles: x_v = h^j x_i k. K leaves slots fc, fe alone, so contents of those slots must agree.
    key={}
    for i,x in enumerate(roots):
        key.setdefault((tuple((x[0][s],x[1][s]) for s in fc),tuple((x[2][s],x[3][s]) for s in fe)),[]).append(i)
    tests=diff=0;selfsym=set();hj=I
    for j in range(1260):
        a,b,c_,d=hj
        for (kc_,ke_),ids in key.items():
            k2=(tuple((a[p],(b[p]+o)%3) for p,o in kc_),tuple((c_[p],(d[p]+o)%2) for p,o in ke_))
            for v in key.get(k2,()):
                for i in ids:
                    if v==i and j==0:continue
                    tests+=1
                    if inK(mul(inv(mul(hj,roots[i])),roots[v])):

                        if i==v:selfsym.add(i)
                        else:diff+=1;print('COLLISION',i,v,j)
        hj=mul(hj,h)
    print('near misses tested',tests,'| two seed entries sharing a tile:',diff,'| tiles with self-symmetry:',len(selfsym))
    assert diff==0
    from math import factorial as f
    G=f(8)*3**7*f(12)*2**11//2;print('|G|/1260 =',G//1260,G%1260)


if __name__=="__main__":
    check_layers_and_tiles()
