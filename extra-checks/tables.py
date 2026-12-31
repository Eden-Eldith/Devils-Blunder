from pathlib import Path
from cubie_check import (w, C, EK, roots, mul, inv, pw, h, I, fc, fe, cor,
                         par, M, cm, em, ec, order, inK)
import numpy as np
w_=w
Cl=sorted(C);Ci={c:i for i,c in enumerate(Cl)};El=sorted(EK);Ei={e:i for i,e in enumerate(El)}
nC,nE=len(Cl),len(El)
def dump(i,j,fn):
    x=roots[i]; s=mul(mul(inv(x),pw(h,j)),x) if j else I
    # s in K, exact:
    assert all(s[0][q]==q and s[1][q]==0 for q in fc) and all(s[2][q]==q for q in fe) and s[3]==I[3] and cor(s) in C and par(s[0])==par(s[2])
    a=[]
    for g in(M['U'],pw(M['U'],3),M['R'],pw(M['R'],3)):
        a+= [Ci[cm(c,cor(g))] for c in Cl]; a+=[Ei[em(e,g[2])] for e in El]
    a+=[Ci[cm(cor(s),c)] for c in Cl]; a+=[Ei[em(s[2],e)] for e in El]
    a+=[par(c[0]) for c in Cl]; a+=[par(e) for e in El]
    tok=w_[2*i]; t={'U':0,"U'":1,'R':2,"R'":3}[tok]
    np.array([nC,nE,Ci[ec],Ei[I[2]],order(s),t]+a,np.int32).tofile(fn); print(fn,'tile',i,'first turn',tok,'self-symmetry order',order(s))
def pick(j,face,signed=False):
    for i,x in enumerate(roots):
        if (w_[2*i] if signed else w_[2*i][0])!=face:continue
        s=mul(mul(inv(x),pw(h,j)),x)
        if inK(s):return i
# Select by the actual stabiliser. Equal seed lengths can have different
# first-tile symmetries and different sets of orders.
root = Path(__file__).resolve().parents[1]
original = root/"controller/result/certificate.txt"
if any(f.is_file() and w_ == f.read_text().split() for f in
       (root/"certificate.txt",root/"algebra/result/certificate.txt")):
    dump(0,0,'t0.bin')
    for j in (420,252):
        for f in 'UR':
            dump(pick(j,f),j,f't{j}{f}.bin')
elif original.is_file() and w_ == original.read_text().split():
    dump(0,0,'t0.bin')
    for t in ("U","U'","R","R'"):
        dump(pick(420,t,True),420,"t420"+t.replace("'","inv")+".bin")
else:
    cases = set()
    powers = [(j,pw(h,j)) for j in range(1,1261) if 1260%j==0]
    for i,x in enumerate(roots):
        for j,y in powers:
            s = mul(mul(inv(x),y),x)
            if inK(s):
                break
        key = (s,w_[2*i])
        if key not in cases:
            dump(i,j,f't{len(cases)}.bin')
            cases.add(key)
        if len(cases)==5:
            break
    assert len(cases)==5
