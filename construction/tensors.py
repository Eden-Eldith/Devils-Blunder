"""Batch every action on every certificate prefix with a sparse permutation tensor."""
if not __debug__:
    raise SystemExit("Verification requires assertions. Remove -O or PYTHONOPTIMIZE.")
from .cube import *
from pathlib import Path
from .bb_masks import bitboard_from_squares as bits
import numpy as np
tokens=[f+s for f in faces for s in ('',"'")]+[f+'2' for f in faces]
T=np.array([[(p**(-a))(i) for i in range(54)] for p in ops for a in (1,-1)]
           +[[(p**2)(i) for i in range(54)] for p in ops],np.uint8)
def mul(a,b):return np.take_along_axis(a,b,axis=-1)
def prefixes(w):
    x=T[w]
    k=1
    while k<len(w):
        x[k:]=mul(x[:-k],x[k:]);k*=2
    return x
if __name__=='__main__':
    import hashlib, sys
    dense=np.eye(54,dtype=np.uint8)[T].reshape(18,6,9,6,9)
    assert np.all(dense.sum((1,2))==1) and np.all(dense.sum((3,4))==1)
    assert all(bits(np.flatnonzero(a!=np.arange(54)).tolist()).bit_count()==20 for a in T)
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else Path(__file__).resolve().parents[1] / 'certificate.txt'
    w=np.array([tokens.index(t) for t in path.read_text().split()])
    p=prefixes(w)
    before=np.roll(p,1,axis=0);before[0]=np.arange(54)
    successors=before[:,T]
    assert np.array_equal(successors[np.arange(len(p)),w],p)
    for i in range(6):
        assert np.array_equal(successors[:,2*i,T[2*i+1]],before)
        assert np.array_equal(successors[:,2*i,T[2*i]],successors[:,12+i])
    print('T',dense.shape,'all prefix successors',successors.shape)
    print('final forward permutation',np.argsort(p[-1]).tolist())
    print('successor tensor sha256',hashlib.sha256(successors.tobytes()).hexdigest())
