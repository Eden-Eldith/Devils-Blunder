"""
Competing single-position search baselines for fair three-paradigm evaluation:
  1. Iterative-deepening Alpha-Beta with ply-adjusted Transposition Table
  2. Conventional Monte-Carlo Tree Search (UCT) with endgame-informed rollout
  3. Proof-capable MCTS-Solver (Winands, Bjornsson & Saito, 2008)

All three share Blunderbust's exact FastAlgebraRules move generator so
algorithmic costs, node evaluations, unique states, memory footprint, and
proof convergence are compared apples-to-apples against whole-space
Algebra Chess pull-mode computation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
import random
import time
import tracemalloc
from typing import Dict, List, Optional, Set, Tuple

from blunderbust.rules import (
    BLACK,
    K,
    WHITE,
    FastAlgebraRules,
    State,
    apply,
    coords,
    king_sq,
    move_uci,
)

# Game-theoretic proof states (from the node's side-to-move perspective)
UNPROVEN = 0
PROVEN_WIN = 1
PROVEN_LOSS = -1
PROVEN_DRAW = 2


@dataclass
class SearchReport:
    algorithm: str
    proven: bool
    exact_dtm: Optional[int]
    best_move: Optional[str]
    wall_seconds: float
    time_to_first_winning_move: Optional[float]
    nodes_evaluated: int
    unique_states: int
    tt_hits: int
    beta_cutoffs: int
    simulations: int
    peak_ram_kb: float
    extra: Dict = field(default_factory=dict)


def _endgame_rollout_value(S: State, attacker: int) -> float:
    """Fast domain-informed evaluation in [0, 1] for the attacker side.

    Rewards pushing the defending king toward the edge/corner and closing
    king-to-king distance so MCTS and MCTS-Solver receive meaningful gradient
    signal in king-and-piece endgames without using exact tablebases.
    """
    opp = 1 - attacker
    # Check material sufficiency (attacker still has >1 piece)
    if S.occ(attacker).bit_count() <= 1:
        return 0.5  # bare king draw
    ak = king_sq(S, attacker)
    dk = king_sq(S, opp)
    ac, ar = coords(ak)
    dc, dr = coords(dk)
    edge_dist = min(dc, 7 - dc, dr, 7 - dr)  # 0 on edge, 3 in centre
    corner_dist = min(dc + dr, (7 - dc) + dr, dc + (7 - dr), (7 - dc) + (7 - dr))
    k_dist = max(abs(ac - dc), abs(ar - dr))
    # Higher score when defender king is near edge/corner and kings are close
    score = 0.55 + 0.10 * (3 - edge_dist) / 3.0 + 0.15 * (7 - min(corner_dist, 7)) / 7.0 + 0.15 * (7 - k_dist) / 7.0
    return max(0.05, min(0.95, score))


def alphabeta_mate_detailed(
    S: State,
    max_moves: int,
    winning_moves_uci: Optional[Set[str]] = None,
    track_memory: bool = True,
) -> SearchReport:
    """Instrumented iterative-deepening Alpha-Beta + ply-adjusted TT."""
    if track_memory:
        tracemalloc.start()
    t0 = time.perf_counter()
    nodes = 0
    tt_hits = 0
    cutoffs = 0
    unique_keys: Set[Tuple] = set()
    first_win_t: Optional[float] = None
    best_root_uci: Optional[str] = None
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

    exact_dtm: Optional[int] = None
    for target_moves in range(1, max_moves + 1):
        max_ply = 2 * target_moves - 1
        tt: Dict[Tuple, Tuple[int, int, int]] = {}
        root_best_move = None

        def ab(st: State, ply: int, rem: int, alpha: int, beta: int) -> int:
            nonlocal nodes, tt_hits, cutoffs, root_best_move
            nodes += 1
            key = st.key()
            unique_keys.add(key)
            hit = tt.get(key)
            if hit is not None and hit[0] >= rem:
                _, flag, raw_val = hit
                val = from_tt(raw_val, ply)
                if flag == 0:
                    tt_hits += 1
                    return val
                if flag == 1 and val >= beta:
                    tt_hits += 1
                    return val
                if flag == -1 and val <= alpha:
                    tt_hits += 1
                    return val

            ms = FastAlgebraRules.legal_moves(st)
            if not ms:
                if FastAlgebraRules.in_check(st):
                    return -MATE + ply
                return 0
            if rem == 0:
                return 0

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
            local_best_m = None
            for _, m, child in scored:
                score = -ab(child, ply + 1, rem - 1, -beta, -alpha)
                if score > best:
                    best = score
                    local_best_m = m
                if best > alpha:
                    alpha = best
                if alpha >= beta:
                    cutoffs += 1
                    break
            if ply == 0 and local_best_m is not None:
                root_best_move = local_best_m
            flag = 0 if orig_alpha < best < beta else (1 if best >= beta else -1)
            tt[key] = (rem, flag, to_tt(best, ply))
            return best

        val = ab(S, 0, max_ply, MATE - max_ply - 1, MATE)
        if root_best_move is not None:
            cand_uci = move_uci(root_best_move)
            best_root_uci = cand_uci
            if first_win_t is None and winning_moves_uci and cand_uci in winning_moves_uci:
                first_win_t = time.perf_counter() - t0
        if val >= MATE - max_ply:
            plies = MATE - val
            exact_dtm = (plies + 1) // 2
            if first_win_t is None:
                first_win_t = time.perf_counter() - t0
            break

    elapsed = time.perf_counter() - t0
    peak_kb = 0.0
    if track_memory:
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        peak_kb = peak_b / 1024.0

    return SearchReport(
        algorithm="Alpha-Beta + TT",
        proven=(exact_dtm is not None),
        exact_dtm=exact_dtm,
        best_move=best_root_uci,
        wall_seconds=round(elapsed, 6),
        time_to_first_winning_move=round(first_win_t, 6) if first_win_t is not None else None,
        nodes_evaluated=nodes,
        unique_states=len(unique_keys),
        tt_hits=tt_hits,
        beta_cutoffs=cutoffs,
        simulations=0,
        peak_ram_kb=round(peak_kb, 2),
    )


class _MCTSNode:
    __slots__ = (
        "state",
        "parent",
        "move",
        "ply",
        "children",
        "untried",
        "visits",
        "wins",
        "proven",
        "proven_dtm_plies",
    )

    def __init__(
        self,
        state: State,
        parent: Optional["_MCTSNode"] = None,
        move: Optional[Tuple[int, int, int]] = None,
        ply: int = 0,
    ):
        self.state = state
        self.parent = parent
        self.move = move
        self.ply = ply
        self.children: List["_MCTSNode"] = []
        self.untried: Optional[List[Tuple[int, int, int]]] = None
        self.visits: int = 0
        self.wins: float = 0.0
        self.proven: int = UNPROVEN
        self.proven_dtm_plies: Optional[int] = None


def _order_moves_heuristic(st: State, moves: List[Tuple[int, int, int]]) -> List[Tuple[int, int, int]]:
    """Order checks and captures first for fair move ordering."""
    op = 1 - st.turn
    opp_occ = st.occ(op)
    scored = []
    for m in moves:
        child = apply(st, m)
        chk = FastAlgebraRules.attacked(child, king_sq(child, op), st.turn)
        cap = (opp_occ >> m[1]) & 1
        scored.append((-(2 * chk + cap), m))
    scored.sort(key=lambda x: x[0])
    return [m for _, m in scored]


def _rollout(st: State, attacker: int, max_rollout_plies: int, rng: random.Random) -> float:
    """Fast endgame-informed rollout returning score in [0, 1] for `attacker`."""
    cur = st
    for _ in range(max_rollout_plies):
        if cur.occ(attacker).bit_count() <= 1:
            return 0.5
        ms = FastAlgebraRules.legal_moves(cur)
        if not ms:
            if FastAlgebraRules.in_check(cur):
                return 0.0 if cur.turn == attacker else 1.0
            return 0.5
        # Greedy check/capture with 35% probability, else random
        if rng.random() < 0.35:
            op = 1 - cur.turn
            opp_occ = cur.occ(op)
            chosen = ms[0]
            best_p = -1
            for m in ms:
                cap = (opp_occ >> m[1]) & 1
                if cap and best_p < 2:
                    chosen = m
                    best_p = 2
                    break
            cur = apply(cur, chosen)
        else:
            cur = apply(cur, rng.choice(ms))
    return _endgame_rollout_value(cur, attacker)


def mcts_uct_search(
    S: State,
    max_simulations: int = 4000,
    time_budget: float = 2.0,
    exploration_c: float = 1.414,
    rollout_plies: int = 12,
    seed: int = 42,
    winning_moves_uci: Optional[Set[str]] = None,
    track_memory: bool = True,
) -> SearchReport:
    """Conventional UCT Monte-Carlo Tree Search (cannot emit formal proofs)."""
    if track_memory:
        tracemalloc.start()
    rng = random.Random(seed)
    t0 = time.perf_counter()
    attacker = S.turn
    root = _MCTSNode(S, ply=0)
    unique_keys: Set[Tuple] = {S.key()}
    nodes_evaluated = 1
    first_win_t: Optional[float] = None
    sims = 0

    while sims < max_simulations and (time.perf_counter() - t0) < time_budget:
        sims += 1
        node = root
        # Selection
        while True:
            if node.untried is None:
                ms = FastAlgebraRules.legal_moves(node.state)
                node.untried = _order_moves_heuristic(node.state, ms)
            if node.untried or not node.children:
                break
            log_n = math.log(max(1, node.visits))
            best_child = None
            best_uct = -1e18
            for ch in node.children:
                if ch.visits == 0:
                    uct = 1e12
                else:
                    # Value from parent's turn perspective
                    q = ch.wins / ch.visits
                    if node.state.turn != attacker:
                        q = 1.0 - q
                    uct = q + exploration_c * math.sqrt(log_n / ch.visits)
                if uct > best_uct:
                    best_uct = uct
                    best_child = ch
            node = best_child

        # Expansion
        if node.untried:
            m = node.untried.pop(0)
            child_state = apply(node.state, m)
            child = _MCTSNode(child_state, parent=node, move=m, ply=node.ply + 1)
            node.children.append(child)
            node = child
            nodes_evaluated += 1
            unique_keys.add(child_state.key())

        # Simulation (Rollout)
        ms_leaf = FastAlgebraRules.legal_moves(node.state)
        if not ms_leaf:
            if FastAlgebraRules.in_check(node.state):
                val = 0.0 if node.state.turn == attacker else 1.0
            else:
                val = 0.5
        else:
            val = _rollout(node.state, attacker, rollout_plies, rng)
            nodes_evaluated += rollout_plies

        # Backpropagation
        cur: Optional[_MCTSNode] = node
        while cur is not None:
            cur.visits += 1
            cur.wins += val
            cur = cur.parent

        # Track time to first winning root move (check every 25 sims)
        if first_win_t is None and winning_moves_uci and root.children and (sims % 25 == 0 or sims <= 25):
            top = max(root.children, key=lambda c: c.visits)
            if top.move is not None and move_uci(top.move) in winning_moves_uci:
                first_win_t = time.perf_counter() - t0

    elapsed = time.perf_counter() - t0
    best_move_uci = None
    if root.children:
        top = max(root.children, key=lambda c: (c.visits, c.wins / max(1, c.visits)))
        if top.move is not None:
            best_move_uci = move_uci(top.move)

    peak_kb = 0.0
    if track_memory:
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        peak_kb = peak_b / 1024.0

    return SearchReport(
        algorithm="MCTS (UCT)",
        proven=False,
        exact_dtm=None,
        best_move=best_move_uci,
        wall_seconds=round(elapsed, 6),
        time_to_first_winning_move=round(first_win_t, 6) if first_win_t is not None else None,
        nodes_evaluated=nodes_evaluated,
        unique_states=len(unique_keys),
        tt_hits=0,
        beta_cutoffs=0,
        simulations=sims,
        peak_ram_kb=round(peak_kb, 2),
    )


def mcts_solver_search(
    S: State,
    max_moves: int = 5,
    max_simulations: int = 60000,
    time_budget: float = 5.0,
    exploration_c: float = 1.0,
    rollout_plies: int = 8,
    seed: int = 42,
    winning_moves_uci: Optional[Set[str]] = None,
    track_memory: bool = True,
) -> SearchReport:
    """Proof-capable MCTS-Solver (Winands, Bjornsson & Saito, 2008).

    Uses iterative horizon deepening over mate distance `d = 1..max_moves`
    (ply limit `2d - 1`) with exact PROVEN_WIN / PROVEN_LOSS / PROVEN_DRAW
    backpropagation and proven-child pruning so it can establish certified
    shortest-mate proofs comparable to Alpha-Beta + TT and Algebra Chess.
    """
    if track_memory:
        tracemalloc.start()
    rng = random.Random(seed)
    t0 = time.perf_counter()
    attacker = S.turn
    unique_keys: Set[Tuple] = {S.key()}
    total_nodes_eval = 0
    total_sims = 0
    proof_cutoffs = 0
    first_win_t: Optional[float] = None
    best_move_uci: Optional[str] = None
    proven_dtm: Optional[int] = None

    def _propagate_proof(leaf: _MCTSNode) -> None:
        nonlocal proof_cutoffs
        cur = leaf.parent
        while cur is not None:
            if cur.proven != UNPROVEN:
                break
            # Any child that is PROVEN_LOSS (for child's turn) is a PROVEN_WIN for cur!
            if any(ch.proven == PROVEN_LOSS for ch in cur.children):
                cur.proven = PROVEN_WIN
                proof_cutoffs += 1
                cur = cur.parent
                continue
            # If fully expanded and ALL children are proven non-losses for opponent
            if cur.untried is not None and len(cur.untried) == 0 and cur.children:
                if all(ch.proven == PROVEN_WIN for ch in cur.children):
                    cur.proven = PROVEN_LOSS
                    cur = cur.parent
                    continue
                if all(ch.proven in (PROVEN_WIN, PROVEN_DRAW) for ch in cur.children):
                    # No winning move exists within horizon for cur -> PROVEN_DRAW (refutes mate)
                    cur.proven = PROVEN_DRAW
                    cur = cur.parent
                    continue
            break

    for target_moves in range(1, max_moves + 1):
        max_ply = 2 * target_moves - 1
        root = _MCTSNode(S, ply=0)
        total_nodes_eval += 1
        while (
            total_sims < max_simulations
            and (time.perf_counter() - t0) < time_budget
            and root.proven == UNPROVEN
        ):
            total_sims += 1
            node = root
            # 1. Selection (skip already-proven children whose value cannot improve parent)
            while node.proven == UNPROVEN:
                if node.untried is None:
                    # Terminal or horizon check
                    if node.state.occ(attacker).bit_count() <= 1:
                        node.proven = PROVEN_DRAW
                        _propagate_proof(node)
                        break
                    ms = FastAlgebraRules.legal_moves(node.state)
                    if not ms:
                        if FastAlgebraRules.in_check(node.state):
                            node.proven = PROVEN_LOSS
                        else:
                            node.proven = PROVEN_DRAW
                        _propagate_proof(node)
                        break
                    if node.ply >= max_ply:
                        # Horizon reached without checkmate -> no mate in this branch
                        node.proven = PROVEN_DRAW
                        _propagate_proof(node)
                        break
                    node.untried = _order_moves_heuristic(node.state, ms)

                if node.untried:
                    break
                # Choose best UNPROVEN child via UCT
                unproven_children = [ch for ch in node.children if ch.proven == UNPROVEN]
                if not unproven_children:
                    _propagate_proof(node)
                    break
                log_n = math.log(max(1, node.visits))
                best_child = None
                best_uct = -1e18
                for ch in unproven_children:
                    if ch.visits == 0:
                        uct = 1e12
                    else:
                        q = ch.wins / ch.visits
                        if node.state.turn != attacker:
                            q = 1.0 - q
                        uct = q + exploration_c * math.sqrt(log_n / ch.visits)
                    if uct > best_uct:
                        best_uct = uct
                        best_child = ch
                node = best_child

            # 2. Expansion (if node still unproven and has untried moves)
            if node.proven == UNPROVEN and node.untried:
                m = node.untried.pop(0)
                child_state = apply(node.state, m)
                child = _MCTSNode(child_state, parent=node, move=m, ply=node.ply + 1)
                node.children.append(child)
                node = child
                total_nodes_eval += 1
                unique_keys.add(child_state.key())

                # Immediate terminal/horizon test on newly expanded child
                if child.state.occ(attacker).bit_count() <= 1:
                    child.proven = PROVEN_DRAW
                    _propagate_proof(child)
                else:
                    ms_c = FastAlgebraRules.legal_moves(child.state)
                    if not ms_c:
                        child.proven = PROVEN_LOSS if FastAlgebraRules.in_check(child.state) else PROVEN_DRAW
                        _propagate_proof(child)
                    elif child.ply >= max_ply:
                        child.proven = PROVEN_DRAW
                        _propagate_proof(child)
                    else:
                        child.untried = _order_moves_heuristic(child.state, ms_c)

            # 3. Value / Rollout
            if node.proven == PROVEN_WIN:
                val = 1.0 if node.state.turn == attacker else 0.0
            elif node.proven == PROVEN_LOSS:
                val = 0.0 if node.state.turn == attacker else 1.0
            elif node.proven == PROVEN_DRAW:
                val = 0.5
            else:
                rem_plies = min(rollout_plies, max(1, max_ply - node.ply))
                val = _rollout(node.state, attacker, rem_plies, rng)
                total_nodes_eval += rem_plies

            # 4. Backpropagation
            cur: Optional[_MCTSNode] = node
            while cur is not None:
                cur.visits += 1
                cur.wins += val
                cur = cur.parent

            if first_win_t is None and winning_moves_uci and root.children and (total_sims % 25 == 0 or root.proven == PROVEN_WIN):
                win_ch = [c for c in root.children if c.proven == PROVEN_LOSS]
                top = win_ch[0] if win_ch else max(root.children, key=lambda c: c.visits)
                if top.move is not None and move_uci(top.move) in winning_moves_uci:
                    first_win_t = time.perf_counter() - t0

        if root.proven == PROVEN_WIN:
            proven_dtm = target_moves
            win_ch = [c for c in root.children if c.proven == PROVEN_LOSS]
            if win_ch and win_ch[0].move is not None:
                best_move_uci = move_uci(win_ch[0].move)
            if first_win_t is None:
                first_win_t = time.perf_counter() - t0
            break
        elif root.children:
            top = max(root.children, key=lambda c: c.visits)
            if top.move is not None:
                best_move_uci = move_uci(top.move)
        if (time.perf_counter() - t0) >= time_budget or total_sims >= max_simulations:
            break

    elapsed = time.perf_counter() - t0
    peak_kb = 0.0
    if track_memory:
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        peak_kb = peak_b / 1024.0

    return SearchReport(
        algorithm="MCTS-Solver",
        proven=(proven_dtm is not None),
        exact_dtm=proven_dtm,
        best_move=best_move_uci,
        wall_seconds=round(elapsed, 6),
        time_to_first_winning_move=round(first_win_t, 6) if first_win_t is not None else None,
        nodes_evaluated=total_nodes_eval,
        unique_states=len(unique_keys),
        tt_hits=0,
        beta_cutoffs=proof_cutoffs,
        simulations=total_sims,
        peak_ram_kb=round(peak_kb, 2),
    )
