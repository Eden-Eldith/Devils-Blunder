"""Shared cube fit. k_round_backup below is the supplied loop with three address changes."""
from pathlib import Path
import sys
import inspect

import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'controller'))
from blunderbust import winning


def fit(masks, graph, d):
    # Mismatch bits, squared weight and five statistics of one-step neighbours.
    bits = (masks[:,None] >> np.arange(12)) & 1
    weight = bits.sum(1)
    adj = weight[graph]
    design = np.column_stack([bits, weight**2, adj.min(0), adj.max(0), adj.std(0),
                              (adj<weight).sum(0), (adj==weight).sum(0)])
    n = len(d)
    assert masks[0] == d[0] == 0 and np.all(d[1:]>0)
    assert np.array_equal(d[1:], 1 + d[graph[:,1:]].min(0))
    y = np.ones(n,bool)
    z = ~y
    R = dict(DTM_b=d, legal_b=y, LwK=[y]*len(graph)+[z]*(64-len(graph)),
             LwX=[z]*64, Lb=[y]+[z]*63, Lb_cap=[z]*64)
    pred,w,r2 = winning.fit_ols(R,design,range(design.shape[1]))
    pred[0] = 0
    q = backup(R,pred,z,graph)
    for prev,nxt in zip(q,q[1:]):
        assert nxt[0]==0
        np.testing.assert_allclose(nxt[1:],1+prev[graph[:,1:]].min(0),rtol=0,atol=1e-12)
    # A full diameter of backups must recover exact distances from this
    # nonnegative estimate. Use only 0 and 2 for the fitted policies.
    np.testing.assert_allclose(q[-1],d,atol=1e-12,rtol=0)
    return np.array(q),w,r2


def backup(R,pred,z,graph):
    N3 = len(pred)
    _IDX3 = np.arange(N3)
    DRAW_COST = winning.DRAW_COST
    dest = list(graph)+[_IDX3]*(64-len(graph))
    return cube_backup(R,pred,z,z,int(R["DTM_b"].max()),N3,_IDX3,DRAW_COST,dest)


def check_adaptation():
    src = inspect.getsource(winning.k_round_backup)
    expected = src[src.index("    mated ="):]
    for old,new in (("(t * 4096 + rest)","dest[t]"),
                    ("(_WK3 * 4096 + t * 64 + _BK3)","_IDX3"),
                    ("(bk_base + t)","_IDX3")):
        assert expected.count(old)==1
        expected = expected.replace(old,new)
    assert inspect.getsource(cube_backup).split("\n",1)[1] == expected


# P. C. O'Brien, Blunderbust (MIT). The original lives in controller/blunderbust.
def cube_backup(R,vb0,hang,stale,max_k,N3,_IDX3,DRAW_COST,dest):
    mated = R["DTM_b"] == 0
    vb = np.where(mated, 0.0, np.where(hang | stale, DRAW_COST, vb0)).astype(np.float64)
    out = [vb.copy()]
    rest = _IDX3 % 4096
    bk_base = (_IDX3 // 64) * 64
    for _ in range(max_k):
        vw = np.full(N3, np.inf, dtype=np.float64)
        for t in range(64):
            m = R["LwK"][t]
            vw[m] = np.minimum(vw[m], vb[dest[t][m]])
            m = R["LwX"][t]
            vw[m] = np.minimum(vw[m], vb[_IDX3[m]])
        vw = 1.0 + vw
        vbn = np.full(N3, -np.inf, dtype=np.float64)
        for t in range(64):
            m = R["Lb"][t]
            vbn[m] = np.maximum(vbn[m], vw[_IDX3[m]])
            m = R["Lb_cap"][t]
            vbn[m] = DRAW_COST
        vbn = np.where(mated, 0.0, np.where(stale, DRAW_COST, vbn))
        vbn[~R["legal_b"]] = DRAW_COST
        vb = vbn
        out.append(vb.copy())
    return out
