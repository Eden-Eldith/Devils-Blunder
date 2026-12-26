# From Blunderbust 0.1.0, P. C. O’Brien, MIT, see LICENSE-Blunderbust
from typing import Iterable, List
FULL_BOARD_MASK = (1 << 64) - 1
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

