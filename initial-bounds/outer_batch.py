"""Carry 512 partial paths, evaluate 32 moves per path simultaneously."""
if not __debug__:
    raise SystemExit("Verification requires assertions")
from pathlib import Path
from time import perf_counter
import numpy as np
root=Path(__file__).parent
a=np.fromstring((root/'data').read_text(),sep=' ',dtype=int)
label=a[:4096];perm=a[4096:].reshape(12,12)
# A move followed by either sign of F or B
moves=perm[:8,None,:][:,:,perm[8:]].reshape(32,12)
flip=np.where(perm[8:]!=np.arange(12))[1].reshape(4,4)
flips=perm[:8,flip].reshape(32,4)
s=perf_counter()
rng=np.random.default_rng(23);N=512
ids=np.tile(np.arange(12),(N,1));mask=np.zeros(N,int)
seen=np.zeros((N,80),bool);seen[:,label[0]]=True
path=np.zeros((N,79),int)
for k in range(79):
    targets=mask[:,None]^(1<<ids[:,flips]).sum(2)
    labs=label[targets];assert labs.min()>=0
    eligible=~np.take_along_axis(seen,labs,axis=1)
    score=np.where(eligible,rng.random(labs.shape)+2*(labs>=72),-1)
    rows=np.flatnonzero(eligible.any(1))
    assert len(rows)
    rows=np.resize(rows,N)
    chosen=score.argmax(1)[rows]
    ids=ids[rows[:,None],moves[chosen]]
    mask=targets[rows,chosen]
    seen=seen[rows];seen[np.arange(N),label[mask]]=True
    path=path[rows];path[:,k]=chosen
assert seen.all()
print('80 layers, batched candidate evaluations',N*32*79,'seconds',perf_counter()-s)
def fmt(i):return 'URDLFB'[i//2]+("'" if i%2 else '')
(root/'path.txt').write_text(' '.join(fmt(j) for i in path[0] for j in [i//4,8+i%4])+'\n')
