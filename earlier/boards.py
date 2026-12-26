"""B_S(2) on the six boards. Check each turn as a 6x9x6x9 tensor."""
from cube import *
import numpy as np
from bb_masks import bitboard_from_squares as bits, squares_from_bitboard as squares
def tensor(p):
    t=np.zeros((6,9,6,9),dtype=np.int8)
    for i in range(54):
        t[divmod(p(i),9)+divmod(i,9)]=1
    return t
for i,p in enumerate(ops):
    t=tensor(p)
    assert (t.sum(axis=(0,1))==1).all() and (t.sum(axis=(2,3))==1).all()
    support=bits(p.support())
    assert support.bit_count()==20
    assert all(p(9*j+4)==9*j+4 for j in range(6))
    b=np.arange(54).reshape(6,9)
    for j in range(4):
        b=np.einsum('abcd,cd->ab',t,b)
        for k in range(6):
            moved=bits(np.flatnonzero(b.ravel()//9==k).tolist())
            assert squares(moved)==sorted((p**(j+1))(x) for x in range(9*k,9*k+9))
    assert np.array_equal(b.ravel(),np.arange(54))
print('6 board tensors passed, 144 Blunderbust colour-mask checks')
