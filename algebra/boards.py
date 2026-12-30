"""Six 3×3 boards. A state is six B_S(2) words encoding the sticker at each square."""
from collections import defaultdict
import numpy as np
import blunderbust as bb

FACES = "URFDLB"
MOVES = tuple(f + s for f in FACES for s in ("", "'", "2"))
# Each triple advances to the next in the ring. Lowercase is the side
# of the neighbouring board, minus reverses its reading direction.
RINGS = {
    'U': 'Rt Ft Lt Bt', 'R': 'Fr Ur -Bl Dr', 'F': 'Ub Rl -Dt -Lr',
    'D': 'Fb Rb Bb Lb', 'L': 'Ul Fl Dl -Br', 'B': 'Ut -Ll -Db Rr',
}
BITS = np.arange(54, dtype=np.uint64)
WEIGHTS = np.left_shift(np.uint64(1), BITS)


def square(f, r, c):
    return 9 * FACES.index(f) + 3 * r + c


def board(seq):
    return bb.bitboard_from_squares(seq)


def identity():
    return np.array([board(i for i in range(54) if bb.a(i, j))
                     for j in range(6)], dtype=np.uint64)


def strip(name):
    f, edge = name[-2:]
    # Look along a rank or file from one square outside the board.
    # A rook root from that probe selects exactly three coefficients.
    x, y = {'l': (0, -1), 'r': (2, -1), 't': (-1, 0), 'b': (-1, 2)}[edge]
    mask = board(square(f, r, c) for r in range(3) for c in range(3)
                 if bb.geom(bb.R, c - x, r - y))
    cells = bb.squares_from_bitboard(mask)
    if len(cells) != 3:
        raise ValueError('a strip must have three coefficients')
    return cells[::-1] if name.startswith('-') else cells


def shift(w, d):
    return w << d if d >= 0 else w >> -d


def quarter(f):
    sources = defaultdict(list)
    ring = [strip(name) for name in RINGS[f].split()]
    for before, after in zip(ring, ring[1:] + ring[:1]):
        for a, b in zip(before, after):
            sources[b - a].append(a)
    for r in range(3):
        for c in range(3):
            if r != 1 or c != 1:
                a = square(f, r, c)
                sources[square(f, c, 2 - r) - a].append(a)
    moving = board(a for group in sources.values() for a in group)
    if moving.bit_count() != 20:
        raise ValueError('invalid face support')
    masks = {d: board(group) for d, group in sources.items()}
    masks[0] = board(range(54)) ^ moving
    return masks


def compose(left, right):
    """Intersect the second source mask pulled back by the first shift."""
    out = defaultdict(int)
    for d, s in left.items():
        for e, t in right.items():
            overlap = s & shift(t, -d)
            if overlap:
                out[d + e] |= overlap
    return dict(out)


def compile_moves():
    plans = []
    full = board(range(54))
    for f in FACES:
        q = quarter(f)
        half = compose(q, q)
        if compose(half, half) != {0: full} or full != (1 << 54) - 1:
            raise ValueError('invalid board or turn')
        plans.extend([q, compose(half, q), half])
    return plans


def apply(plan, w):
    result = 0
    for d, s in plan.items():
        result |= shift(w & s, d)
    return result


class Turns:
    def __init__(self):
        self.plans = compile_moves()
        width = max(map(len, self.plans))
        entries = [list(p.items()) + [(0, 0)] * (width - len(p)) for p in self.plans]
        self.mask = np.array([[s for d, s in row] for row in entries], np.uint64)
        self.left = np.array([[max(d, 0) for d, s in row] for row in entries], np.uint64)
        self.right = np.array([[max(-d, 0) for d, s in row] for row in entries], np.uint64)

    def successors(self, states, moves):
        """[move, position, digit] from masked shifts. No sticker lookup table."""
        idx = np.asarray(moves)
        mask = self.mask[idx, :, None, None]
        terms = states[None, None, :, :] & mask
        terms <<= self.left[idx, :, None, None]
        terms >>= self.right[idx, :, None, None]
        return np.bitwise_or.reduce(terms, axis=1)


def coefficients(states):
    """Read the six coefficients at each of 54 addresses in parallel."""
    out = np.zeros((len(states), 54), dtype=np.uint8)
    for j in range(6):
        out |= (((states[:, j, None] >> BITS) & 1) << j).astype(np.uint8)
    return out


def substitute(planes, addresses):
    """Substitute square addresses into bitboards and return six packed words."""
    words = np.empty_like(planes)
    for j in range(6):
        take = (planes[:, j, None] >> addresses) & 1
        words[:, j] = np.bitwise_or.reduce(take * WEIGHTS, axis=1)
    return words


def order_targets(leaves):
    """Evaluate h^1260 and every maximal proper divisor by binary powering."""
    keep = np.zeros(len(leaves), dtype=bool)
    square = np.zeros_like(keep)
    for start in range(0, len(leaves), 2048):
        block = leaves[start:start + 2048]
        powers = [block]
        for _ in range(10):
            p = powers[-1]
            powers.append(substitute(p, coefficients(p)))

        def power(n):
            terms = [p for j, p in enumerate(powers) if bb.a(n, j)]
            p = terms[0]
            for term in terms[1:]:
                p = substitute(p, coefficients(term))
            return p

        win = (power(1260) == identity()).all(axis=1)
        half = power(630)
        support = np.bitwise_or.reduce(half ^ identity(), axis=1)
        square[start:start + len(block)] = np.bitwise_count(support) != 20
        win &= support != 0
        for prime in (3, 5, 7):
            win &= (power(1260 // prime) != identity()).any(axis=1)
        keep[start:start + len(block)] = win
    return keep, square
