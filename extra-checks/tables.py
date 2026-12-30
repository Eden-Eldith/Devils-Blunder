import sys
from pathlib import Path
src=Path(__file__).with_name('cubie_check.py').read_text().split('# ---- layers')[0]
exec(src)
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
dump(0,0,'t0.bin')
if len(w_) == 162:
    # No order-five root here. Sample all four signed turns at order three.
    for t in ("U","U'","R","R'"):
        dump(pick(420,t,True),420,"t420"+t.replace("'","inv")+".bin")
else:
    for j in (420,252):
        for f in 'UR':
            dump(pick(j,f),j,f't{j}{f}.bin')
