"""
Transferable Winning Function Q(S, m), k-round tropical Bellman backups,
exhaustive all-starts forcing verification, and Predict / Carry / Reset.

Preserves P. C. O'Brien's exact original Algebra Chess formulations:
  - 7-feature geometric basis: (mob, chk, cen, kk, box, xk, xw)
  - 11-feature rich basis: + (cut, opp, edge, min_side)
  - OLS linear and degree-2 polynomial fits
  - Pairwise descent ranking fit
  - Whole-space k-round tropical Bellman backup operator T^k
  - Constructive all-replies forcing verification (`evaluate_all_starts`)
  - Predict / Carry / Reset controller (`WinningPath`)

Implements separately for matched empirical comparison:
  - Collinearity-cleaned Ridge-regularized quadratic Q (`fit_ridge_quadratic`)
  - One-sided admissible lower-bound Q (`fit_admissible_lower_bound`) to test
    Knaster-Tarski monotone convergence under T^k
  - Direct Lyapunov strict-descent Q (`fit_lyapunov_descent`)
  - Joint multi-ending Q (`fit_joint_q`) and 4-piece geometric features
    (including algebraic bishop-parity corner distance for KBNK/KBBK)
  - Tablebase compression accounting (`tablebase_compression_metrics`)
"""
from __future__ import annotations

from dataclasses import dataclass
import io
import json
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple
import zlib

import numpy as np
from scipy.optimize import minimize

from blunderbust.endgame import N3, _BK3, _IDX3, _WK3, _WX3, _attacks_piece_vec, _col, _row
from blunderbust.rules import (
    FastAlgebraRules,
    Move,
    Q as PIECE_Q,
    R as PIECE_R,
    State,
    apply,
    in_check,
    king_sq,
    legal_moves,
    move_uci,
)

FEATS_7 = ["mob", "chk", "cen", "kk", "box", "xk", "xw"]
FEATS_11 = FEATS_7 + ["cut", "opp", "edge", "narrow"]
DRAW_COST = 1000.0

# Minimal small-integer rule-derived winning formulas (post-move features
# [mob, chk, cen, kk, box]):
#   q_int = (const + sum(w_i * feat_i)) / scale
# Note: dividing by scale (or scaling Bellman step +1 by `scale`) keeps pure
# integer arithmetic exact while preserving identical ordering for any scale
# placing q_int in (0, 1).
SMALL_INTEGER_FORMULAS: Dict[str, Dict] = {
    "kqk_3int": dict(
        label="2*kk - cen - chk",
        weights=dict(kk=2, cen=-1, chk=-1),
        const=192,
        scale=32.0,
        n_nonzero=3,
    ),
    "krk_4int": dict(
        label="4*kk + box - cen - 7*chk",
        weights=dict(kk=4, box=1, cen=-1, chk=-7),
        const=192,
        scale=32.0,
        n_nonzero=4,
    ),
    "universal_5int": dict(
        label="6*mob - 5*chk - cen + 2*kk + box",
        weights=dict(mob=6, chk=-5, cen=-1, kk=2, box=1),
        const=151,
        scale=32.0,
        n_nonzero=5,
    ),
}


def eval_small_integer_formula(base7: np.ndarray, formula_key: str, scale: Optional[float] = None) -> np.ndarray:
    """Evaluate one of the minimal small-integer formulas over 7-feature matrix."""
    spec = SMALL_INTEGER_FORMULAS[formula_key]
    idx_map = {name: i for i, name in enumerate(FEATS_7)}
    val = np.full(len(base7), float(spec["const"]), dtype=np.float64)
    for k, coeff in spec["weights"].items():
        val += coeff * base7[:, idx_map[k]]
    denom = float(spec["scale"] if scale is None else scale)
    return val / denom


# ---- Feature extraction (strictly from rule polynomials) -------------------

