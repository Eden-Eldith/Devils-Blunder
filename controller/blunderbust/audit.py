"""
Exact Algebraic Auditing API & Optional External Scorer Protocol.

Provides standalone algebraic auditing of any chess move, policy, or engine
output against Blunderbust's exact rule equations, check/reply masks, and
solved endgame tables. Optional external evaluators (heuristic or neural) can
be plugged into `AlgebraicGuardrail` without coupling Blunderbust to any neural
network dependency.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Protocol, Sequence, Tuple

import numpy as np

from blunderbust.masks import check_masks
from blunderbust.rules import (
    FastAlgebraRules,
    Move,
    Q,
    R,
    State,
    apply,
    in_check,
    king_sq,
    legal_moves,
    move_uci,
)


class ExternalScorer(Protocol):
    """Optional pluggable scoring interface (heuristic, classical, or neural).

    Blunderbust itself is 100% standalone algebra; this protocol demonstrates
    how an external scorer can consume Blunderbust's exact algebraic guardrails
    and endgame overrides without modifying Blunderbust's core.
    """

    def score_moves(self, state: State, moves: Sequence[Move]) -> Dict[Move, float]:
        ...


@dataclass
class EndgameMoveAudit:
    fen: str
    move_uci: str
    endgame: str
    attacker_to_move: bool
    position_dtm_moves: Optional[int]
    move_preserves_win: Optional[bool]
    move_is_shortest_mate: Optional[bool]
    immediate_mate_available: bool
    took_immediate_mate: bool
    draw_available_for_defender: bool
    took_draw: bool


def audit_endgame_move(
    S: State,
    move: Move,
    tables: Dict[str, Tuple[np.ndarray, np.ndarray]],
) -> EndgameMoveAudit:
    """Audit a single move in KQK or KRK against exact solved DTM tables."""
    if S.occ().bit_count() != 3 or S.castle or S.ep >= 0:
        raise ValueError("Position must be a 3-piece endgame without castling/ep.")
    owner = None
    piece = None
    for col in (0, 1):
        for p in (Q, R):
            if S.bb[col][p]:
                owner, piece = col, p
                break
        if owner is not None:
            break
    if owner is None or piece is None:
        raise ValueError("Position is not KQK or KRK.")

    kind = "KQK" if piece == Q else "KRK"
    dtm_w, dtm_b = tables[kind]
    attacking = S.turn == owner
    wk = king_sq(S, owner)
    wx = S.bb[owner][piece].bit_length() - 1
    bk = king_sq(S, 1 - owner)
    idx = wk * 4096 + wx * 64 + bk

    child = apply(S, move)
    if attacking:
        pos_dtm = int(dtm_w[idx])
        c_wk = king_sq(child, owner)
        c_wx = child.bb[owner][piece].bit_length() - 1
        c_bk = king_sq(child, 1 - owner)
        c_dtm = int(dtm_b[c_wk * 4096 + c_wx * 64 + c_bk])
        return EndgameMoveAudit(
            fen=S.to_fen(),
            move_uci=move_uci(move),
            endgame=kind,
            attacker_to_move=True,
            position_dtm_moves=pos_dtm if pos_dtm > 0 else None,
            move_preserves_win=(c_dtm >= 0),
            move_is_shortest_mate=(pos_dtm > 0 and c_dtm >= 0 and c_dtm + 1 == pos_dtm),
            immediate_mate_available=(pos_dtm == 1),
            took_immediate_mate=(c_dtm == 0),
            draw_available_for_defender=False,
            took_draw=False,
        )
    else:
        pos_dtm = int(dtm_b[idx])
        draw_avail = pos_dtm < 0
        captured_x = child.bb[owner][piece] == 0
        if captured_x:
            took_draw = True
        else:
            c_wk = king_sq(child, owner)
            c_wx = child.bb[owner][piece].bit_length() - 1
            c_bk = king_sq(child, 1 - owner)
            took_draw = int(dtm_w[c_wk * 4096 + c_wx * 64 + c_bk]) < 0
        return EndgameMoveAudit(
            fen=S.to_fen(),
            move_uci=move_uci(move),
            endgame=kind,
            attacker_to_move=False,
            position_dtm_moves=pos_dtm if pos_dtm >= 0 else None,
            move_preserves_win=None,
            move_is_shortest_mate=None,
            immediate_mate_available=False,
            took_immediate_mate=False,
            draw_available_for_defender=draw_avail,
            took_draw=took_draw,
        )


def algebraic_select_move(
    S: State,
    tables: Optional[Dict[str, Tuple[np.ndarray, np.ndarray]]] = None,
    fallback_scorer: Optional[ExternalScorer] = None,
) -> Tuple[Move, str]:
    """Select a move using exact algebraic rules first, falling back only when undecided.

    Priority:
      1. Exact solved 3-piece endgame table (if position is KQK/KRK and tables provided).
      2. Immediate checkmate proven via per-check reply mask R_m = 0.
      3. Filter out any move that allows an immediate opponent mate-in-1 (R_m' = 0).
      4. Optional external scorer (if provided) or algebraic check/capture heuristic.
    Returns (selected_move, decision_source).
    """
    moves = FastAlgebraRules.legal_moves(S)
    if not moves:
        raise ValueError("No legal moves available.")

    # 1. Exact endgame table override
    if tables is not None and S.occ().bit_count() == 3 and not S.castle and S.ep < 0:
        for owner in (0, 1):
            for p, kind in ((Q, "KQK"), (R, "KRK")):
                if S.bb[owner][p] and kind in tables:
                    dtm_w, dtm_b = tables[kind]
                    attacking = S.turn == owner
                    scored = []
                    for m in moves:
                        ch = apply(S, m)
                        if not ch.bb[owner][p]:
                            scored.append((None, m))
                            continue
                        idx = (
                            king_sq(ch, owner) * 4096
                            + (ch.bb[owner][p].bit_length() - 1) * 64
                            + king_sq(ch, 1 - owner)
                        )
                        rem = int(dtm_b[idx] if attacking else dtm_w[idx])
                        scored.append((None if rem < 0 else rem, m))
                    if attacking:
                        wins = [(d, m) for d, m in scored if d is not None]
                        if wins:
                            return min(wins, key=lambda x: x[0])[1], f"exact_table_{kind}"
                    else:
                        draws = [m for d, m in scored if d is None]
                        if draws:
                            return draws[0], f"exact_table_{kind}_draw"
                        return max(scored, key=lambda x: x[0])[1], f"exact_table_{kind}_longest"

    # 2. Immediate checkmate via dual-domain check reply mask (L & 2)
    lengths, _, _, replies = check_masks(S)
    if lengths & 2:
        for m, r_mask in replies.items():
            if r_mask == 0:
                return m, "algebraic_mate_in_1"

    # 3. Algebraic mate-in-1 veto: reject moves that allow opponent mate-in-1
    safe_moves = []
    for m in moves:
        ch = apply(S, m)
        c_len, _, _, _ = check_masks(ch)
        if not (c_len & 2):
            safe_moves.append(m)
    pool = safe_moves if safe_moves else moves

    # 4. Optional external scorer, or pure algebraic check/capture ordering
    if fallback_scorer is not None:
        scores = fallback_scorer.score_moves(S, pool)
        return max(pool, key=lambda m: scores.get(m, float("-inf"))), "external_scorer_guarded"

    op = 1 - S.turn
    opp_occ = S.occ(op)
    best = max(
        pool,
        key=lambda m: (
            2 * FastAlgebraRules.attacked(apply(S, m), king_sq(apply(S, m), op), S.turn)
            + ((opp_occ >> m[1]) & 1)
        ),
    )
    return best, "algebraic_tactical_default"
