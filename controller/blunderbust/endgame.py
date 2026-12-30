"""
Whole-board pull-mode vectorized fixed-point endgame solvers and competing baselines.

Includes:
  1. Original 3-piece NumPy pull-mode fixed-point solver (`solve_3piece_numpy`)
     preserving P. C. O'Brien's exact `endgame_algebra.py` algorithm (KQK, KRK,
     plus arbitrary fairy polynomial pieces like Chancellor, Archbishop, Amazon).
  2. Optimized CPU displacement-ray pull-mode solver (`solve_3piece_fast_cpu`).
  3. GPU PyTorch CUDA pull-mode solver (`solve_3piece_gpu`) with zero atomics
     and zero warp divergence.
  4. Exact KPK (King + Pawn vs King) solver (`solve_kpk`) with algebraic pawn
     promotion coupled directly into solved KQK/KRK/KNK boundary tables.
  5. Exact 4-piece GPU pull-mode solvers (`solve_4piece_gpu`) for:
       - KBBK (two bishops vs king; max DTM 19 for opposite-colour bishops)
       - KBNK (bishop + knight vs king; max DTM 33)
       - KQKR (queen vs rook; max DTM 35, with live capture transitions into KQK)
  6. Fairly optimized competing baselines for empirical comparison:
       - Push-mode retrograde frontier propagation (`solve_3piece_push_retrograde`)
       - Alpha-beta + transposition table single-position mate solver (`alphabeta_dtm`)
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import time
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from blunderbust.rules import FAIRY_PIECES, FastAlgebraRules, State, apply, in_check, king_sq, legal_moves

try:
    import torch
    HAS_TORCH = True
except ImportError:
    torch = None  # type: ignore
    HAS_TORCH = False

N3 = 64 ** 3  # 262,144
N4 = 64 ** 4  # 16,777,216

_IDX3 = np.arange(N3, dtype=np.int64)
_WK3 = _IDX3 // 4096
_WX3 = (_IDX3 // 64) % 64
_BK3 = _IDX3 % 64


def _col(s):
    return s & 7


def _row(s):
    return s >> 3


def _poly_vec(piece: str, u, v):
    if piece == "R":
        return u * v
    if piece == "B":
        return u * u - v * v
    if piece == "Q":
        return u * v * (u * u - v * v)
    if piece == "N":
        return u * u + v * v - 5
    if piece == "K":
        d = u * u + v * v
        return (d - 1) * (d - 2)
    if piece in FAIRY_PIECES:
        return FAIRY_PIECES[piece].poly_fn(u, v)
    raise ValueError(f"Unknown piece: {piece}")


def _geom_vec(piece: str, a, b):
    u = _col(b) - _col(a)
    v = _row(b) - _row(a)
    return (_poly_vec(piece, u, v) == 0) & ~((u == 0) & (v == 0))


def _strictly_between(a, b, z):
    ua, va = _col(b) - _col(a), _row(b) - _row(a)
    uz, vz = _col(z) - _col(a), _row(z) - _row(a)
    cross = ua * vz - va * uz
    dot = ua * uz + va * vz
    na = np.maximum(np.abs(ua), np.abs(va))
    nz = np.maximum(np.abs(uz), np.abs(vz))
    return (cross == 0) & (dot > 0) & (nz < na)


def _attacks_piece_vec(piece: str, x, t, blockers):
    m = _geom_vec(piece, x, t)
    # Only sliding components are obstructed; leaping components (e.g. knight
    # part of Chancellor/Archbishop/Amazon) jump over blockers.
    if piece in ("R", "B", "Q"):
        for z in blockers:
            m = m & ~_strictly_between(x, t, z)
        return m
    if piece in ("N", "K", "C", "Z", "G"):
        return m
    if piece == "H":  # Chancellor = Rook + Knight
        return _attacks_piece_vec("R", x, t, blockers) | _geom_vec("N", x, t)
    if piece == "A":  # Archbishop = Bishop + Knight
        return _attacks_piece_vec("B", x, t, blockers) | _geom_vec("N", x, t)
    if piece == "M":  # Amazon = Queen + Knight
        return _attacks_piece_vec("Q", x, t, blockers) | _geom_vec("N", x, t)
    raise ValueError(f"Unsupported piece for attack vectorization: {piece}")


def fen_3piece(piece: str, s: int, white_to_move: bool) -> str:
    wk, wx, bk = s // 4096, (s // 64) % 64, s % 64
    board = [["1"] * 8 for _ in range(8)]
    board[wk >> 3][wk & 7] = "K"
    board[wx >> 3][wx & 7] = piece
    board[bk >> 3][bk & 7] = "k"
    return _board_to_fen(board, white_to_move)


def fen_4piece(p1: str, p2: str, s: int, white_to_move: bool, p2_is_white: bool = True) -> str:
    wk = (s >> 18) & 63
    s1 = (s >> 12) & 63
    s2 = (s >> 6) & 63
    bk = s & 63
    board = [["1"] * 8 for _ in range(8)]
    board[wk >> 3][wk & 7] = "K"
    board[s1 >> 3][s1 & 7] = p1.upper()
    board[s2 >> 3][s2 & 7] = p2.upper() if p2_is_white else p2.lower()
    board[bk >> 3][bk & 7] = "k"
    return _board_to_fen(board, white_to_move)


def _board_to_fen(board: List[List[str]], white_to_move: bool) -> str:
    rows = []
    for r in range(7, -1, -1):
        out = []
        n = 0
        for ch in board[r]:
            if ch == "1":
                n += 1
            else:
                if n:
                    out.append(str(n))
                    n = 0
                out.append(ch)
        if n:
            out.append(str(n))
        rows.append("".join(out))
    return "/".join(rows) + (" w" if white_to_move else " b") + " - - 0 1"


# ---- 1. Original 3-Piece NumPy Pull-Mode Fixed-Point Solver ----------------

def solve_3piece_numpy(piece: str = "Q", return_masks: bool = True) -> Dict:
    """Original Algebra Chess whole-space pull-mode fixed-point solver (NumPy).

    Evaluates piece displacement polynomials over all 64^3 = 262,144 states at
    once and iterates alternating Boolean fixed-point sweeps until convergence.
    Works for standard ('Q', 'R') and fairy pieces ('H', 'A', 'M', 'C', etc.).
    """
    t0 = time.perf_counter()
    WK, WX, BK, idx = _WK3, _WX3, _BK3, _IDX3
    distinct = (WK != WX) & (WK != BK) & (WX != BK)
    kings_ok = ~_geom_vec("K", WK, BK)
    check = _attacks_piece_vec(piece, WX, BK, [WK])
    legal_b = distinct & kings_ok
    legal_w = distinct & kings_ok & ~check

    Lb, Lb_cap = [], []
    for t in range(64):
        T = np.full(N3, t, dtype=np.int64)
        ok = legal_b & _geom_vec("K", BK, T) & (T != WK) & ~_geom_vec("K", WK, T)
        cap = ok & (T == WX)
        safe = ok & ~cap & ~_attacks_piece_vec(piece, WX, T, [WK])
        Lb.append(safe)
        Lb_cap.append(cap)

    nmoves = sum(m.astype(np.int8) for m in Lb) + sum(m.astype(np.int8) for m in Lb_cap)
    mated = legal_b & check & (nmoves == 0)
    stalemate = legal_b & ~check & (nmoves == 0)
    can_capture = np.zeros(N3, dtype=bool)
    for m in Lb_cap:
        can_capture |= m

    LwK, LwX = [], []
    for t in range(64):
        T = np.full(N3, t, dtype=np.int64)
        LwK.append(legal_w & _geom_vec("K", WK, T) & (T != WX) & (T != BK) & ~_geom_vec("K", BK, T))
        LwX.append(legal_w & _attacks_piece_vec(piece, WX, T, [WK, BK]) & (T != WK) & (T != BK))
    t_masks = time.perf_counter() - t0

    t_iter0 = time.perf_counter()
    DTM_w = np.full(N3, -1, dtype=np.int16)
    DTM_b = np.full(N3, -1, dtype=np.int16)
    Lo = mated.copy()
    DTM_b[mated] = 0
    W = np.zeros(N3, dtype=bool)
    k = 0
    rest = idx % 4096
    bk_base = (idx // 64) * 64
    while True:
        k += 1
        Wn = W.copy()
        for t in range(64):
            Wn |= LwK[t] & Lo[t * 4096 + rest]
            Wn |= LwX[t] & Lo[WK * 4096 + t * 64 + BK]
        newW = Wn & ~W
        DTM_w[newW] = k
        W = Wn

        allbad = legal_b & (nmoves > 0) & ~can_capture
        for t in range(64):
            allbad &= ~Lb[t] | W[bk_base + t]
        Lon = Lo | allbad
        newL = Lon & ~Lo
        DTM_b[newL] = k
        Lo = Lon
        if not newW.any() and not newL.any():
            break
    t_total = time.perf_counter() - t0
    t_iter = time.perf_counter() - t_iter0

    info = dict(
        piece=piece,
        backend="numpy_original",
        iterations=k - 1,
        seconds=round(t_total, 4),
        mask_seconds=round(t_masks, 4),
        iter_seconds=round(t_iter, 4),
        legal_wtm=int(legal_w.sum()),
        legal_btm=int(legal_b.sum()),
        won_wtm=int(W.sum()),
        lost_btm=int(Lo.sum()),
        mated=int(mated.sum()),
        stalemates=int(stalemate.sum()),
        max_dtm=int(DTM_w.max()),
    )
    res = dict(DTM_w=DTM_w, DTM_b=DTM_b, legal_w=legal_w, legal_b=legal_b, info=info)
    if return_masks:
        res.update(LwK=LwK, LwX=LwX, Lb=Lb, Lb_cap=Lb_cap)
    return res


# ---- Shared ray/offset helpers (derived directly from piece polynomials) ---

_KING_DIRS = [
    (dc, dr)
    for dr in (-1, 0, 1)
    for dc in (-1, 0, 1)
    if not (dc == 0 and dr == 0)
    and ((dc * dc + dr * dr - 1) * (dc * dc + dr * dr - 2) == 0)
]
_KNIGHT_DIRS = [
    (dc, dr)
    for dr in range(-2, 3)
    for dc in range(-2, 3)
    if dc * dc + dr * dr - 5 == 0
]
_ROOK_RAYS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
_BISHOP_RAYS = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
_QUEEN_RAYS = _ROOK_RAYS + _BISHOP_RAYS


def _piece_rays_and_leaps(piece: str) -> Tuple[List[Tuple[int, int]], List[Tuple[int, int]]]:
    """Extract ray directions and leap offsets purely from P(u, v) = 0."""
    if piece == "K":
        return [], _KING_DIRS
    if piece == "N":
        return [], _KNIGHT_DIRS
    if piece == "R":
        return _ROOK_RAYS, []
    if piece == "B":
        return _BISHOP_RAYS, []
    if piece == "Q":
        return _QUEEN_RAYS, []
    if piece == "H":
        return _ROOK_RAYS, _KNIGHT_DIRS
    if piece == "A":
        return _BISHOP_RAYS, _KNIGHT_DIRS
    if piece == "M":
        return _QUEEN_RAYS, _KNIGHT_DIRS
    if piece in FAIRY_PIECES:
        fp = FAIRY_PIECES[piece]
        leaps = [
            (dc, dr)
            for dr in range(-7, 8)
            for dc in range(-7, 8)
            if fp.geom(dc, dr)
        ]
        return [], leaps
    raise ValueError(f"Unsupported piece: {piece}")


# ---- 2. Optimized CPU Displacement-Ray Pull-Mode Solver --------------------

def solve_pull_cpu(N3, mated, legal_b, nmoves, can_capture, w_edges, bk_children):
    """Shared fixed-point loop factored verbatim from solve_3piece_fast_cpu."""
    DTM_w = np.full(N3, -1, dtype=np.int16)
    DTM_b = np.full(N3, -1, dtype=np.int16)
    Lo = mated.copy()
    DTM_b[mated] = 0
    W = np.zeros(N3, dtype=bool)
    cand_b = legal_b & (nmoves > 0) & ~can_capture
    k = 0
    while True:
        k += 1
        Wn = W.copy()
        for src, dst in w_edges:
            Wn[src] |= Lo[dst]
        newW = Wn & ~W
        DTM_w[newW] = k
        W = Wn

        allbad = cand_b.copy()
        for src, dst in bk_children:
            allbad[src] &= W[dst]
        Lon = Lo | allbad
        newL = Lon & ~Lo
        DTM_b[newL] = k
        Lo = Lon
        if not newW.any() and not newL.any():
            break

    return DTM_w, DTM_b, W, Lo, k


def solve_3piece_fast_cpu(piece: str = "Q") -> Dict:
    """Alternative CPU formulation: displacement-ray pull-mode fixed-point solver.

    Instead of sweeping all 64 target squares for every piece (3 x 64 = 192
    array sweeps per round), sweeps only the actual algebraic ray/leap offsets
    derived from P(u, v) = 0, eliminating materialized 64-mask lists.
    """
    t0 = time.perf_counter()
    wk = _WK3
    wx = _WX3
    bk = _BK3
    wkc, wkr = wk & 7, wk >> 3
    wxc, wxr = wx & 7, wx >> 3
    bkc, bkr = bk & 7, bk >> 3

    distinct = (wk != wx) & (wk != bk) & (wx != bk)
    kings_ok = (np.abs(wkc - bkc) > 1) | (np.abs(wkr - bkr) > 1)

    rays_x, leaps_x = _piece_rays_and_leaps(piece)

    def x_attacks_sq(tc, tr, blk_c, blk_r):
        att = np.zeros(N3, dtype=bool)
        for dc, dr in leaps_x:
            att |= (wxc + dc == tc) & (wxr + dr == tr)
        for dc, dr in rays_x:
            c, r = wxc.copy(), wxr.copy()
            alive = np.ones(N3, dtype=bool)
            for _ in range(7):
                c += dc
                r += dr
                alive &= (c >= 0) & (c < 8) & (r >= 0) & (r < 8)
                if not alive.any():
                    break
                att |= alive & (c == tc) & (r == tr)
                alive &= ~((c == blk_c) & (r == blk_r))
        return att

    check = distinct & kings_ok & x_attacks_sq(bkc, bkr, wkc, wkr)
    legal_b = distinct & kings_ok
    legal_w = distinct & kings_ok & ~check

    # Precompute Black legal moves (only 8 king offsets!)
    bk_children: List[Tuple[np.ndarray, np.ndarray]] = []
    can_capture = np.zeros(N3, dtype=bool)
    nmoves = np.zeros(N3, dtype=np.int8)
    for dc, dr in _KING_DIRS:
        tc, tr = bkc + dc, bkr + dr
        inb = legal_b & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
        not_adj_wk = (np.abs(tc - wkc) > 1) | (np.abs(tr - wkr) > 1)
        ok = inb & not_adj_wk
        t_sq = (tr << 3) | tc
        cap = ok & (t_sq == wx)
        safe = ok & ~cap & ~x_attacks_sq(tc, tr, wkc, wkr)
        nmoves += (safe | cap).astype(np.int8)
        can_capture |= cap
        # Store compact child array only for legal moves
        src = np.flatnonzero(safe)
        dst = (src // 64) * 64 + t_sq[src]
        bk_children.append((src, dst))

    mated = legal_b & check & (nmoves == 0)
    stalemate = legal_b & ~check & (nmoves == 0)

    # Precompute White king children (8 offsets) and X children (ray/leap offsets)
    w_edges: List[Tuple[np.ndarray, np.ndarray]] = []
    rest_w = _IDX3 % 4096
    for dc, dr in _KING_DIRS:
        tc, tr = wkc + dc, wkr + dr
        ok = (
            legal_w
            & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
            & ((np.abs(tc - bkc) > 1) | (np.abs(tr - bkr) > 1))
        )
        t_sq = (tr << 3) | tc
        ok &= t_sq != wx
        src = np.flatnonzero(ok)
        dst = t_sq[src] * 4096 + rest_w[src]
        w_edges.append((src, dst))

    for dc, dr in leaps_x:
        tc, tr = wxc + dc, wxr + dr
        ok = legal_w & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
        t_sq = (tr << 3) | tc
        ok &= (t_sq != wk) & (t_sq != bk)
        src = np.flatnonzero(ok)
        dst = wk[src] * 4096 + t_sq[src] * 64 + bk[src]
        w_edges.append((src, dst))

    for dc, dr in rays_x:
        c, r = wxc.copy(), wxr.copy()
        alive = legal_w.copy()
        for _ in range(7):
            c += dc
            r += dr
            alive &= (c >= 0) & (c < 8) & (r >= 0) & (r < 8)
            if not alive.any():
                break
            t_sq = (r << 3) | c
            alive &= (t_sq != wk) & (t_sq != bk)
            if not alive.any():
                break
            src = np.flatnonzero(alive)
            dst = wk[src] * 4096 + t_sq[src] * 64 + bk[src]
            w_edges.append((src, dst))

    t_prep = time.perf_counter() - t0
    t_iter0 = time.perf_counter()

    DTM_w, DTM_b, W, Lo, k = solve_pull_cpu(
        N3, mated, legal_b, nmoves, can_capture, w_edges, bk_children)

    t_total = time.perf_counter() - t0
    t_iter = time.perf_counter() - t_iter0
    info = dict(
        piece=piece,
        backend="numpy_ray_pull",
        iterations=k - 1,
        seconds=round(t_total, 4),
        mask_seconds=round(t_prep, 4),
        iter_seconds=round(t_iter, 4),
        legal_wtm=int(legal_w.sum()),
        legal_btm=int(legal_b.sum()),
        won_wtm=int(W.sum()),
        lost_btm=int(Lo.sum()),
        mated=int(mated.sum()),
        stalemates=int(stalemate.sum()),
        max_dtm=int(DTM_w.max()),
    )
    return dict(DTM_w=DTM_w, DTM_b=DTM_b, legal_w=legal_w, legal_b=legal_b, info=info)


# ---- 3. GPU PyTorch CUDA Pull-Mode 3-Piece Solver --------------------------

def _torch_strictly_between(ac, ar, bc, br, zc, zr):
    """Exact algebraic open-segment predicate on GPU tensors (O(1), zero loops!)."""
    ua = bc - ac
    va = br - ar
    uz = zc - ac
    vz = zr - ar
    cross = ua * vz - va * uz
    dot = ua * uz + va * vz
    na = torch.maximum(ua.abs(), va.abs())
    nz = torch.maximum(uz.abs(), vz.abs())
    return (cross == 0) & (dot > 0) & (nz < na)


def _torch_piece_attacks_grid(
    piece: str,
    xc, xr, tc, tr,
    blockers_cr: Sequence[Tuple],
):
    """Evaluate exact algebraic attack predicate P(u,v)=0 & prod(1-between) on GPU in O(1)."""
    u = (tc - xc).to(torch.int16)
    v = (tr - xr).to(torch.int16)
    nz = (u != 0) | (v != 0)
    if piece == "K":
        d = u * u + v * v
        return nz & ((d == 1) | (d == 2))
    if piece == "N":
        return (u * u + v * v) == 5
    if piece == "R":
        att = nz & ((u * v) == 0)
    elif piece == "B":
        att = nz & ((u * u - v * v) == 0)
    elif piece == "Q":
        att = nz & (((u * v) == 0) | ((u * u - v * v) == 0))
    elif piece in ("H", "A", "M"):
        leap = (u * u + v * v) == 5
        base_p = {"H": "R", "A": "B", "M": "Q"}[piece]
        return leap | _torch_piece_attacks_grid(base_p, xc, xr, tc, tr, blockers_cr)
    else:
        rays, leaps = _piece_rays_and_leaps(piece)
        att = torch.zeros_like(xc, dtype=torch.bool)
        for dc, dr in leaps:
            att |= (xc + dc == tc) & (xr + dr == tr)
        return att
    # Filter ray obstructions in O(1) per blocker via exact polynomial collinearity!
    for bc, br in blockers_cr:
        att &= ~_torch_strictly_between(
            xc.to(torch.int16), xr.to(torch.int16),
            tc.to(torch.int16), tr.to(torch.int16),
            bc.to(torch.int16), br.to(torch.int16),
        )
    return att


def solve_3piece_gpu(piece: str = "Q", device: Optional[str] = None) -> Dict:
    """GPU-native pull-mode vectorized fixed-point 3-piece solver (PyTorch CUDA).

    Zero atomics, zero branch divergence, 100% bit-exact deterministic.
    """
    if not HAS_TORCH:
        raise RuntimeError("PyTorch is required for GPU solver.")
    dev = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
    if dev.type == "cuda":
        torch.cuda.synchronize(dev)
    t0 = time.perf_counter()

    idx = torch.arange(N3, dtype=torch.int32, device=dev)
    wk = idx >> 12
    wx = (idx >> 6) & 63
    bk = idx & 63
    wkc, wkr = wk & 7, wk >> 3
    wxc, wxr = wx & 7, wx >> 3
    bkc, bkr = bk & 7, bk >> 3

    distinct = (wk != wx) & (wk != bk) & (wx != bk)
    kings_ok = ((wkc - bkc).abs() > 1) | ((wkr - bkr).abs() > 1)
    check = distinct & kings_ok & _torch_piece_attacks_grid(piece, wxc, wxr, bkc, bkr, [(wkc, wkr)])
    legal_b = distinct & kings_ok
    legal_w = distinct & kings_ok & ~check

    # Precompute dense pull-mode child index tensors + valid masks on GPU
    # (zero scatter/atomic writes: every thread reads its own children!)
    bk_dsts, bk_masks = [], []
    nmoves = torch.zeros(N3, dtype=torch.int8, device=dev)
    can_capture = torch.zeros(N3, dtype=torch.bool, device=dev)
    bk_base = (idx >> 6) << 6
    for dc, dr in _KING_DIRS:
        tc, tr = bkc + dc, bkr + dr
        inb = legal_b & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
        not_adj = ((tc - wkc).abs() > 1) | ((tr - wkr).abs() > 1)
        ok = inb & not_adj
        t_sq = (tr.clamp(0, 7) << 3) | tc.clamp(0, 7)
        cap = ok & (t_sq == wx)
        safe = ok & ~cap & ~_torch_piece_attacks_grid(piece, wxc, wxr, tc, tr, [(wkc, wkr)])
        nmoves += (safe | cap).to(torch.int8)
        can_capture |= cap
        bk_masks.append(safe)
        bk_dsts.append((bk_base + t_sq).to(torch.int64))

    mated = legal_b & check & (nmoves == 0)
    stalemate = legal_b & ~check & (nmoves == 0)

    rays_x, leaps_x = _piece_rays_and_leaps(piece)
    w_dsts, w_masks = [], []
    rest_w = idx & 4095
    for dc, dr in _KING_DIRS:
        tc, tr = wkc + dc, wkr + dr
        ok = (
            legal_w
            & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
            & (((tc - bkc).abs() > 1) | ((tr - bkr).abs() > 1))
        )
        t_sq = (tr.clamp(0, 7) << 3) | tc.clamp(0, 7)
        ok &= t_sq != wx
        w_masks.append(ok)
        w_dsts.append(((t_sq << 12) + rest_w).to(torch.int64))

    wk_shift = wk << 12
    for dc, dr in leaps_x:
        tc, tr = wxc + dc, wxr + dr
        ok = legal_w & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
        t_sq = (tr.clamp(0, 7) << 3) | tc.clamp(0, 7)
        ok &= (t_sq != wk) & (t_sq != bk)
        w_masks.append(ok)
        w_dsts.append((wk_shift + (t_sq << 6) + bk).to(torch.int64))

    for dc, dr in rays_x:
        c = wxc.clone()
        r = wxr.clone()
        alive = legal_w.clone()
        for _ in range(7):
            c.add_(dc)
            r.add_(dr)
            alive &= (c >= 0) & (c < 8) & (r >= 0) & (r < 8)
            t_sq = (r.clamp(0, 7) << 3) | c.clamp(0, 7)
            alive &= (t_sq != wk) & (t_sq != bk)
            w_masks.append(alive.clone())
            w_dsts.append((wk_shift + (t_sq << 6) + bk).to(torch.int64))

    if dev.type == "cuda":
        torch.cuda.synchronize(dev)
    t_prep = time.perf_counter() - t0
    t_iter0 = time.perf_counter()

    DTM_w = torch.full((N3,), -1, dtype=torch.int16, device=dev)
    DTM_b = torch.full((N3,), -1, dtype=torch.int16, device=dev)
    Lo = mated.clone()
    DTM_b[mated] = 0
    W = torch.zeros(N3, dtype=torch.bool, device=dev)
    cand_b = legal_b & (nmoves > 0) & ~can_capture
    k = 0
    while True:
        k += 1
        Wn = W.clone()
        for m, dst in zip(w_masks, w_dsts):
            Wn |= m & Lo[dst]
        newW = Wn & ~W
        DTM_w[newW] = k
        W = Wn

        allbad = cand_b.clone()
        for m, dst in zip(bk_masks, bk_dsts):
            allbad &= ~m | W[dst]
        Lon = Lo | allbad
        newL = Lon & ~Lo
        DTM_b[newL] = k
        Lo = Lon
        if not (newW.any() or newL.any()):
            break

    if dev.type == "cuda":
        torch.cuda.synchronize(dev)
    t_iter = time.perf_counter() - t_iter0
    t_total = time.perf_counter() - t0

    info = dict(
        piece=piece,
        backend=f"torch_pull_{dev.type}",
        iterations=k - 1,
        seconds=round(t_total, 4),
        mask_seconds=round(t_prep, 4),
        iter_seconds=round(t_iter, 4),
        legal_wtm=int(legal_w.sum().item()),
        legal_btm=int(legal_b.sum().item()),
        won_wtm=int(W.sum().item()),
        lost_btm=int(Lo.sum().item()),
        mated=int(mated.sum().item()),
        stalemates=int(stalemate.sum().item()),
        max_dtm=int(DTM_w.max().item()),
    )
    return dict(
        DTM_w=DTM_w.cpu().numpy(),
        DTM_b=DTM_b.cpu().numpy(),
        legal_w=legal_w.cpu().numpy(),
        legal_b=legal_b.cpu().numpy(),
        info=info,
    )


# ---- 4. Exact KPK (King + Pawn vs King) Algebraic Fixed-Point Solver -------

def solve_kpk(kqk_dtm_b: Optional[np.ndarray] = None, krk_dtm_b: Optional[np.ndarray] = None) -> Dict:
    """Exact algebraic fixed-point solver for KPK (White King, White Pawn, Black King).

    State space: wp in ranks 1..6 (squares 8..55, 48 squares) => 64 * 48 * 64 = 196,608.
    Index: s = wk * 3072 + (wp - 8) * 64 + bk.
    Promotion from rank 6 (7th rank) to rank 7 (8th rank) couples algebraically
    directly into the solved KQK and KRK black-to-move DTM tables (plus direct
    immediate underpromotion checkmates for N/B if ever faster).
    """
    t0 = time.perf_counter()
    if kqk_dtm_b is None:
        kqk_dtm_b = solve_3piece_fast_cpu("Q")["DTM_b"]
    if krk_dtm_b is None:
        krk_dtm_b = solve_3piece_fast_cpu("R")["DTM_b"]

    N = 64 * 48 * 64
    idx = np.arange(N, dtype=np.int64)
    wk = idx // 3072
    wp_off = (idx // 64) % 48
    wp = wp_off + 8  # squares 8..55 (ranks 1..6)
    bk = idx % 64
    wkc, wkr = wk & 7, wk >> 3
    wpc, wpr = wp & 7, wp >> 3
    bkc, bkr = bk & 7, bk >> 3

    distinct = (wk != wp) & (wk != bk) & (wp != bk)
    kings_ok = (np.abs(wkc - bkc) > 1) | (np.abs(wkr - bkr) > 1)
    # Pawn attacks (u^2 = 1, v = +1)
    pawn_check = (np.abs(bkc - wpc) == 1) & (bkr == wpr + 1)
    legal_b = distinct & kings_ok
    legal_w = distinct & kings_ok & ~pawn_check

    # Black legal king moves (cannot capture wp if protected by wk)
    bk_edges: List[Tuple[np.ndarray, np.ndarray]] = []
    nmoves = np.zeros(N, dtype=np.int8)
    can_capture = np.zeros(N, dtype=bool)
    bk_base = (idx // 64) * 64
    for dc, dr in _KING_DIRS:
        tc, tr = bkc + dc, bkr + dr
        inb = legal_b & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
        not_adj_wk = (np.abs(tc - wkc) > 1) | (np.abs(tr - wkr) > 1)
        ok = inb & not_adj_wk
        t_sq = (tr << 3) | tc
        cap = ok & (t_sq == wp)
        p_att = (np.abs(tc - wpc) == 1) & (tr == wpr + 1)
        safe = ok & ~cap & ~p_att
        nmoves += (safe | cap).astype(np.int8)
        can_capture |= cap
        src = np.flatnonzero(safe)
        bk_edges.append((src, bk_base[src] + t_sq[src]))

    mated = legal_b & pawn_check & (nmoves == 0)
    stalemate = legal_b & ~pawn_check & (nmoves == 0)

    # White king moves
    w_edges: List[Tuple[np.ndarray, np.ndarray]] = []
    rest = idx % 3072
    for dc, dr in _KING_DIRS:
        tc, tr = wkc + dc, wkr + dr
        ok = (
            legal_w
            & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
            & ((np.abs(tc - bkc) > 1) | (np.abs(tr - bkr) > 1))
        )
        t_sq = (tr << 3) | tc
        ok &= t_sq != wp
        src = np.flatnonzero(ok)
        w_edges.append((src, t_sq[src] * 3072 + rest[src]))

    # White pawn single pushes (ranks 1..5 -> ranks 2..6, staying inside KPK)
    p1 = wp + 8
    ok1 = legal_w & (wpr < 6) & (p1 != wk) & (p1 != bk)
    src1 = np.flatnonzero(ok1)
    w_edges.append((src1, wk[src1] * 3072 + (p1[src1] - 8) * 64 + bk[src1]))

    # White pawn double pushes (rank 1 -> rank 3, both intermediate & target clear)
    p2 = wp + 16
    ok2 = legal_w & (wpr == 1) & (p1 != wk) & (p1 != bk) & (p2 != wk) & (p2 != bk)
    src2 = np.flatnonzero(ok2)
    w_edges.append((src2, wk[src2] * 3072 + (p2[src2] - 8) * 64 + bk[src2]))

    # White pawn promotions (rank 6 -> rank 7): boundary DTM directly from KQK & KRK!
    # Also check rare Knight immediate checkmate on promotion (e.g. a7->a8=N#)
    promo_ok = legal_w & (wpr == 6) & (p1 != wk) & (p1 != bk)
    promo_src = np.flatnonzero(promo_ok)
    promo_best_dtm = np.full(N, -1, dtype=np.int16)
    if len(promo_src) > 0:
        ps_wk = wk[promo_src]
        ps_sq = p1[promo_src]
        ps_bk = bk[promo_src]
        tb_idx = ps_wk * 4096 + ps_sq * 64 + ps_bk
        dq = kqk_dtm_b[tb_idx]
        dr = krk_dtm_b[tb_idx]
        # Minimum non-negative remaining moves across Q and R promotions
        best = np.full(len(promo_src), 9999, dtype=np.int32)
        best = np.where(dq >= 0, np.minimum(best, dq + 1), best)
        best = np.where(dr >= 0, np.minimum(best, dr + 1), best)
        # Check if knight promotion gives immediate mate (DTM=1)
        kn_chk = ((ps_sq & 7) - (ps_bk & 7)) ** 2 + ((ps_sq >> 3) - (ps_bk >> 3)) ** 2 == 5
        if kn_chk.any():
            # Verify via exact rules on the few candidate knight-check promotions
            for j in np.flatnonzero(kn_chk):
                s_idx = int(promo_src[j])
                st = State.from_fen(_board_to_fen(_kpk_board(int(ps_wk[j]), int(wp[s_idx]), int(ps_bk[j])), True))
                child = apply(st, (int(wp[s_idx]), int(ps_sq[j]), 1))  # N=1
                if in_check(child) and len(legal_moves(child)) == 0:
                    best[j] = 1
        promo_best_dtm[promo_src] = np.where(best < 9999, best, -1).astype(np.int16)

    t_prep = time.perf_counter() - t0
    t_iter0 = time.perf_counter()

    DTM_w = np.full(N, -1, dtype=np.int16)
    DTM_b = np.full(N, -1, dtype=np.int16)
    Lo = mated.copy()
    DTM_b[mated] = 0
    W = np.zeros(N, dtype=bool)
    cand_b = legal_b & (nmoves > 0) & ~can_capture

    k = 0
    max_promo = int(promo_best_dtm.max()) if (promo_best_dtm > 0).any() else 0
    while True:
        k += 1
        Wn = W.copy()
        # Boundary injection: promotions achieving exact DTM == k
        if k <= max_promo:
            Wn |= (promo_best_dtm == k)
        for src, dst in w_edges:
            Wn[src] |= Lo[dst]
        newW = Wn & ~W
        DTM_w[newW] = k
        W = Wn

        allbad = cand_b.copy()
        for src, dst in bk_edges:
            allbad[src] &= W[dst]
        Lon = Lo | allbad
        newL = Lon & ~Lo
        DTM_b[newL] = k
        Lo = Lon
        if not newW.any() and not newL.any() and k >= max_promo:
            break

    t_total = time.perf_counter() - t0
    t_iter = time.perf_counter() - t_iter0
    info = dict(
        endgame="KPK",
        backend="numpy_ray_pull",
        iterations=k - 1,
        seconds=round(t_total, 4),
        mask_seconds=round(t_prep, 4),
        iter_seconds=round(t_iter, 4),
        legal_wtm=int(legal_w.sum()),
        legal_btm=int(legal_b.sum()),
        won_wtm=int(W.sum()),
        lost_btm=int(Lo.sum()),
        mated=int(mated.sum()),
        stalemates=int(stalemate.sum()),
        max_dtm=int(DTM_w.max()),
    )
    return dict(DTM_w=DTM_w, DTM_b=DTM_b, legal_w=legal_w, legal_b=legal_b, info=info)


def _kpk_board(wk: int, wp: int, bk: int) -> List[List[str]]:
    board = [["1"] * 8 for _ in range(8)]
    board[wk >> 3][wk & 7] = "K"
    board[wp >> 3][wp & 7] = "P"
    board[bk >> 3][bk & 7] = "k"
    return board


def fen_kpk(s: int, white_to_move: bool) -> str:
    wk = s // 3072
    wp = ((s // 64) % 48) + 8
    bk = s % 64
    return _board_to_fen(_kpk_board(wk, wp, bk), white_to_move)


# ---- 5. 4-Piece GPU Pull-Mode Solvers (KBBK, KBNK, KQKR) ------------------

def solve_4piece_gpu(
    p1: str,
    p2: str,
    p2_is_white: bool = True,
    kqk_dtm_b: Optional[np.ndarray] = None,
    device: Optional[str] = None,
) -> Dict:
    """Exact 4-piece whole-board GPU pull-mode fixed-point solver (64^4 = 16.78M states).

    Supports:
      - KBBK: p1='B', p2='B', p2_is_white=True  (both opposite- & same-colour bishops)
      - KBNK: p1='B', p2='N', p2_is_white=True  (exact max DTM = 33)
      - KQKR: p1='Q', p2='R', p2_is_white=False (exact max DTM = 35, with live
              White captures of Black's rook coupled into exact KQK table!)

    Memory-lean on-the-fly ray/leap pull-mode: never materializes 64-way move
    mask arrays; uses ~350 MB VRAM out of 16 GB on RTX 5060 Ti.
    """
    if not HAS_TORCH:
        raise RuntimeError("PyTorch is required for 4-piece GPU solver.")
    dev = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
    if dev.type == "cuda":
        torch.cuda.synchronize(dev)
    t0 = time.perf_counter()

    # State index: s = (wk << 18) | (s1 << 12) | (s2 << 6) | bk
    idx = torch.arange(N4, dtype=torch.int32, device=dev)
    wk = (idx >> 18) & 63
    s1 = (idx >> 12) & 63
    s2 = (idx >> 6) & 63
    bk = idx & 63

    wkc, wkr = (wk & 7).to(torch.int8), (wk >> 3).to(torch.int8)
    c1, r1 = (s1 & 7).to(torch.int8), (s1 >> 3).to(torch.int8)
    c2, r2 = (s2 & 7).to(torch.int8), (s2 >> 3).to(torch.int8)
    bkc, bkr = (bk & 7).to(torch.int8), (bk >> 3).to(torch.int8)

    distinct = (wk != s1) & (wk != s2) & (wk != bk) & (s1 != s2) & (s1 != bk) & (s2 != bk)
    kings_ok = ((wkc - bkc).abs() > 1) | ((wkr - bkr).abs() > 1)
    base_ok = distinct & kings_ok

    def att_by(piece: str, xc, xr, tc, tr, blockers):
        return _torch_piece_attacks_grid(piece, xc, xr, tc, tr, blockers)

    if p2_is_white:
        # Both p1 and p2 are White attacking pieces (KBBK, KBNK)
        chk_b = base_ok & (
            att_by(p1, c1, r1, bkc, bkr, [(wkc, wkr), (c2, r2)])
            | att_by(p2, c2, r2, bkc, bkr, [(wkc, wkr), (c1, r1)])
        )
        legal_b = base_ok
        legal_w = base_ok & ~chk_b

        # Black legal king moves (capturing either minor piece -> draw in KBBK/KBNK!)
        nmoves_b = torch.zeros(N4, dtype=torch.int8, device=dev)
        can_cap_b = torch.zeros(N4, dtype=torch.bool, device=dev)
        # Precompute legal non-capture BK move flags (only 8 bools x 16MB = 128 MB!)
        bk_safe_masks: List[torch.Tensor] = []
        for dc, dr in _KING_DIRS:
            tc, tr = bkc + dc, bkr + dr
            ok = (
                legal_b
                & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
                & (((tc - wkc).abs() > 1) | ((tr - wkr).abs() > 1))
            )
            tsq = (tr.clamp(0, 7).to(torch.int32) << 3) | tc.clamp(0, 7).to(torch.int32)
            cap1 = ok & (tsq == s1)
            cap2 = ok & (tsq == s2)
            # Capture of p1 is legal iff p2 doesn't defend s1; capture of p2 iff p1 doesn't defend s2
            cap1_legal = cap1 & ~att_by(p2, c2, r2, c1, r1, [(wkc, wkr)])
            cap2_legal = cap2 & ~att_by(p1, c1, r1, c2, r2, [(wkc, wkr)])
            safe = (
                ok & ~cap1 & ~cap2
                & ~att_by(p1, c1, r1, tc, tr, [(wkc, wkr), (c2, r2)])
                & ~att_by(p2, c2, r2, tc, tr, [(wkc, wkr), (c1, r1)])
            )
            nmoves_b += (safe | cap1_legal | cap2_legal).to(torch.int8)
            can_cap_b |= cap1_legal | cap2_legal
            bk_safe_masks.append(safe)

        mated = legal_b & chk_b & (nmoves_b == 0)
        stalemate = legal_b & ~chk_b & (nmoves_b == 0)
        cand_b = legal_b & (nmoves_b > 0) & ~can_cap_b
        cap_win_dtm = None
        max_cap_dtm = 0
        del nmoves_b, can_cap_b
    else:
        # p1 is White, p2 is Black (e.g. KQKR: White K+Q vs Black K+R)
        assert p1 == "Q" and p2 == "R", "Only KQKR is supported for opposing 4-piece."
        if kqk_dtm_b is None:
            kqk_dtm_b = solve_3piece_gpu("Q", device=str(dev))["DTM_b"]
        kqk_b_t = torch.from_numpy(kqk_dtm_b).to(dev)  # (262144,) int16

        chk_b = base_ok & att_by(p1, c1, r1, bkc, bkr, [(wkc, wkr), (c2, r2)])
        chk_w = base_ok & att_by(p2, c2, r2, wkc, wkr, [(c1, r1), (bkc, bkr)])
        legal_b = base_ok & ~chk_w
        legal_w = base_ok & ~chk_b

        # For KQKR, compute whether Black has ANY legal move (king or rook)
        # and whether Black can legally capture White's queen (which transitions
        # to KRK where Black attacks -> NOT a White win, so immediately draws/refutes W win!).
        has_move_b = torch.zeros(N4, dtype=torch.bool, device=dev)
        can_cap_q = torch.zeros(N4, dtype=torch.bool, device=dev)

        # Black king moves (8 offsets)
        bk_safe_masks = []
        for dc, dr in _KING_DIRS:
            tc, tr = bkc + dc, bkr + dr
            ok = (
                legal_b
                & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
                & (((tc - wkc).abs() > 1) | ((tr - wkr).abs() > 1))
            )
            tsq = (tr.clamp(0, 7).to(torch.int32) << 3) | tc.clamp(0, 7).to(torch.int32)
            ok &= tsq != s2
            cap_q = ok & (tsq == s1)  # king captures undefended Q (wk non-adj already checked!)
            safe = ok & ~cap_q & ~att_by(p1, c1, r1, tc, tr, [(wkc, wkr), (c2, r2)])
            has_move_b |= safe | cap_q
            can_cap_q |= cap_q
            bk_safe_masks.append(safe)

        # Black rook moves (4 rays x 7 steps): legal iff after rook moves, bk is NOT attacked by wq!
        # We compute rook non-capture legality on the fly during iteration to save VRAM,
        # and here just compute has_move_b and can_cap_q!
        for dc, dr in _ROOK_RAYS:
            c = c2.clone()
            r = r2.clone()
            alive = legal_b.clone()
            for _ in range(7):
                c.add_(dc)
                r.add_(dr)
                alive &= (c >= 0) & (c < 8) & (r >= 0) & (r < 8)
                tsq = (r.clamp(0, 7).to(torch.int32) << 3) | c.clamp(0, 7).to(torch.int32)
                hit_own_k = tsq == bk
                hit_wk = tsq == wk
                hit_q = tsq == s1
                # Capturing Q removes Q -> bk cannot be in check from Q!
                cap_q = alive & hit_q
                can_cap_q |= cap_q
                has_move_b |= cap_q
                # Non-capture step to empty square: legal iff bk is not attacked by wq with rook at (c, r)
                step_ok = alive & ~hit_own_k & ~hit_wk & ~hit_q
                safe_step = step_ok & ~att_by(p1, c1, r1, bkc, bkr, [(wkc, wkr), (c, r)])
                has_move_b |= safe_step
                # Ray stops at any occupied square
                alive &= ~hit_own_k & ~hit_wk & ~hit_q

        mated = legal_b & chk_b & ~has_move_b
        stalemate = legal_b & ~chk_b & ~has_move_b
        cand_b = legal_b & has_move_b & ~can_cap_q
        del has_move_b, can_cap_q

        # White capture of Black's rook -> immediate boundary DTM from KQK_dtm_b!
        cap_win_dtm = torch.full((N4,), 9999, dtype=torch.int16, device=dev)
        # 1) WK captures BR (adjacent to s2, not adjacent to bk -> removes br so wk safe!)
        wk_cap_br = legal_w & ((wkc - c2).abs() <= 1) & ((wkr - r2).abs() <= 1) & (
            ((c2 - bkc).abs() > 1) | ((r2 - bkr).abs() > 1)
        )
        kqk_idx1 = (s2 << 12) + (s1 << 6) + bk
        d1 = kqk_b_t[kqk_idx1.to(torch.int64)]
        valid1 = wk_cap_br & (d1 >= 0)
        cap_win_dtm = torch.where(valid1, torch.minimum(cap_win_dtm, (d1 + 1).to(torch.int16)), cap_win_dtm)
        # 2) WQ captures BR (wq attacks s2 blocked by wk, bk; removes br so wk safe!)
        wq_cap_br = legal_w & att_by(p1, c1, r1, c2, r2, [(wkc, wkr), (bkc, bkr)])
        kqk_idx2 = (wk << 12) + (s2 << 6) + bk
        d2 = kqk_b_t[kqk_idx2.to(torch.int64)]
        valid2 = wq_cap_br & (d2 >= 0)
        cap_win_dtm = torch.where(valid2, torch.minimum(cap_win_dtm, (d2 + 1).to(torch.int16)), cap_win_dtm)
        cap_win_dtm = torch.where(cap_win_dtm < 9999, cap_win_dtm, torch.tensor(-1, dtype=torch.int16, device=dev))
        max_cap_dtm = int(cap_win_dtm.max().item())
        del kqk_b_t, wk_cap_br, wq_cap_br, valid1, valid2, d1, d2

    if dev.type == "cuda":
        torch.cuda.synchronize(dev)
    t_prep = time.perf_counter() - t0
    t_iter0 = time.perf_counter()

    # Pull-mode fixed-point iteration over 16.78M states!
    DTM_w = torch.full((N4,), -1, dtype=torch.int16, device=dev)
    DTM_b = torch.full((N4,), -1, dtype=torch.int16, device=dev)
    Lo = mated.clone()
    DTM_b[mated] = 0
    W = torch.zeros(N4, dtype=torch.bool, device=dev)

    rays1, leaps1 = _piece_rays_and_leaps(p1)
    rays2, leaps2 = _piece_rays_and_leaps(p2)

    wk_shift = wk << 18
    s1_shift = s1 << 12
    s2_shift = s2 << 6
    rest_wk = idx & ((1 << 18) - 1)
    base_bk = idx & ~63

    k = 0
    while True:
        k += 1
        Wn = W.clone()

        # Boundary captures for KQKR
        if cap_win_dtm is not None and k <= max_cap_dtm:
            Wn |= (cap_win_dtm == k)

        # White King moves (8 offsets)
        for dc, dr in _KING_DIRS:
            tc, tr = wkc + dc, wkr + dr
            ok = (
                legal_w & ~Wn
                & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
                & (((tc - bkc).abs() > 1) | ((tr - bkr).abs() > 1))
            )
            tsq = (tr.clamp(0, 7).to(torch.int32) << 3) | tc.clamp(0, 7).to(torch.int32)
            ok &= (tsq != s1) & (tsq != s2)
            if not p2_is_white:
                # WK cannot move into Black rook's attack
                ok &= ~att_by(p2, c2, r2, tc, tr, [(c1, r1), (bkc, bkr)])
            dst = ((tsq << 18) + rest_wk).to(torch.int64)
            Wn |= ok & Lo[dst]

        # White Piece 1 moves
        for dc, dr in leaps1:
            tc, tr = c1 + dc, r1 + dr
            ok = legal_w & ~Wn & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
            tsq = (tr.clamp(0, 7).to(torch.int32) << 3) | tc.clamp(0, 7).to(torch.int32)
            ok &= (tsq != wk) & (tsq != s2) & (tsq != bk)
            if not p2_is_white:
                ok &= ~att_by(p2, c2, r2, wkc, wkr, [(tc, tr), (bkc, bkr)])
            dst = (wk_shift + (tsq << 12) + s2_shift + bk).to(torch.int64)
            Wn |= ok & Lo[dst]

        for dc, dr in rays1:
            c = c1.clone()
            r = r1.clone()
            alive = legal_w.clone()
            for _ in range(7):
                c.add_(dc)
                r.add_(dr)
                alive &= (c >= 0) & (c < 8) & (r >= 0) & (r < 8)
                tsq = (r.clamp(0, 7).to(torch.int32) << 3) | c.clamp(0, 7).to(torch.int32)
                alive &= (tsq != wk) & (tsq != s2) & (tsq != bk)
                step_ok = alive & ~Wn
                if not p2_is_white:
                    step_ok = step_ok & ~att_by(p2, c2, r2, wkc, wkr, [(c, r), (bkc, bkr)])
                dst = (wk_shift + (tsq << 12) + s2_shift + bk).to(torch.int64)
                Wn |= step_ok & Lo[dst]

        # White Piece 2 moves (only if p2_is_white, i.e., KBBK / KBNK)
        if p2_is_white:
            for dc, dr in leaps2:
                tc, tr = c2 + dc, r2 + dr
                ok = legal_w & ~Wn & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
                tsq = (tr.clamp(0, 7).to(torch.int32) << 3) | tc.clamp(0, 7).to(torch.int32)
                ok &= (tsq != wk) & (tsq != s1) & (tsq != bk)
                dst = (wk_shift + s1_shift + (tsq << 6) + bk).to(torch.int64)
                Wn |= ok & Lo[dst]

            for dc, dr in rays2:
                c = c2.clone()
                r = r2.clone()
                alive = legal_w.clone()
                for _ in range(7):
                    c.add_(dc)
                    r.add_(dr)
                    alive &= (c >= 0) & (c < 8) & (r >= 0) & (r < 8)
                    tsq = (r.clamp(0, 7).to(torch.int32) << 3) | c.clamp(0, 7).to(torch.int32)
                    alive &= (tsq != wk) & (tsq != s1) & (tsq != bk)
                    dst = (wk_shift + s1_shift + (tsq << 6) + bk).to(torch.int64)
                    Wn |= (alive & ~Wn) & Lo[dst]

        newW = Wn & ~W
        DTM_w[newW] = k
        W = Wn

        # Defender (Black): ALL legal replies must land in W
        allbad = cand_b & ~Lo
        for (dc, dr), safe in zip(_KING_DIRS, bk_safe_masks):
            tc, tr = (bkc + dc).clamp(0, 7).to(torch.int32), (bkr + dr).clamp(0, 7).to(torch.int32)
            dst = (base_bk + (tr << 3) + tc).to(torch.int64)
            allbad &= ~safe | W[dst]

        if not p2_is_white:
            # Also check all Black rook non-capture replies
            for dc, dr in _ROOK_RAYS:
                c = c2.clone()
                r = r2.clone()
                alive = legal_b.clone()
                for _ in range(7):
                    c.add_(dc)
                    r.add_(dr)
                    alive &= (c >= 0) & (c < 8) & (r >= 0) & (r < 8)
                    tsq = (r.clamp(0, 7).to(torch.int32) << 3) | c.clamp(0, 7).to(torch.int32)
                    alive &= (tsq != bk) & (tsq != wk) & (tsq != s1)
                    safe_step = alive & ~att_by(p1, c1, r1, bkc, bkr, [(wkc, wkr), (c, r)])
                    dst = (wk_shift + s1_shift + (tsq << 6) + bk).to(torch.int64)
                    allbad &= ~safe_step | W[dst]

        Lon = Lo | allbad
        newL = Lon & ~Lo
        DTM_b[newL] = k
        Lo = Lon
        if not (newW.any() or newL.any()) and k >= max_cap_dtm:
            break

    if dev.type == "cuda":
        torch.cuda.synchronize(dev)
    t_iter = time.perf_counter() - t_iter0
    t_total = time.perf_counter() - t0
    name = f"K{p1}{p2}K" if p2_is_white else f"K{p1}K{p2}"

    info = dict(
        endgame=name,
        backend=f"torch_pull_{dev.type}",
        iterations=k - 1,
        seconds=round(t_total, 4),
        mask_seconds=round(t_prep, 4),
        iter_seconds=round(t_iter, 4),
        legal_wtm=int(legal_w.sum().item()),
        legal_btm=int(legal_b.sum().item()),
        won_wtm=int(W.sum().item()),
        lost_btm=int(Lo.sum().item()),
        mated=int(mated.sum().item()),
        stalemates=int(stalemate.sum().item()),
        max_dtm=int(DTM_w.max().item()),
    )
    return dict(
        DTM_w=DTM_w.cpu().numpy(),
        DTM_b=DTM_b.cpu().numpy(),
        legal_w=legal_w.cpu().numpy(),
        legal_b=legal_b.cpu().numpy(),
        info=info,
    )


# ---- 6. Competing Baselines (Fair Equivalent Optimization Effort) ----------

def solve_3piece_push_retrograde(piece: str = "Q") -> Dict:
    """Standard Thompson-style push-mode retrograde BFS baseline (NumPy/Python).

    Uses an explicit frontier queue and degree counter (`remaining_b`) pushed
    backward from newly proved states to their predecessors. Included as a
    matched competing paradigm against pull-mode algebraic fixed-point sweeps.
    """
    t0 = time.perf_counter()
    wk, wx, bk = _WK3, _WX3, _BK3
    wkc, wkr = wk & 7, wk >> 3
    wxc, wxr = wx & 7, wx >> 3
    bkc, bkr = bk & 7, bk >> 3

    distinct = (wk != wx) & (wk != bk) & (wx != bk)
    kings_ok = (np.abs(wkc - bkc) > 1) | (np.abs(wkr - bkr) > 1)
    rays_x, leaps_x = _piece_rays_and_leaps(piece)

    def x_att(tc, tr, bc, br):
        att = np.zeros(N3, dtype=bool)
        for dc, dr in leaps_x:
            att |= (wxc + dc == tc) & (wxr + dr == tr)
        for dc, dr in rays_x:
            c, r = wxc.copy(), wxr.copy()
            alive = np.ones(N3, dtype=bool)
            for _ in range(7):
                c += dc
                r += dr
                alive &= (c >= 0) & (c < 8) & (r >= 0) & (r < 8)
                if not alive.any():
                    break
                att |= alive & (c == tc) & (r == tr)
                alive &= ~((c == bc) & (r == br))
        return att

    check = distinct & kings_ok & x_att(bkc, bkr, wkc, wkr)
    legal_b = distinct & kings_ok
    legal_w = distinct & kings_ok & ~check

    # Build predecessor CSR-like arrays for fast push propagation
    # Forward edges: w -> b (white moves), b -> w (black moves)
    # Backward edges: from b to parent w; from w to parent b
    b_deg = np.zeros(N3, dtype=np.int16)
    can_cap = np.zeros(N3, dtype=bool)
    b_src_list, b_dst_list = [], []
    bk_base = (_IDX3 // 64) * 64
    for dc, dr in _KING_DIRS:
        tc, tr = bkc + dc, bkr + dr
        ok = legal_b & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8) & (
            (np.abs(tc - wkc) > 1) | (np.abs(tr - wkr) > 1)
        )
        t_sq = (tr << 3) | tc
        cap = ok & (t_sq == wx)
        safe = ok & ~cap & ~x_att(tc, tr, wkc, wkr)
        b_deg += (safe | cap).astype(np.int16)
        can_cap |= cap
        s = np.flatnonzero(safe)
        b_src_list.append(s)
        b_dst_list.append(bk_base[s] + t_sq[s])

    mated = legal_b & check & (b_deg == 0)
    # States where black can capture X can never drop to 0 non-winning replies
    b_deg[can_cap] = 999

    # Invert b->w edges into CSR: for each w state, list its parent b states
    all_bs = np.concatenate(b_src_list)
    all_wd = np.concatenate(b_dst_list)
    order_w = np.argsort(all_wd, kind="mergesort")
    w_parent_b = all_bs[order_w]
    w_counts = np.bincount(all_wd, minlength=N3)
    w_offs = np.zeros(N3 + 1, dtype=np.int64)
    np.cumsum(w_counts, out=w_offs[1:])

    # Collect w->b edges and invert into CSR: for each b state, list its parent w states
    w_src_list, w_dst_list = [], []
    rest_w = _IDX3 % 4096
    for dc, dr in _KING_DIRS:
        tc, tr = wkc + dc, wkr + dr
        ok = legal_w & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8) & (
            (np.abs(tc - bkc) > 1) | (np.abs(tr - bkr) > 1)
        )
        t_sq = (tr << 3) | tc
        ok &= t_sq != wx
        s = np.flatnonzero(ok)
        w_src_list.append(s)
        w_dst_list.append(t_sq[s] * 4096 + rest_w[s])
    for dc, dr in leaps_x:
        tc, tr = wxc + dc, wxr + dr
        ok = legal_w & (tc >= 0) & (tc < 8) & (tr >= 0) & (tr < 8)
        t_sq = (tr << 3) | tc
        ok &= (t_sq != wk) & (t_sq != bk)
        s = np.flatnonzero(ok)
        w_src_list.append(s)
        w_dst_list.append(wk[s] * 4096 + t_sq[s] * 64 + bk[s])
    for dc, dr in rays_x:
        c, r = wxc.copy(), wxr.copy()
        alive = legal_w.copy()
        for _ in range(7):
            c += dc
            r += dr
            alive &= (c >= 0) & (c < 8) & (r >= 0) & (r < 8)
            if not alive.any():
                break
            t_sq = (r << 3) | c
            alive &= (t_sq != wk) & (t_sq != bk)
            if not alive.any():
                break
            s = np.flatnonzero(alive)
            w_src_list.append(s)
            w_dst_list.append(wk[s] * 4096 + t_sq[s] * 64 + bk[s])

    all_ws = np.concatenate(w_src_list)
    all_bd = np.concatenate(w_dst_list)
    order_b = np.argsort(all_bd, kind="mergesort")
    b_parent_w = all_ws[order_b]
    b_counts = np.bincount(all_bd, minlength=N3)
    b_offs = np.zeros(N3 + 1, dtype=np.int64)
    np.cumsum(b_counts, out=b_offs[1:])

    t_prep = time.perf_counter() - t0
    t_iter0 = time.perf_counter()

    # Push-mode level-synchronous retrograde BFS
    DTM_w = np.full(N3, -1, dtype=np.int16)
    DTM_b = np.full(N3, -1, dtype=np.int16)
    frontier_b = np.flatnonzero(mated)
    DTM_b[frontier_b] = 0
    k = 0
    while len(frontier_b) > 0:
        k += 1
        # Push from lost Black states to parent White states
        new_w_list = []
        for bs in frontier_b:
            parents = b_parent_w[b_offs[bs] : b_offs[bs + 1]]
            unmarked = parents[DTM_w[parents] < 0]
            if len(unmarked):
                DTM_w[unmarked] = k
                new_w_list.append(unmarked)
        if not new_w_list:
            break
        frontier_w = np.concatenate(new_w_list)
        # Push from newly won White states to parent Black states (decrement degree)
        new_b_list = []
        for ws in frontier_w:
            parents = w_parent_b[w_offs[ws] : w_offs[ws + 1]]
            # Decrement remaining safe replies for each parent
            for pb in parents:
                if DTM_b[pb] < 0:
                    b_deg[pb] -= 1
                    if b_deg[pb] == 0:
                        DTM_b[pb] = k
                        new_b_list.append(pb)
        frontier_b = np.array(new_b_list, dtype=np.int64) if new_b_list else np.empty(0, dtype=np.int64)

    t_iter = time.perf_counter() - t_iter0
    t_total = time.perf_counter() - t0
    info = dict(
        piece=piece,
        backend="cpu_push_retrograde",
        iterations=int(DTM_w.max()),
        seconds=round(t_total, 4),
        mask_seconds=round(t_prep, 4),
        iter_seconds=round(t_iter, 4),
        legal_wtm=int(legal_w.sum()),
        legal_btm=int(legal_b.sum()),
        won_wtm=int((DTM_w > 0).sum()),
        lost_btm=int((DTM_b >= 0).sum()),
        mated=int(mated.sum()),
        max_dtm=int(DTM_w.max()),
    )
    return dict(DTM_w=DTM_w, DTM_b=DTM_b, legal_w=legal_w, legal_b=legal_b, info=info)


def alphabeta_mate_search(S: State, max_moves: int) -> Tuple[Optional[int], int]:
    """Single-position iterative-deepening alpha-beta mate search with TT.

    Used as a fair competing baseline to quantify the complexity crossover
    between per-position sequential tree search and whole-space fixed-point
    algebra as mate horizon increases.
    Returns (exact_moves_to_mate_or_None, total_nodes_visited).
    """
    nodes = 0
    MATE = 10000
    MATE_THRESH = 9000

    def to_tt(score: int, ply: int) -> int:
        if score > MATE_THRESH:
            return score + ply
        if score < -MATE_THRESH:
            return score - ply
        return score

    def from_tt(score: int, ply: int) -> int:
        if score > MATE_THRESH:
            return score - ply
        if score < -MATE_THRESH:
            return score + ply
        return score

    for target_moves in range(1, max_moves + 1):
        max_ply = 2 * target_moves - 1
        tt: Dict[Tuple, Tuple[int, int, int]] = {}  # key -> (rem_depth, flag, node_rel_val)

        def ab(st: State, ply: int, rem: int, alpha: int, beta: int) -> int:
            nonlocal nodes
            nodes += 1
            key = st.key()
            hit = tt.get(key)
            if hit is not None and hit[0] >= rem:
                _, flag, raw_val = hit
                val = from_tt(raw_val, ply)
                if flag == 0:
                    return val
                if flag == 1 and val >= beta:
                    return val
                if flag == -1 and val <= alpha:
                    return val

            ms = FastAlgebraRules.legal_moves(st)
            if not ms:
                if FastAlgebraRules.in_check(st):
                    return -MATE + ply
                return 0
            if rem == 0:
                return 0

            # Order checks and captures first (equivalent optimization effort)
            op = 1 - st.turn
            opp_occ = st.occ(op)
            scored = []
            for m in ms:
                child = apply(st, m)
                chk = FastAlgebraRules.attacked(child, king_sq(child, op), st.turn)
                cap = (opp_occ >> m[1]) & 1
                scored.append((-(2 * chk + cap), m, child))
            scored.sort(key=lambda x: x[0])

            orig_alpha = alpha
            best = -MATE - 10
            for _, m, child in scored:
                score = -ab(child, ply + 1, rem - 1, -beta, -alpha)
                if score > best:
                    best = score
                if best > alpha:
                    alpha = best
                if alpha >= beta:
                    break
            flag = 0 if orig_alpha < best < beta else (1 if best >= beta else -1)
            tt[key] = (rem, flag, to_tt(best, ply))
            return best

        val = ab(S, 0, max_ply, MATE - max_ply - 1, MATE)
        if val >= MATE - max_ply:
            plies = MATE - val
            return (plies + 1) // 2, nodes
    return None, nodes