def extract_features_7(R: Dict, piece: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Original 7 geometric rule-derived features over all 262,144 states."""
    Lb, Lb_cap = R["Lb"], R["Lb_cap"]
    mob = sum(m.astype(np.int16) for m in Lb)
    hang = np.zeros(N3, dtype=bool)
    for m in Lb_cap:
        hang |= m
    chk = _attacks_piece_vec(piece, _WX3, _BK3, [_WK3]).astype(np.int16)
    stale = R["legal_b"] & (chk == 0) & (mob == 0) & ~hang
    bc, br, xc, xr = _col(_BK3), _row(_BK3), _col(_WX3), _row(_WX3)
    cen = (2 * bc - 7) ** 2 + (2 * br - 7) ** 2
    kk = (_col(_WK3) - bc) ** 2 + (_row(_WK3) - br) ** 2
    w = np.where(bc > xc, 7 - xc, np.where(bc < xc, xc, 8))
    h = np.where(br > xr, 7 - xr, np.where(br < xr, xr, 8))
    box = w * h
    xk = (xc - bc) ** 2 + (xr - br) ** 2
    xw = (xc - _col(_WK3)) ** 2 + (xr - _row(_WK3)) ** 2
    base = np.stack([mob, chk, cen, kk, box, xk, xw]).astype(np.float64).T
    return base, hang, stale


def extract_features_11(R: Dict, piece: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Original 11-feature rich geometric basis (+ cut, opp, edge, narrow)."""
    base, hang, stale = extract_features_7(R, piece)
    wc, wr = _col(_WK3), _row(_WK3)
    bc, br = _col(_BK3), _row(_BK3)
    xc, xr = _col(_WX3), _row(_WX3)
    cut = (((xc - wc) * (xc - bc) < 0) | ((xr - wr) * (xr - br) < 0)).astype(np.float64)
    du, dv = bc - wc, br - wr
    opp = (((du == 0) & (np.abs(dv) == 2)) | ((dv == 0) & (np.abs(du) == 2))).astype(np.float64)
    edge = np.minimum(np.minimum(bc, 7 - bc), np.minimum(br, 7 - br)).astype(np.float64)
    w = np.where(bc > xc, 7 - xc, np.where(bc < xc, xc, 8))
    h = np.where(br > xr, 7 - xr, np.where(br < xr, xr, 8))
    narrow = np.minimum(w, h).astype(np.float64)
    return np.hstack([base, np.stack([cut, opp, edge, narrow]).T]), hang, stale


def quadratic_design_raw(base: np.ndarray, cols: Optional[Sequence[int]] = None, drop_chk_sq: bool = False) -> np.ndarray:
    """Build [1, z, z_i*z_j] raw polynomial design matrix.

    Original q_algebra includes chk*chk (index 1,1) which is collinear with chk
    because chk in {0, 1}. Set drop_chk_sq=True for the collinearity-cleaned
    alternative formulation.
    """
    z = base if cols is None else base[:, list(cols)]
    n = z.shape[1]
    parts = [np.ones((len(z), 1), dtype=np.float64), z]
    for i in range(n):
        for j in range(i, n):
            if drop_chk_sq and i == 1 and j == 1:
                continue
            parts.append((z[:, i] * z[:, j])[:, None])
    return np.hstack(parts)


def quadratic_design_standardized(
    base: np.ndarray,
    ref: np.ndarray,
    cols: Optional[Sequence[int]] = None,
    drop_chk_sq: bool = False,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    b = base if cols is None else base[:, list(cols)]
    r = ref if cols is None else ref[:, list(cols)]
    mu = r.mean(axis=0)
    sd = r.std(axis=0) + 1e-9
    z = (b - mu) / sd
    n = z.shape[1]
    parts = [np.ones((len(z), 1), dtype=np.float64), z]
    for i in range(n):
        for j in range(i, n):
            if drop_chk_sq and i == 1 and j == 1:
                continue
            parts.append((z[:, i] * z[:, j])[:, None])
    return np.hstack(parts), mu, sd


# ---- Original OLS linear / quadratic & pairwise ranking fits ---------------

def fit_ols(
    R: Dict,
    base: np.ndarray,
    cols: Sequence[int],
    degree: int = 1,
    raw: bool = False,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """Fit Q by ordinary least squares against DTM_b on all lost btm states."""
    lost = R["legal_b"] & (R["DTM_b"] >= 0)
    y = R["DTM_b"][lost].astype(np.float64)
    if degree == 1:
        Phi_all = np.hstack([np.ones((len(base), 1)), base[:, list(cols)]])
    elif raw:
        Phi_all = quadratic_design_raw(base, cols, drop_chk_sq=False)
    else:
        Phi_all, _, _ = quadratic_design_standardized(base, base[lost], cols, drop_chk_sq=False)
    Phi_tr = Phi_all[lost]
    w, *_ = np.linalg.lstsq(Phi_tr, y, rcond=None)
    pred_tr = Phi_tr @ w
    r2 = float(1.0 - ((y - pred_tr) ** 2).sum() / ((y - y.mean()) ** 2).sum())
    return Phi_all @ w, w, r2


def fit_ridge_quadratic(
    R: Dict,
    base: np.ndarray,
    cols: Sequence[int],
    lam: float = 1.0,
    drop_chk_sq: bool = True,
) -> Tuple[np.ndarray, np.ndarray, float, float]:
    """Alternative formulation: collinearity-cleaned Ridge-regularized quadratic Q.

    Returns (full_pred, weights, r2, condition_number_of_design).
    Note: Ridge penalty is applied to non-intercept weights only.
    """
    lost = R["legal_b"] & (R["DTM_b"] >= 0)
    y = R["DTM_b"][lost].astype(np.float64)
    Phi_all, _, _ = quadratic_design_standardized(base, base[lost], cols, drop_chk_sq=drop_chk_sq)
    Phi_tr = Phi_all[lost]
    d = Phi_tr.shape[1]
    gram = Phi_tr.T @ Phi_tr
    cond = float(np.linalg.cond(Phi_tr))
    reg = np.eye(d, dtype=np.float64) * lam * len(y)
    reg[0, 0] = 0.0  # never regularize intercept
    w = np.linalg.solve(gram + reg, Phi_tr.T @ y)
    pred_tr = Phi_tr @ w
    r2 = float(1.0 - ((y - pred_tr) ** 2).sum() / ((y - y.mean()) ** 2).sum())
    return Phi_all @ w, w, r2, cond


def fit_admissible_lower_bound(
    R: Dict,
    base: np.ndarray,
    cols: Sequence[int],
    degree: int = 1,
    overest_penalty: float = 100.0,
    strict_shift: bool = False,
) -> Tuple[np.ndarray, np.ndarray, Dict[str, float]]:
    """Alternative formulation: one-sided admissible lower-bound Q <= DTM_b.

    Minimizes asymmetric squared loss:
        sum_{s} [ (pred - y)_+^2 * alpha + (y - pred)_+^2 ]
    with alpha = overest_penalty >> 1. If strict_shift=True, subtracts the
    maximum positive residual max(0, pred - y) so pred(s) <= DTM_b(s) holds
    strictly on every lost state, guaranteeing Knaster-Tarski pointwise
    monotonicity T^0 q <= T^1 q <= ... <= DTM_b!
    """
    lost = R["legal_b"] & (R["DTM_b"] >= 0)
    y = R["DTM_b"][lost].astype(np.float64)
    if degree == 1:
        b = base[:, list(cols)]
        mu = b[lost].mean(0)
        sd = b[lost].std(0) + 1e-9
        Phi_all = np.hstack([np.ones((len(base), 1)), (b - mu) / sd])
    else:
        Phi_all, _, _ = quadratic_design_standardized(base, base[lost], cols, drop_chk_sq=True)
    Phi_tr = Phi_all[lost]
    # Warm-start from OLS
    w0, *_ = np.linalg.lstsq(Phi_tr, y, rcond=None)

    def obj_and_grad(w: np.ndarray) -> Tuple[float, np.ndarray]:
        err = Phi_tr @ w - y
        over = np.maximum(err, 0.0)
        under = np.minimum(err, 0.0)
        loss = (overest_penalty * (over ** 2).mean() + (under ** 2).mean()) * 0.5
        grad = (Phi_tr.T @ (overest_penalty * over + under)) / len(y)
        return float(loss), grad

    res = minimize(obj_and_grad, w0, jac=True, method="L-BFGS-B", options={"maxiter": 300})
    w = res.x.copy()
    pred_tr = Phi_tr @ w
    max_over = float(np.maximum(pred_tr - y, 0.0).max())
    if strict_shift and max_over > 0.0:
        w[0] -= max_over + 1e-6
        pred_tr = Phi_tr @ w
    full = np.maximum(Phi_all @ w, 0.0)
    # Mate states always have exact 0
    full = np.where(R["DTM_b"] == 0, 0.0, full)
    pred_tr_c = full[lost]
    stats = dict(
        r2=float(1.0 - ((y - pred_tr_c) ** 2).sum() / ((y - y.mean()) ** 2).sum()),
        mae=float(np.abs(y - pred_tr_c).mean()),
        frac_admissible=float((pred_tr_c <= y + 1e-6).mean()),
        max_overestimate=float(np.maximum(pred_tr_c - y, 0.0).max()),
        strict_shift=bool(strict_shift),
    )
    return full, w, stats


def fit_lyapunov_descent(
    R: Dict,
    base: np.ndarray,
    hang: np.ndarray,
    stale: np.ndarray,
    cols: Sequence[int],
    degree: int = 1,
    n_neg_samples: int = 8,
    margin: float = 0.5,
    l2_reg: float = 1e-3,
    seed: int = 0,
) -> Tuple[np.ndarray, np.ndarray, Dict[str, float]]:
    """Alternative formulation: direct Lyapunov strict-descent + pairwise ranking Q.

    Simultaneously optimizes:
      1. Pairwise ranking: Q(worse_child) - Q(best_child) >= margin (logistic loss)
      2. Lyapunov trajectory descent: Q(best_child_after_reply) <= Q(parent) - 1
         so greedy descent cannot fall into attracting 2-cycles!
    """
    lost = R["legal_b"] & (R["DTM_b"] >= 0)
    if degree == 1:
        b = base[:, list(cols)]
        mu, sd = b[lost].mean(0), b[lost].std(0) + 1e-9
        Phi = ((b - mu) / sd).astype(np.float64)
    else:
        Phi_full, _, _ = quadratic_design_standardized(base, base[lost], cols, drop_chk_sq=True)
        Phi = Phi_full[:, 1:]  # drop intercept (translation-invariant)

    DB = np.where(R["DTM_b"] >= 0, R["DTM_b"], 999).astype(np.int32)
    won = np.flatnonzero(R["DTM_w"] > 0)
    rest = _IDX3 % 4096
    ch = []
    for t in range(64):
        ch.append(np.where(R["LwK"][t], t * 4096 + rest, -1)[won])
        ch.append(np.where(R["LwX"][t], _WK3 * 4096 + t * 64 + _BK3, -1)[won])
    C = np.stack(ch, axis=1)
    dC = np.where(C >= 0, DB[np.maximum(C, 0)], 10 ** 6)
    min_dC = dC.min(axis=1)
    best = C[np.arange(len(won)), dC.argmin(axis=1)]

    rng = np.random.default_rng(seed)
    P_list, N_list = [], []
    for _ in range(n_neg_samples):
        pick = rng.integers(0, C.shape[1], len(won))
        c = C[np.arange(len(won)), pick]
        ok = (c >= 0) & (dC[np.arange(len(won)), pick] > min_dC) & ~(hang[np.maximum(c, 0)] | stale[np.maximum(c, 0)])
        P_list.append(best[ok])
        N_list.append(c[ok])
    P_idx = np.concatenate(P_list)
    N_idx = np.concatenate(N_list)
    D_rank = Phi[N_idx] - Phi[P_idx]  # want w . D_rank > margin

    # Also build Lyapunov descent pairs along optimal replies:
    # From lost btm state s_b -> optimal black reply s_w -> optimal white move s_b'
    # Require Q(s_b) - Q(s_b') >= margin!
    _, _, reply = build_graph_edges(R)
    non_mate_lost = np.flatnonzero(lost & (R["DTM_b"] > 0))
    rep_w = reply[non_mate_lost]
    ok_lyap = (rep_w >= 0) & (R["DTM_w"][np.maximum(rep_w, 0)] > 0)
    # Map won wtm state -> best btm child
    best_of_w = np.full(N3, -1, dtype=np.int32)
    best_of_w[won] = best
    parent_b = non_mate_lost[ok_lyap]
    child_b = best_of_w[rep_w[ok_lyap]]
    valid_lyap = child_b >= 0
    D_lyap = Phi[parent_b[valid_lyap]] - Phi[child_b[valid_lyap]]  # want w . D_lyap > margin

    w0 = np.zeros(Phi.shape[1], dtype=np.float64)

    def obj_and_grad(w: np.ndarray) -> Tuple[float, np.ndarray]:
        m_r = D_rank @ w - margin
        m_l = D_lyap @ w - margin
        # Stable softplus: log(1 + exp(-m))
        loss_r = np.logaddexp(0.0, -m_r).mean()
        loss_l = np.logaddexp(0.0, -m_l).mean()
        sig_r = 1.0 / (1.0 + np.exp(np.clip(m_r, -30.0, 30.0)))
        sig_l = 1.0 / (1.0 + np.exp(np.clip(m_l, -30.0, 30.0)))
        grad_r = -(D_rank.T @ sig_r) / len(D_rank)
        grad_l = -(D_lyap.T @ sig_l) / len(D_lyap)
        loss = float(loss_r + loss_l + 0.5 * l2_reg * np.dot(w, w))
        grad = grad_r + grad_l + l2_reg * w
        return loss, grad

    res = minimize(obj_and_grad, w0, jac=True, method="L-BFGS-B", options={"maxiter": 250})
    w = res.x
    q_raw = Phi @ w
    # Scale to match DTM range [1, max_dtm] for clean k-round backup interplay
    q_lost = q_raw[lost]
    # Fit affine calibration a * q_raw + b to DTM_b (preserving exact ordering since a > 0!)
    cov = np.cov(q_lost, R["DTM_b"][lost].astype(np.float64))
    scale = max(0.1, float(cov[0, 1] / (cov[0, 0] + 1e-12)))
    shift = float(R["DTM_b"][lost].mean() - scale * q_lost.mean())
    q = np.maximum(0.5, scale * q_raw + shift)
    q = np.where(R["DTM_b"] == 0, 0.0, q)
    stats = dict(
        pair_acc=float(((D_rank @ w) > 0).mean()),
        lyap_descent_rate=float(((D_lyap @ w) > 0).mean()),
        weight_norm=float(np.linalg.norm(w)),
        scale=scale,
    )
    return q, w, stats


# ---- k-Round Tropical Bellman Backup Operator T^k --------------------------

def k_round_backup(
    R: Dict,
    vb0: np.ndarray,
    hang: np.ndarray,
    stale: np.ndarray,
    max_k: int,
) -> List[np.ndarray]:
    """Apply K rounds of the exact tropical Bellman backup operator T^k.

    Preserves exact semantics of `q_backup.backups`:
      Vb_0(s) = 0 if mated, DRAW_COST if hang or stale, else vb0(s)
      Vw_j(s) = 1 + min_{white moves} Vb_j(child)
      Vb_{j+1}(s) = max_{black moves} Vw_j(child)  (capture of X -> DRAW_COST)
    Returns list [Vb_0, Vb_1, ..., Vb_K].
    """
    mated = R["DTM_b"] == 0
    vb = np.where(mated, 0.0, np.where(hang | stale, DRAW_COST, vb0)).astype(np.float64)
    out = [vb.copy()]
    rest = _IDX3 % 4096
    bk_base = (_IDX3 // 64) * 64
    for _ in range(max_k):
        vw = np.full(N3, np.inf, dtype=np.float64)
        for t in range(64):
            m = R["LwK"][t]
            vw[m] = np.minimum(vw[m], vb[(t * 4096 + rest)[m]])
            m = R["LwX"][t]
            vw[m] = np.minimum(vw[m], vb[(_WK3 * 4096 + t * 64 + _BK3)[m]])
        vw = 1.0 + vw
        vbn = np.full(N3, -np.inf, dtype=np.float64)
        for t in range(64):
            m = R["Lb"][t]
            vbn[m] = np.maximum(vbn[m], vw[(bk_base + t)[m]])
            m = R["Lb_cap"][t]
            vbn[m] = DRAW_COST
        vbn = np.where(mated, 0.0, np.where(stale, DRAW_COST, vbn))
        vbn[~R["legal_b"]] = DRAW_COST
        vb = vbn
        out.append(vb.copy())
    return out


# ---- Constructive Exhaustive All-Starts Evaluation -------------------------

def build_graph_edges(R: Dict):
    """Build exact edge lists preserving original white_children/black_children tie order."""
    white, black = [], []
    for t in range(64):
        s = np.flatnonzero(R["LwK"][t])
        white.append((s, t * 4096 + s % 4096))
        s = np.flatnonzero(R["LwX"][t])
        white.append((s, (s // 4096) * 4096 + t * 64 + s % 64))
        s = np.flatnonzero(R["Lb"][t])
        black.append((s, (s // 64) * 64 + t))
    reply = np.full(N3, -1, dtype=np.int32)
    longest = np.full(N3, -1, dtype=np.int16)
    for s, child in black:
        take = R["DTM_w"][child] > longest[s]
        reply[s[take]] = child[take]
        longest[s[take]] = R["DTM_w"][child[take]]
    return white, black, reply


def evaluate_all_starts(
    R: Dict,
    graph,
    cost: np.ndarray,
    hang: np.ndarray,
    stale: np.ndarray,
    max_moves: int = 100,
) -> Dict:
    """Exhaustive constructive forcing check across ALL won starts.

    Measures:
      - dtm_defender: starts mated against longest-DTM defender within max_moves
      - all_replies: starts GUARANTEED mated against EVERY legal Black reply
                     (constructive fixed-point acyclicity proof!)
      - optimal_length: starts mated in exact minimum DTM moves
      - direct_2cycles: number of states caught in immediate 2-cycles under DTM defender
      - max_mating_moves: worst-case moves against longest-DTM defender
      - mean_excess_moves: average moves above exact DTM on converted starts
    """
    white, black, reply = graph
    starts = np.flatnonzero(R["DTM_w"] > 0)
    choice = np.full(N3, -1, dtype=np.int32)
    best = np.full(N3, np.inf, dtype=np.float64)
    for s, c in white:
        take = cost[c] < best[s]
        choice[s[take]] = c[take]
        best[s[take]] = cost[c[take]]

    c = choice[starts]
    mate = R["DTM_b"] == 0
    immediate = mate[c]
    live = ~(hang[c] | stale[c] | immediate)

    # Count direct 2-cycles under DTM defender: next_w(next_w(s)) == s
    next_w = np.full(N3, -1, dtype=np.int32)
    live_starts = starts[live]
    next_w[live_starts] = reply[c[live]]
    step1 = next_w[live_starts]
    step2 = np.where(step1 >= 0, next_w[np.maximum(step1, 0)], -1)
    direct_2cycles = int(((step2 == live_starts) & (step1 != live_starts)).sum())

    # Single-step true-DTM strict drop rate
    step_drop = int(((R["DTM_b"][c] >= 0) & (R["DTM_b"][c] < R["DTM_w"][starts])).sum())

    d = np.zeros(N3, dtype=np.int16)
    forced = np.zeros(N3, dtype=bool)
    d[starts[immediate]] = 1
    forced[starts[immediate]] = True
    for k in range(2, max_moves + 1):
        previous = d[reply[c]]
        new = live & (previous > 0) & (d[starts] == 0)
        d[starts[new]] = k
        all_lose = np.ones(N3, dtype=bool)
        for s, child in black:
            all_lose[s] &= forced[child]
        additional = live & all_lose[c] & ~forced[starts]
        forced[starts[additional]] = True
        if not additional.any() and not new.any():
            break

    converted = d[starts] > 0
    excess = (d[starts[converted]] - R["DTM_w"][starts[converted]]).astype(np.float64)
    return dict(
        starts=int(len(starts)),
        dtm_defender=int(np.count_nonzero(d)),
        dtm_defender_pct=round(100.0 * int(np.count_nonzero(d)) / len(starts), 3),
        all_replies=int(forced.sum()),
        all_replies_pct=round(100.0 * int(forced.sum()) / len(starts), 3),
        optimal_length=int((d[starts] == R["DTM_w"][starts]).sum()),
        direct_draws=int((hang[c] | stale[c]).sum()),
        direct_2cycles=direct_2cycles,
        single_step_drop_pct=round(100.0 * step_drop / len(starts), 2),
        max_mating_moves=int(d.max()),
        mean_excess_moves=round(float(excess.mean()) if len(excess) else 0.0, 3),
    )


def evaluate_anytie_all_starts(
    R: Dict,
    graph,
    cost: np.ndarray,
    hang: np.ndarray,
    stale: np.ndarray,
    max_moves: int = 100,
) -> Dict:
    """Worst-case tie-breaking constructive all-replies forcing proof.

    Admits a start iff EVERY tied-best attacking move avoids draws and leads
    exclusively to already-admitted states against EVERY legal Black reply.
    """
    white, black, _ = graph
    starts = np.flatnonzero(R["DTM_w"] > 0)
    best = np.full(N3, np.inf, dtype=np.float64)
    for s, c in white:
        best[s] = np.minimum(best[s], cost[c])
    mate = R["DTM_b"] == 0
    bad_child = hang | stale

    tied_edges = []
    has_bad = np.zeros(N3, dtype=bool)
    all_tied_mate = np.ones(N3, dtype=bool)
    for s, c in white:
        mask = np.abs(cost[c] - best[s]) <= 1e-12
        if mask.any():
            ts, tc = s[mask], c[mask]
            tied_edges.append((ts, tc))
            has_bad[ts] |= bad_child[tc]
            all_tied_mate[ts] &= mate[tc]

    forced = np.zeros(N3, dtype=bool)
    forced[starts] = (~has_bad[starts]) & all_tied_mate[starts]
    for _ in range(max_moves):
        all_lose = np.ones(N3, dtype=bool)
        for s, ch in black:
            all_lose[s] &= forced[ch]
        good_child = mate | (~bad_child & all_lose)
        ok_start = ~has_bad
        for ts, tc in tied_edges:
            ok_start[ts] &= good_child[tc]
        add = ok_start[starts] & ~forced[starts]
        forced[starts[add]] = True
        if not add.any():
            break
    n_f = int(forced.sum())
    return dict(
        starts=int(len(starts)),
        anytie_all_replies=n_f,
        anytie_all_replies_pct=round(100.0 * n_f / len(starts), 3),
    )


def evaluate_sometie_all_starts(
    R: Dict,
    graph,
    cost: np.ndarray,
    hang: np.ndarray,
    stale: np.ndarray,
    max_moves: int = 100,
) -> Dict:
    """Best-case tie-breaking constructive all-replies forcing proof.

    Admits a start iff AT LEAST ONE tied-best attacking move avoids draws and
    leads exclusively to already-admitted states against EVERY legal Black reply.
    States excluded here are provably beyond tie-resolution repair.
    """
    white, black, _ = graph
    starts = np.flatnonzero(R["DTM_w"] > 0)
    best = np.full(N3, np.inf, dtype=np.float64)
    for s, c in white:
        best[s] = np.minimum(best[s], cost[c])
    mate = R["DTM_b"] == 0
    bad_child = hang | stale

    tied_edges = []
    has_mate = np.zeros(N3, dtype=bool)
    for s, c in white:
        mask = np.abs(cost[c] - best[s]) <= 1e-12
        if mask.any():
            ts, tc = s[mask], c[mask]
            tied_edges.append((ts, tc))
            has_mate[ts] |= mate[tc]

    forced = np.zeros(N3, dtype=bool)
    forced[starts] = has_mate[starts]
    for _ in range(max_moves):
        all_lose = np.ones(N3, dtype=bool)
        for s, ch in black:
            all_lose[s] &= forced[ch]
        good_child = mate | (~bad_child & all_lose)
        ok_start = np.zeros(N3, dtype=bool)
        for ts, tc in tied_edges:
            ok_start[ts] |= good_child[tc]
        add = ok_start[starts] & ~forced[starts]
        forced[starts[add]] = True
        if not add.any():
            break
    n_f = int(forced.sum())
    return dict(
        starts=int(len(starts)),
        sometie_all_replies=n_f,
        sometie_all_replies_pct=round(100.0 * n_f / len(starts), 3),
        beyond_tie_repair=int(len(starts)) - n_f,
    )


# ---- Tablebase Compression Accounting --------------------------------------

def tablebase_compression_metrics(
    DTM_w: np.ndarray,
    DTM_b: np.ndarray,
    n_q_weights: int,
    float_bytes: int = 8,
) -> Dict[str, float]:
    """Compare raw/zlib exact tablebase size against Q-polynomial parameter size."""
    raw_bytes = int(DTM_w.nbytes + DTM_b.nbytes)
    # Compact uint8 representation (values -1..254 shifted by +1 -> 1 byte/entry)
    u8_raw = int(DTM_w.size + DTM_b.size)
    buf = io.BytesIO()
    np.savez_compressed(buf, DTM_w=DTM_w, DTM_b=DTM_b)
    npz_bytes = buf.tell()
    u8_zlib = len(zlib.compress((DTM_w + 1).astype(np.uint8).tobytes() + (DTM_b + 1).astype(np.uint8).tobytes(), level=9))
    q_bytes = n_q_weights * float_bytes
    return dict(
        raw_int16_bytes=raw_bytes,
        raw_uint8_bytes=u8_raw,
        npz_compressed_bytes=npz_bytes,
        uint8_zlib9_bytes=u8_zlib,
        q_model_bytes=q_bytes,
        ratio_vs_raw_int16=round(raw_bytes / q_bytes, 1),
        ratio_vs_uint8_zlib9=round(u8_zlib / q_bytes, 1),
        ratio_vs_npz=round(npz_bytes / q_bytes, 1),
    )


# ---- Predict / Carry / Reset Online Controller (WinningPath) ---------------

def _dist2(s: int, t: int) -> int:
    return ((s & 7) - (t & 7)) ** 2 + ((s >> 3) - (t >> 3)) ** 2


def position_features_7(after: State, x_sq: int, replies: Sequence[Move]) -> Tuple[int, ...]:
    """Compute the 7 geometric features directly from a board State."""
    attacker = king_sq(after, 1 - after.turn)
    defender = king_sq(after, after.turn)
    c, r = defender & 7, defender >> 3
    xc, xr = x_sq & 7, x_sq >> 3

    def fence(a_v: int, b_v: int) -> int:
        return 7 - b_v if a_v > b_v else b_v if a_v < b_v else 8

    return (
        len(replies),
        FastAlgebraRules.in_check(after),
        (2 * c - 7) ** 2 + (2 * r - 7) ** 2,
        _dist2(attacker, defender),
        fence(c, xc) * fence(r, xr),
        _dist2(x_sq, defender),
        _dist2(x_sq, attacker),
    )


class WinningPath:
    """Predict / Carry / Reset algebraic endgame controller.

    Preserves P. C. O'Brien's exact `winning_path.py` protocol:
      - Selects attacker's best move under either exact solved tables or
        a shared polynomial Q(S, m).
      - Simultaneously predicts opponent's strongest resistance move AND
        caches the already-computed continuation move.
      - On `step(actual_reply)`: if actual_reply == prediction, carries the
        cached continuation with ZERO re-evaluation (`event == "carry"`).
        Otherwise resets and recalculates (`event == "reset"`).
    """

    def __init__(
        self,
        S: State,
        weights: Optional[Sequence[float]] = None,
        exact_tables: Optional[Dict[str, Tuple[np.ndarray, np.ndarray]]] = None,
    ) -> None:
        if S.occ().bit_count() != 3 or S.castle or S.ep >= 0 or not (S.bb[S.turn][PIECE_R] or S.bb[S.turn][PIECE_Q]):
            raise ValueError("Start with attacking side to move in KQK or KRK without castling/ep.")
        self.piece = PIECE_Q if S.bb[S.turn][PIECE_Q] else PIECE_R
        self.piece_char = "Q" if self.piece == PIECE_Q else "R"
        self.s = S
        self.w = tuple(weights) if weights is not None else None
        self.exact_tables = exact_tables
        if self.w is None and self.exact_tables is None:
            raise ValueError("Provide either polynomial `weights` or `exact_tables`.")
        self.prediction: Optional[Move] = None
        self.next_move: Optional[Move] = None
        self.after: Optional[State] = None
        self.evals_total = 0
        self.evals_carried = 0

    def _exact_distance(self, after: State) -> Optional[int]:
        assert self.exact_tables is not None
        _, dtm_b = self.exact_tables[self.piece_char]
        owner = 1 - after.turn
        x_bb = after.bb[owner][self.piece]
        if not x_bb:
            return None
        idx = 4096 * king_sq(after, owner) + 64 * (x_bb.bit_length() - 1) + king_sq(after, after.turn)
        rem = int(dtm_b[idx])
        return None if rem < 0 else 2 * rem + 1

    def score_after(self, after: State) -> float:
        """Higher is better for the attacker."""
        if self.w is None:
            d = self._exact_distance(after)
            return -(d if d is not None else 1e6)
        x = after.bb[1 - after.turn][self.piece].bit_length() - 1
        replies = FastAlgebraRules.legal_moves(after)
        if not replies:
            return 1e6 if FastAlgebraRules.in_check(after) else -1e6
        if any(m[1] == x for m in replies):
            return -1e6
        f = position_features_7(after, x, replies)
        if len(self.w) == 8:
            phi = [1.0, *f]
        elif len(self.w) == 36:
            phi = [1.0, *f] + [f[i] * f[j] for i in range(7) for j in range(i, 7)]
        else:
            raise ValueError(f"Unsupported weight vector length: {len(self.w)}")
        return -sum(a_v * b_v for a_v, b_v in zip(self.w, phi))

    def best_move(self, S: State) -> Tuple[Move, float]:
        self.evals_total += 1
        moves = sorted(
            FastAlgebraRules.legal_moves(S),
            key=lambda m: (m[1], m[0] != king_sq(S, S.turn)),
        )
        if self.w is None:
            def _exact_key(m: Move) -> Tuple[float, int]:
                ch = apply(S, m)
                d = self._exact_distance(ch)
                return (float(d) if d is not None else 1e6, -FastAlgebraRules.in_check(ch))

            best_m = min(moves, key=_exact_key)
            return best_m, self.score_after(apply(S, best_m))
        return max(((m, self.score_after(apply(S, m))) for m in moves), key=lambda row: row[1])

    def step(self, reply_uci: Optional[str] = None) -> Dict:
        event = "initial"
        move: Optional[Move] = None
        if reply_uci is not None:
            if self.after is None or self.prediction is None:
                raise ValueError("No outstanding prediction.")
            legal_r = FastAlgebraRules.legal_moves(self.after)
            actual = next((m for m in legal_r if move_uci(m) == reply_uci), None)
            if actual is None:
                raise ValueError(f"Illegal reply: {reply_uci}")
            self.s = apply(self.after, actual)
            if actual == self.prediction:
                event = "carry"
                move = self.next_move
                self.evals_carried += 1
            else:
                event = "reset"

        self.prediction = None
        self.next_move = None
        if self.s.occ().bit_count() == 2:
            return dict(event=event, result="bare kings")
        if move is None:
            move, _ = self.best_move(self.s)
        self.after = apply(self.s, move)
        out = dict(event=event, move=move_uci(move))
        replies = FastAlgebraRules.legal_moves(self.after)
        if not replies:
            out["result"] = "mate" if FastAlgebraRules.in_check(self.after) else "stalemate"
            return out

        def evaluate_reply(m: Move):
            st = apply(self.after, m)
            if st.occ().bit_count() == 2:
                return -1e6, m, None
            cont, val = self.best_move(st)
            return val, m, cont

        _, self.prediction, self.next_move = min(
            (evaluate_reply(r) for r in replies), key=lambda item: item[0]
        )
        out["predict"] = move_uci(self.prediction)
        out["continuation"] = move_uci(self.next_move) if self.next_move else None
        return out
