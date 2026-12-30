"""
Forced-mate arithmetic De Morgan quantifiers, mate polynomials, cook-checking,
and semiring-lifted quantifier evaluation.

Original Algebra Chess formulation (P. C. O'Brien, 14 Dec 2026):
    Attacker node:  f_atk(S, n) = 1 - prod_{m in M(S)} (1 - f_def(F(S, m), n))
    Defender node:  f_def(S, n) = prod_{m in M(S)} f_atk(F(S, m), n - 1)
    Terminal:       f = 1 if checkmate, 0 if stalemate or depth exhausted.

Because the logical quantifiers (exists / forall) are expressed as De Morgan
arithmetic products over {0, 1}, the exact same recursion lifts without
structural change across multiple semirings:
  1. BooleanSemiring       ({0, 1}, OR, AND)         -> exact forced mate
  2. TropicalSemiring      (R u {+inf}, min, max, +) -> exact DTM distance
  3. PolynomialSemiring    (Z[z], +, *)              -> depth-graded mate polynomial W_S(z)
  4. ReliabilitySemiring   ([0, 1], 1-prod(1-p), prod(p)) -> probabilistic / fault-tree reachability
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Generic, Iterable, List, Optional, Sequence, Tuple, TypeVar

from blunderbust.rules import (
    FastAlgebraRules,
    Move,
    State,
    a,
    apply,
    attacked,
    in_check,
    king_sq,
    legal_moves,
    move_uci,
)


class Counter:
    """Node evaluation counter matching the original mate_algebra instrumentation."""
    nodes: int = 0


def order(S: State, ms: Sequence[Move], use: bool = True, fast: bool = False) -> List[Move]:
    """Algebraic factor ordering: checks first (weight 2), then captures (weight 1)."""
    if not use:
        return list(ms)
    op = 1 - S.turn
    occ_op = S.occ(op)
    att_fn = FastAlgebraRules.attacked if fast else attacked

    def key(m: Move) -> int:
        T = apply(S, m)
        chk = att_fn(T, king_sq(T, op), S.turn)
        cap = a(occ_op, m[1])
        return -(2 * chk + cap)

    return sorted(ms, key=key)


def f_attack(S: State, n: int, ordering: bool = True, fast: bool = False) -> int:
    """Return 1 iff side to move forces checkmate in <= n of its own moves."""
    Counter.nodes += 1
    if n == 0:
        return 0
    gen = FastAlgebraRules.legal_moves if fast else legal_moves
    ms = gen(S)
    prod = 1
    for m in order(S, ms, ordering, fast=fast):
        prod *= 1 - f_defend(apply(S, m), n, ordering, fast=fast)
        if prod == 0:
            break
    return 1 - prod


def f_defend(S: State, n: int, ordering: bool = True, fast: bool = False) -> int:
    """Return 1 iff side to move (defender) is mated within n attacker moves."""
    Counter.nodes += 1
    gen = FastAlgebraRules.legal_moves if fast else legal_moves
    chk_fn = FastAlgebraRules.in_check if fast else in_check
    ms = gen(S)
    if not ms:
        return 1 if chk_fn(S) else 0
    if n <= 1:
        # Defender has at least one legal reply, so cannot be mated in 1 attacker move
        return 0
    prod = 1
    for m in order(S, ms, ordering, fast=fast):
        prod *= f_attack(apply(S, m), n - 1, ordering, fast=fast)
        if prod == 0:
            break
    return prod


def mate_polynomial(S: State, n: int, fast: bool = False) -> List[int]:
    """Compute W_S(z) = sum_{k=1}^{n} w_k z^k.

    w_k is the number of legal first moves that force checkmate in exact
    minimum depth k <= n. Returns the coefficient list [w_1, ..., w_n].
    """
    gen = FastAlgebraRules.legal_moves if fast else legal_moves
    coeffs = [0] * n
    for m in gen(S):
        T = apply(S, m)
        for k in range(1, n + 1):
            if f_defend(T, k, ordering=True, fast=fast):
                coeffs[k - 1] += 1
                break
    return coeffs


def mate_polynomial_detailed(S: State, n: int, fast: bool = True) -> Dict[int, List[str]]:
    """Map each exact mate depth k in 1..n to the UCI list of winning first moves."""
    gen = FastAlgebraRules.legal_moves if fast else legal_moves
    by_depth: Dict[int, List[str]] = {k: [] for k in range(1, n + 1)}
    for m in gen(S):
        T = apply(S, m)
        for k in range(1, n + 1):
            if f_defend(T, k, ordering=True, fast=fast):
                by_depth[k].append(move_uci(m))
                break
    return by_depth


@dataclass
class CompositionReport:
    """Automated chess composition verification (cook-checking) report via W_S(z)."""

    fen: str
    stipulated_depth: int
    coefficients: List[int]
    keys_by_depth: Dict[int, List[str]]
    status: str  # "sound", "cooked_multiple_keys", "cooked_short_mate", "unsolvable"
    basin_width: int  # total winning first moves within stipulated depth

    @property
    def is_sound(self) -> bool:
        return self.status == "sound"


def check_composition(fen: str, stipulated_depth: int) -> CompositionReport:
    """Verify a direct-mate chess composition (mate-in-n) via W_S(z).

    A composition is strictly sound iff:
      - w_j = 0 for all j < stipulated_depth (no short-mate cooks), and
      - w_n = 1 (unique key move at stipulated depth n).
    """
    S = State.from_fen(fen)
    by_depth = mate_polynomial_detailed(S, stipulated_depth, fast=True)
    coeffs = [len(by_depth[k]) for k in range(1, stipulated_depth + 1)]
    short_mates = sum(coeffs[:-1])
    at_depth = coeffs[-1]
    if short_mates > 0:
        status = "cooked_short_mate"
    elif at_depth == 1:
        status = "sound"
    elif at_depth > 1:
        status = "cooked_multiple_keys"
    else:
        status = "unsolvable"
    return CompositionReport(
        fen=fen,
        stipulated_depth=stipulated_depth,
        coefficients=coeffs,
        keys_by_depth=by_depth,
        status=status,
        basin_width=sum(coeffs),
    )


# ---- Semiring-Parameterized Alternating Quantifier Engine ------------------
# Demonstrates that the exact same De Morgan algebraic quantifier structure
# lifts across Boolean, Tropical, Formal Polynomial Z[z], and Reliability [0,1].

TVal = TypeVar("TVal")


class QuantifierAlgebra(Generic[TVal]):
    """Abstract algebraic carrier for alternating attacker/defender recursion."""

    def mate_terminal(self) -> TVal:
        raise NotImplementedError

    def nonmate_terminal(self) -> TVal:
        raise NotImplementedError

    def combine_attacker(self, child_values: Sequence[TVal]) -> TVal:
        raise NotImplementedError

    def combine_defender(self, child_values: Sequence[TVal]) -> TVal:
        raise NotImplementedError


class BooleanAlgebra(QuantifierAlgebra[int]):
    """Exact De Morgan arithmetic over {0, 1}: 1 - prod(1 - v) and prod(v)."""

    def mate_terminal(self) -> int:
        return 1

    def nonmate_terminal(self) -> int:
        return 0

    def combine_attacker(self, child_values: Sequence[int]) -> int:
        prod = 1
        for v in child_values:
            prod *= 1 - v
        return 1 - prod

    def combine_defender(self, child_values: Sequence[int]) -> int:
        prod = 1
        for v in child_values:
            prod *= v
        return prod


class TropicalAlgebra(QuantifierAlgebra[float]):
    """Min-plus / max-plus tropical algebra computing exact moves-to-mate."""

    INF = float("inf")

    def mate_terminal(self) -> float:
        return 0.0

    def nonmate_terminal(self) -> float:
        return self.INF

    def combine_attacker(self, child_values: Sequence[float]) -> float:
        if not child_values:
            return self.INF
        best = min(child_values)
        return self.INF if best == self.INF else 1.0 + best

    def combine_defender(self, child_values: Sequence[float]) -> float:
        if not child_values:
            return self.INF
        return max(child_values)


class ReliabilityAlgebra(QuantifierAlgebra[float]):
    """Continuous [0, 1] De Morgan reliability lift (Moore-Shannon / Fault Trees).

    Given a noisy execution/success probability p_leaf at mate leaves (or
    independent branch survival probability `branch_reliability`), evaluates:
      Attacker (parallel OR-gate): 1 - prod_i (1 - p_i)
      Defender (series AND-gate):  prod_i p_i
    Note: at p_mate = 1, p_nonmate = 0, this reduces identically to BooleanAlgebra.
    """

    def __init__(self, p_mate: float = 0.95, p_nonmate: float = 0.0, damping: float = 1.0):
        self.p_mate = p_mate
        self.p_nonmate = p_nonmate
        self.damping = damping

    def mate_terminal(self) -> float:
        return self.p_mate

    def nonmate_terminal(self) -> float:
        return self.p_nonmate

    def combine_attacker(self, child_values: Sequence[float]) -> float:
        prod = 1.0
        for v in child_values:
            prod *= 1.0 - self.damping * v
        return 1.0 - prod

    def combine_defender(self, child_values: Sequence[float]) -> float:
        if not child_values:
            return self.p_nonmate
        prod = 1.0
        for v in child_values:
            prod *= v
        return prod


class ProofCountAlgebra(QuantifierAlgebra[int]):
    """Counting semiring (N, +, *): counts distinct winning strategy trees.

    Attacker sums available winning continuations; defender multiplies the
    number of winning responses required across all defensive branches.
    """

    def mate_terminal(self) -> int:
        return 1

    def nonmate_terminal(self) -> int:
        return 0

    def combine_attacker(self, child_values: Sequence[int]) -> int:
        return sum(child_values)

    def combine_defender(self, child_values: Sequence[int]) -> int:
        if not child_values:
            return 0
        prod = 1
        for v in child_values:
            prod *= v
            if prod == 0:
                return 0
        return prod


def evaluate_algebra(
    S: State,
    depth: int,
    algebra: QuantifierAlgebra[TVal],
    attacker_to_move: bool = True,
) -> TVal:
    """Evaluate alternating game quantification over any QuantifierAlgebra carrier."""
    if attacker_to_move:
        if depth == 0:
            return algebra.nonmate_terminal()
        ms = FastAlgebraRules.legal_moves(S)
        if not ms:
            return algebra.nonmate_terminal()
        vals = [evaluate_algebra(apply(S, m), depth, algebra, False) for m in ms]
        return algebra.combine_attacker(vals)
    else:
        ms = FastAlgebraRules.legal_moves(S)
        if not ms:
            return algebra.mate_terminal() if FastAlgebraRules.in_check(S) else algebra.nonmate_terminal()
        if depth <= 1:
            return algebra.nonmate_terminal()
        vals = [evaluate_algebra(apply(S, m), depth - 1, algebra, True) for m in ms]
        return algebra.combine_defender(vals)
