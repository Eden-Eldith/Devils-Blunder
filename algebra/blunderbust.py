"""Verbatim definitions from P. C. O’Brien’s Blunderbust 0.1.0. See LICENSE-Blunderbust."""
from typing import Generic, Iterable, List, Sequence, TypeVar
# rules.py
P, N, B, R, Q, K = range(6)
FULL_BOARD_MASK = (1 << 64) - 1  # G(2) = 2^64 - 1 = 0xFFFFFFFFFFFFFFFF

def a(bitboard: int, n: int) -> int:
    """Occupancy coefficient a_n of B(x) = sum a_n x^n, read from B(2)."""
    return (bitboard >> n) & 1


def poly(piece: int, u: int, v: int) -> int:
    """Evaluate the piece's displacement polynomial P(u, v).

    A nonzero displacement (u, v) is geometrically allowed iff P(u, v) == 0.
    """
    if piece == R:
        return u * v
    if piece == B:
        return u * u - v * v
    if piece == Q:
        return u * v * (u * u - v * v)
    if piece == N:
        return u * u + v * v - 5
    if piece == K:
        d = u * u + v * v
        return (d - 1) * (d - 2)
    raise ValueError(f"Unsupported piece for displacement polynomial: {piece}")


def geom(piece: int, u: int, v: int) -> int:
    """Indicator 1 if (u, v) != (0, 0) is an integer root of P(u, v) = 0."""
    if u == 0 and v == 0:
        return 0
    return 1 if poly(piece, u, v) == 0 else 0

# masks.py

def bitboard_from_squares(squares: Iterable[int]) -> int:
    """Evaluate B_S(2) = sum_{n in S} 2^n for a set of square addresses."""
    mask = 0
    for n in squares:
        if not (0 <= n < 64):
            raise ValueError(f"Square address out of range 0..63: {n}")
        mask |= 1 << n
    return mask


def squares_from_bitboard(mask: int) -> List[int]:
    """Extract sorted square indices n where coefficient a_n = 1."""
    m = mask & FULL_BOARD_MASK
    out: List[int] = []
    while m:
        low = m & -m
        out.append(low.bit_length() - 1)
        m ^= low
    return out


def compose_length_mask(child_masks: Iterable[int], is_terminal: bool = False) -> int:
    """Algebraic shift composition in B[z]: L(parent) = OR_c (L(c) << 1) | terminal."""
    out = 1 if is_terminal else 0
    for lm in child_masks:
        out |= (lm << 1) & FULL_BOARD_MASK
    return out


def bucket_screen(length_mask: int, source_mask: int, query_mask: int, own_occ: int) -> bool:
    """O(1) dual-domain bucket rejection test: returns True iff bucket may match."""
    return ((length_mask & query_mask) != 0) and ((source_mask & own_occ) != 0)

# mate.py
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
