"""
Algebra Chess rules layer for Blunderbust.

Preserves P. C. O'Brien's exact polynomial rule formulation (14 Dec 2026)
alongside a separately implemented bitboard-compiled algebraic fast path
(FastAlgebraRules) and a generalized polynomial piece engine for fairy/grid
rules synthesis.

Board generating function:
    G(x) = sum_{n=0}^{63} x^n = (1 - x^64) / (1 - x)
    T(c, r) = x^(8*r + c)   for 0-indexed file c, rank r in {0..7}.

A piece set is the indicator polynomial B_S(x) = sum_{n=0}^{63} a_n x^n,
stored as the 64-bit unsigned integer B_S(2). Occupancy is
    a_n = floor(B / 2^n) mod 2.

Piece movement geometry is the nonzero integer zero-locus of a polynomial
P(u, v) = 0 in displacement (u, v) = (c' - c, r' - r):
    Rook:   u * v = 0
    Bishop: u^2 - v^2 = 0
    Queen:  u * v * (u^2 - v^2) = 0
    Knight: u^2 + v^2 - 5 = 0
    King:   (u^2 + v^2 - 1) * (u^2 + v^2 - 2) = 0
    Pawn:   push (u = 0, v = s), double (u = 0, v = 2s), capture (u^2 = 1, v = s)

Obstruction along the open segment P(f, t) is the product prod_{n in P} (1 - a_n).
Attack on square n is A(n) = 1 - prod_attackers (1 - geom * path).
Move legality is L(S, m) = geom * path * target * (1 - A(own king after F(S, m))).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

WHITE, BLACK = 0, 1
P, N, B, R, Q, K = range(6)
PIECE_CHARS = "PNBRQK"
PROMO_PIECES = (Q, R, B, N)
FULL_BOARD_MASK = (1 << 64) - 1  # G(2) = 2^64 - 1 = 0xFFFFFFFFFFFFFFFF

Move = Tuple[int, int, int]  # (from_sq, to_sq, promo_piece_or_0)


def a(bitboard: int, n: int) -> int:
    """Occupancy coefficient a_n of B(x) = sum a_n x^n, read from B(2)."""
    return (bitboard >> n) & 1


def sq(c: int, r: int) -> int:
    """Map 0-indexed (file c, rank r) to square address n = 8*r + c."""
    return 8 * r + c


def coords(n: int) -> Tuple[int, int]:
    """Map square address n in {0..63} to 0-indexed (file c, rank r)."""
    return n & 7, n >> 3


def sq_name(n: int) -> str:
    """Convert square address n in {0..63} to algebraic square string (e.g. 'e4')."""
    return "abcdefgh"[n & 7] + str((n >> 3) + 1)


def parse_sq(name: str) -> int:
    """Parse algebraic square name ('a1'..'h8') to address 0..63."""
    if len(name) != 2 or name[0] not in "abcdefgh" or name[1] not in "12345678":
        raise ValueError(f"Invalid square name: {name!r}")
    return sq(ord(name[0]) - 97, int(name[1]) - 1)


def move_uci(m: Move) -> str:
    """Format move tuple (from, to, promo) as UCI string."""
    f, t, pr = m
    s = sq_name(f) + sq_name(t)
    if pr:
        s += "pnbrqk"[pr]
    return s


def parse_uci(text: str) -> Move:
    """Parse UCI move string (e.g. 'e2e4', 'e7e8q') into (from, to, promo)."""
    text = text.strip().lower()
    if len(text) not in (4, 5):
        raise ValueError(f"Invalid UCI move: {text!r}")
    f = parse_sq(text[:2])
    t = parse_sq(text[2:4])
    pr = 0
    if len(text) == 5:
        if text[4] not in "nbrq":
            raise ValueError(f"Invalid promotion piece in UCI move: {text!r}")
        pr = "pnbrqk".index(text[4])
    return (f, t, pr)


# ---- Governing displacement polynomials (original formulation) -------------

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


def path_squares(c: int, r: int, c2: int, r2: int) -> List[int]:
    """Return square indices strictly between (c, r) and (c2, r2) on a ray."""
    u, v = c2 - c, r2 - r
    su = (u > 0) - (u < 0)
    sv = (v > 0) - (v < 0)
    k = max(abs(u), abs(v))
    return [sq(c + su * i, r + sv * i) for i in range(1, k)]


def path_clear(occ: int, c: int, r: int, c2: int, r2: int) -> int:
    """Evaluate the ray obstruction product prod_{n in P(f, t)} (1 - a_n)."""
    prod = 1
    for n in path_squares(c, r, c2, r2):
        prod *= 1 - a(occ, n)
    return prod


# Compile-time root extraction: solve P(u, v) = 0 once over the 8x8 grid.
# Zero hand-written move tables; the roots are derived directly from poly().
ROOTS: Dict[Tuple[int, int], List[int]] = {}
for _p in (N, B, R, Q, K):
    for _s in range(64):
        _c, _r = _s & 7, _s >> 3
        ROOTS[(_p, _s)] = [
            sq(_c2, _r2)
            for _r2 in range(8)
            for _c2 in range(8)
            if geom(_p, _c2 - _c, _r2 - _r)
        ]


# ---- Board State S = (B_1..B_12, t, C, E) ----------------------------------

class State:
    """Algebraic chess state S = (B_1..B_12, turn, castle, ep).

    Each bb[color][piece] is the integer evaluation B(2) of its indicator
    polynomial B(x) = sum_{n=0}^{63} a_n x^n.
    """

    __slots__ = ("bb", "turn", "castle", "ep")

    def __init__(self, bb: List[List[int]], turn: int, castle: int, ep: int):
        self.bb = bb
        self.turn = turn
        self.castle = castle  # 4-bit mask: bit0=WK, bit1=WQ, bit2=BK, bit3=BQ
        self.ep = ep          # en passant target square index 0..63, or -1

    def copy(self) -> "State":
        return State([list(self.bb[0]), list(self.bb[1])], self.turn, self.castle, self.ep)

    def occ(self, color: Optional[int] = None) -> int:
        if color is None:
            return (
                self.bb[0][0] | self.bb[0][1] | self.bb[0][2]
                | self.bb[0][3] | self.bb[0][4] | self.bb[0][5]
                | self.bb[1][0] | self.bb[1][1] | self.bb[1][2]
                | self.bb[1][3] | self.bb[1][4] | self.bb[1][5]
            )
        b = self.bb[color]
        return b[0] | b[1] | b[2] | b[3] | b[4] | b[5]

    def piece_at(self, n: int) -> Optional[Tuple[int, int]]:
        bit = 1 << n
        for col in (0, 1):
            b = self.bb[col]
            for p in range(6):
                if b[p] & bit:
                    return col, p
        return None

    def key(self) -> Tuple[int, ...]:
        """Hashable exact board-state key (12 masks + turn + castle + ep)."""
        return (*self.bb[0], *self.bb[1], self.turn, self.castle, self.ep)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, State):
            return NotImplemented
        return self.key() == other.key()

    def __hash__(self) -> int:
        return hash(self.key())

    @staticmethod
    def startpos() -> "State":
        return State.from_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1")

    @staticmethod
    def from_fen(fen: str) -> "State":
        parts = fen.split()
        bb = [[0] * 6, [0] * 6]
        rows = parts[0].split("/")
        if len(rows) != 8:
            raise ValueError(f"Invalid FEN board field: {parts[0]!r}")
        for i, row in enumerate(rows):
            r = 7 - i
            c = 0
            for ch in row:
                if ch.isdigit():
                    c += int(ch)
                else:
                    col = WHITE if ch.isupper() else BLACK
                    bb[col][PIECE_CHARS.index(ch.upper())] |= 1 << sq(c, r)
                    c += 1
        turn = WHITE if parts[1] == "w" else BLACK
        cs = parts[2]
        castle = (
            (("K" in cs) << 0)
            | (("Q" in cs) << 1)
            | (("k" in cs) << 2)
            | (("q" in cs) << 3)
        )
        ep = -1
        if parts[3] != "-":
            ep = parse_sq(parts[3])
        return State(bb, turn, castle, ep)

    def to_fen(self, halfmove: int = 0, fullmove: int = 1) -> str:
        rows = []
        for r in range(7, -1, -1):
            out = []
            empty = 0
            for c in range(8):
                info = self.piece_at(sq(c, r))
                if info is None:
                    empty += 1
                else:
                    if empty:
                        out.append(str(empty))
                        empty = 0
                    col, p = info
                    ch = PIECE_CHARS[p]
                    out.append(ch if col == WHITE else ch.lower())
            if empty:
                out.append(str(empty))
            rows.append("".join(out))
        turn_s = "w" if self.turn == WHITE else "b"
        cs = ""
        if self.castle & 1:
            cs += "K"
        if self.castle & 2:
            cs += "Q"
        if self.castle & 4:
            cs += "k"
        if self.castle & 8:
            cs += "q"
        cs = cs or "-"
        ep_s = "-" if self.ep < 0 else sq_name(self.ep)
        return f"{'/'.join(rows)} {turn_s} {cs} {ep_s} {halfmove} {fullmove}"

    def __repr__(self) -> str:
        return f"State.from_fen({self.to_fen()!r})"


# ---- Original scalar algebraic rules (preserved verbatim in semantics) -----

def attacked(S: State, n: int, by: int) -> int:
    """Attack equation A(n) = 1 - prod_attackers (1 - geom * path) in {0, 1}."""
    occ = S.occ()
    c, r = n & 7, n >> 3
    bbs = S.bb[by]
    s = 1 if by == WHITE else -1
    for p in range(6):
        Bp = bbs[p]
        while Bp:
            low = Bp & -Bp
            m = low.bit_length() - 1
            Bp ^= low
            mc, mr = m & 7, m >> 3
            u, v = c - mc, r - mr
            if p == P:
                hit = (u * u == 1 and v == s)
            elif p in (N, K):
                hit = geom(p, u, v)
            else:
                hit = geom(p, u, v) and path_clear(occ, mc, mr, c, r)
            if hit:
                return 1
    return 0


def king_sq(S: State, color: int) -> int:
    return S.bb[color][K].bit_length() - 1


def apply(S: State, m: Move) -> State:
    """State transition F(S, m): B' = B - 2^f + 2^t with capture/castle/ep/promo."""
    f, t, promo = m
    T = S.copy()
    me, op = S.turn, 1 - S.turn
    piece_info = S.piece_at(f)
    if piece_info is None:
        raise ValueError(f"No piece at source square {sq_name(f)} for move {move_uci(m)}")
    _, p = piece_info
    T.bb[me][p] -= 1 << f
    for q in range(6):
        if a(T.bb[op][q], t):
            T.bb[op][q] -= 1 << t
    if p == P and t == S.ep:
        cap = t - 8 if me == WHITE else t + 8
        T.bb[op][P] -= 1 << cap
    T.bb[me][promo if promo else p] += 1 << t
    if p == K and abs(t - f) == 2:
        if t > f:
            T.bb[me][R] += (1 << (t - 1)) - (1 << (t + 1))
        else:
            T.bb[me][R] += (1 << (t + 1)) - (1 << (t - 2))
    for n, bit in ((4, 3), (7, 1), (0, 2), (60, 12), (63, 4), (56, 8)):
        if f == n or t == n:
            T.castle &= ~bit
    T.ep = (f + t) // 2 if (p == P and abs(t - f) == 16) else -1
    T.turn = op
    return T


def pseudo_moves(S: State) -> List[Move]:
    """Generate all pseudo-legal moves from the polynomial roots ROOTS[(p, f)]."""
    me, op = S.turn, 1 - S.turn
    own, their = S.occ(me), S.occ(op)
    occ = own | their
    s = 1 if me == WHITE else -1
    last = 7 if me == WHITE else 0
    start = 1 if me == WHITE else 6
    out: List[Move] = []
    for p in range(6):
        Bp = S.bb[me][p]
        while Bp:
            low = Bp & -Bp
            f = low.bit_length() - 1
            Bp ^= low
            c, r = f & 7, f >> 3
            if p == P:
                cands = []
                t = sq(c, r + s)
                if 0 <= r + s <= 7 and not a(occ, t):
                    cands.append(t)
                    t2 = sq(c, r + 2 * s)
                    if r == start and not a(occ, t2):
                        cands.append(t2)
                for u in (-1, 1):
                    if 0 <= c + u <= 7 and 0 <= r + s <= 7:
                        t = sq(c + u, r + s)
                        if a(their, t) or t == S.ep:
                            cands.append(t)
                for t in cands:
                    if (t >> 3) == last:
                        for pr in PROMO_PIECES:
                            out.append((f, t, pr))
                    else:
                        out.append((f, t, 0))
                continue
            for t in ROOTS[(p, f)]:
                if a(own, t):
                    continue
                if p in (B, R, Q):
                    if not path_clear(occ, c, r, t & 7, t >> 3):
                        continue
                out.append((f, t, 0))
            if p == K:
                home = 0 if me == WHITE else 56
                if f == home + 4:
                    ks, qs = (1, 2) if me == WHITE else (4, 8)
                    if (
                        S.castle & ks
                        and not a(occ, home + 5)
                        and not a(occ, home + 6)
                        and a(S.bb[me][R], home + 7)
                    ):
                        if not any(attacked(S, n, op) for n in (home + 4, home + 5, home + 6)):
                            out.append((f, home + 6, 0))
                    if (
                        S.castle & qs
                        and not any(a(occ, home + i) for i in (1, 2, 3))
                        and a(S.bb[me][R], home)
                    ):
                        if not any(attacked(S, n, op) for n in (home + 4, home + 3, home + 2)):
                            out.append((f, home + 2, 0))
    return out


def legal_moves(S: State) -> List[Move]:
    """All moves m with L(S, m) = geom * path * target * (1 - A(own king)) = 1."""
    me = S.turn
    res: List[Move] = []
    for m in pseudo_moves(S):
        T = apply(S, m)
        if not attacked(T, king_sq(T, me), 1 - me):
            res.append(m)
    return res


def in_check(S: State) -> int:
    """Return 1 if side to move is in check, else 0."""
    return attacked(S, king_sq(S, S.turn), 1 - S.turn)


def perft(S: State, d: int) -> int:
    """Count leaf nodes at depth d using the original scalar algebraic rules."""
    if d == 0:
        return 1
    ms = legal_moves(S)
    if d == 1:
        return len(ms)
    return sum(perft(apply(S, m), d - 1) for m in ms)


# ---- Alternative formulation: Bitboard-Compiled Algebraic Rules ------------
# Compiles the EXACT same displacement polynomials poly(p, u, v) = 0 and
# path_squares(f, t) into 64-bit masks (O(1) bitwise ray clearance & attack
# queries). Implemented separately for matched comparison against original.

def _build_compiled_tables():
    """Derive all bitboard masks exclusively from poly() and path_squares()."""
    root_masks: Dict[int, List[int]] = {}
    for p in (N, B, R, Q, K):
        masks = [0] * 64
        for s in range(64):
            m = 0
            for t in ROOTS[(p, s)]:
                m |= 1 << t
            masks[s] = m
        root_masks[p] = masks

    # Pawn attack masks derived from u^2 = 1, v = s
    # pawn_attackers[by_color][target_sq]: squares from which a pawn of `by_color`
    # attacks `target_sq`.
    pawn_attackers = [[0] * 64, [0] * 64]
    pawn_targets = [[0] * 64, [0] * 64]
    for s in range(64):
        c, r = s & 7, s >> 3
        for col, step in ((WHITE, 1), (BLACK, -1)):
            att = 0
            for u in (-1, 1):
                c2, r2 = c + u, r + step
                if 0 <= c2 <= 7 and 0 <= r2 <= 7:
                    t = sq(c2, r2)
                    att |= 1 << t
                    pawn_attackers[col][t] |= 1 << s
            pawn_targets[col][s] = att

    # Between masks: between[f][t] = bitboard of open segment P(f, t) for queen lines
    between = [[0] * 64 for _ in range(64)]
    for f in range(64):
        fc, fr = f & 7, f >> 3
        for t in ROOTS[(Q, f)]:
            bm = 0
            for n in path_squares(fc, fr, t & 7, t >> 3):
                bm |= 1 << n
            between[f][t] = bm

    # Ray masks by direction derived from ROOTS[(R/B, f)]
    # 8 directions: (dc, dr)
    # Positive bit-index rays (dir_idx 0..3): lowest set blocker stops the ray.
    # Negative bit-index rays (dir_idx 4..7): highest set blocker stops the ray.
    pos_dirs = ((1, 0), (0, 1), (1, 1), (-1, 1))
    neg_dirs = ((-1, 0), (0, -1), (-1, -1), (1, -1))
    rays_pos = [[0] * 64 for _ in range(4)]
    rays_neg = [[0] * 64 for _ in range(4)]
    for f in range(64):
        fc, fr = f & 7, f >> 3
        for idx_d, (dc, dr) in enumerate(pos_dirs):
            m = 0
            c2, r2 = fc + dc, fr + dr
            while 0 <= c2 <= 7 and 0 <= r2 <= 7:
                assert geom(Q, c2 - fc, r2 - fr) == 1
                m |= 1 << sq(c2, r2)
                c2 += dc
                r2 += dr
            rays_pos[idx_d][f] = m
        for idx_d, (dc, dr) in enumerate(neg_dirs):
            m = 0
            c2, r2 = fc + dc, fr + dr
            while 0 <= c2 <= 7 and 0 <= r2 <= 7:
                assert geom(Q, c2 - fc, r2 - fr) == 1
                m |= 1 << sq(c2, r2)
                c2 += dc
                r2 += dr
            rays_neg[idx_d][f] = m

    return root_masks, pawn_attackers, pawn_targets, between, rays_pos, rays_neg


(
    _ROOT_MASKS,
    _PAWN_ATTACKERS,
    _PAWN_TARGETS,
    _BETWEEN,
    _RAYS_POS,
    _RAYS_NEG,
) = _build_compiled_tables()

_ROOK_POS = (_RAYS_POS[0], _RAYS_POS[1])
_ROOK_NEG = (_RAYS_NEG[0], _RAYS_NEG[1])
_BISHOP_POS = (_RAYS_POS[2], _RAYS_POS[3])
_BISHOP_NEG = (_RAYS_NEG[2], _RAYS_NEG[3])


def _slider_attacks(sq_idx: int, occ: int, pos_tables, neg_tables) -> int:
    """Classical ray-scan derived strictly from polynomial ray masks."""
    att = 0
    for ray_tbl in pos_tables:
        r = ray_tbl[sq_idx]
        block = r & occ
        if block:
            first = (block & -block).bit_length() - 1
            r ^= ray_tbl[first]
        att |= r
    for ray_tbl in neg_tables:
        r = ray_tbl[sq_idx]
        block = r & occ
        if block:
            first = block.bit_length() - 1
            r ^= ray_tbl[first]
        att |= r
    return att


class FastAlgebraRules:
    """Bitboard-compiled implementation of the exact polynomial rules.

    All tables are synthesized from poly(p, u, v) = 0 at import time.
    Obstruction products prod_{n in P}(1 - a_n) are evaluated in O(1) bitwise
    operations via ray scans / between masks rather than scalar loops.
    """

    @staticmethod
    def rook_attacks(s: int, occ: int) -> int:
        return _slider_attacks(s, occ, _ROOK_POS, _ROOK_NEG)

    @staticmethod
    def bishop_attacks(s: int, occ: int) -> int:
        return _slider_attacks(s, occ, _BISHOP_POS, _BISHOP_NEG)

    @staticmethod
    def queen_attacks(s: int, occ: int) -> int:
        return (
            _slider_attacks(s, occ, _ROOK_POS, _ROOK_NEG)
            | _slider_attacks(s, occ, _BISHOP_POS, _BISHOP_NEG)
        )

    @staticmethod
    def attacked(S: State, n: int, by: int) -> int:
        bbs = S.bb[by]
        if _PAWN_ATTACKERS[by][n] & bbs[P]:
            return 1
        if _ROOT_MASKS[N][n] & bbs[N]:
            return 1
        if _ROOT_MASKS[K][n] & bbs[K]:
            return 1
        rq = bbs[R] | bbs[Q]
        occ = S.occ()
        if rq and (_ROOT_MASKS[R][n] & rq):
            if _slider_attacks(n, occ, _ROOK_POS, _ROOK_NEG) & rq:
                return 1
        bq = bbs[B] | bbs[Q]
        if bq and (_ROOT_MASKS[B][n] & bq):
            if _slider_attacks(n, occ, _BISHOP_POS, _BISHOP_NEG) & bq:
                return 1
        return 0

    @staticmethod
    def in_check(S: State) -> int:
        return FastAlgebraRules.attacked(S, king_sq(S, S.turn), 1 - S.turn)

    @staticmethod
    def pseudo_moves(S: State) -> List[Move]:
        me, op = S.turn, 1 - S.turn
        own, their = S.occ(me), S.occ(op)
        occ = own | their
        not_own = FULL_BOARD_MASK ^ own
        s_step = 8 if me == WHITE else -8
        last_rank = 7 if me == WHITE else 0
        start_rank = 1 if me == WHITE else 6
        out: List[Move] = []
        bbs = S.bb[me]

        # Pawns
        bp = bbs[P]
        ep_bit = (1 << S.ep) if S.ep >= 0 else 0
        cap_targets = their | ep_bit
        while bp:
            low = bp & -bp
            f = low.bit_length() - 1
            bp ^= low
            r = f >> 3
            t1 = f + s_step
            if 0 <= t1 < 64 and not ((occ >> t1) & 1):
                if (t1 >> 3) == last_rank:
                    for pr in PROMO_PIECES:
                        out.append((f, t1, pr))
                else:
                    out.append((f, t1, 0))
                    if r == start_rank:
                        t2 = t1 + s_step
                        if not ((occ >> t2) & 1):
                            out.append((f, t2, 0))
            caps = _PAWN_TARGETS[me][f] & cap_targets
            while caps:
                cl = caps & -caps
                t = cl.bit_length() - 1
                caps ^= cl
                if (t >> 3) == last_rank:
                    for pr in PROMO_PIECES:
                        out.append((f, t, pr))
                else:
                    out.append((f, t, 0))

        # Knights
        bn = bbs[N]
        while bn:
            low = bn & -bn
            f = low.bit_length() - 1
            bn ^= low
            dest = _ROOT_MASKS[N][f] & not_own
            while dest:
                dl = dest & -dest
                out.append((f, dl.bit_length() - 1, 0))
                dest ^= dl

        # Bishops
        bb_ = bbs[B]
        while bb_:
            low = bb_ & -bb_
            f = low.bit_length() - 1
            bb_ ^= low
            dest = _slider_attacks(f, occ, _BISHOP_POS, _BISHOP_NEG) & not_own
            while dest:
                dl = dest & -dest
                out.append((f, dl.bit_length() - 1, 0))
                dest ^= dl

        # Rooks
        br = bbs[R]
        while br:
            low = br & -br
            f = low.bit_length() - 1
            br ^= low
            dest = _slider_attacks(f, occ, _ROOK_POS, _ROOK_NEG) & not_own
            while dest:
                dl = dest & -dest
                out.append((f, dl.bit_length() - 1, 0))
                dest ^= dl

        # Queens
        bq = bbs[Q]
        while bq:
            low = bq & -bq
            f = low.bit_length() - 1
            bq ^= low
            dest = (
                _slider_attacks(f, occ, _ROOK_POS, _ROOK_NEG)
                | _slider_attacks(f, occ, _BISHOP_POS, _BISHOP_NEG)
            ) & not_own
            while dest:
                dl = dest & -dest
                out.append((f, dl.bit_length() - 1, 0))
                dest ^= dl

        # King + castling
        bk = bbs[K]
        if bk:
            f = bk.bit_length() - 1
            dest = _ROOT_MASKS[K][f] & not_own
            while dest:
                dl = dest & -dest
                out.append((f, dl.bit_length() - 1, 0))
                dest ^= dl
            home = 0 if me == WHITE else 56
            if f == home + 4:
                ks, qs = (1, 2) if me == WHITE else (4, 8)
                if (
                    (S.castle & ks)
                    and not (occ & ((1 << (home + 5)) | (1 << (home + 6))))
                    and ((bbs[R] >> (home + 7)) & 1)
                ):
                    if not (
                        FastAlgebraRules.attacked(S, home + 4, op)
                        or FastAlgebraRules.attacked(S, home + 5, op)
                        or FastAlgebraRules.attacked(S, home + 6, op)
                    ):
                        out.append((f, home + 6, 0))
                if (
                    (S.castle & qs)
                    and not (occ & ((1 << (home + 1)) | (1 << (home + 2)) | (1 << (home + 3))))
                    and ((bbs[R] >> home) & 1)
                ):
                    if not (
                        FastAlgebraRules.attacked(S, home + 4, op)
                        or FastAlgebraRules.attacked(S, home + 3, op)
                        or FastAlgebraRules.attacked(S, home + 2, op)
                    ):
                        out.append((f, home + 2, 0))
        return out

    @staticmethod
    def legal_moves(S: State) -> List[Move]:
        me = S.turn
        op = 1 - me
        res: List[Move] = []
        for m in FastAlgebraRules.pseudo_moves(S):
            T = apply(S, m)
            if not FastAlgebraRules.attacked(T, king_sq(T, me), op):
                res.append(m)
        return res

    @staticmethod
    def perft(S: State, d: int) -> int:
        if d == 0:
            return 1
        ms = FastAlgebraRules.legal_moves(S)
        if d == 1:
            return len(ms)
        return sum(FastAlgebraRules.perft(apply(S, m), d - 1) for m in ms)


# ---- Generalized Polynomial Piece Synthesis (Fairy Chess & Grid Motion) ----

@dataclass(frozen=True)
class PolynomialPiece:
    """Any board piece defined purely by a displacement polynomial P(u, v) = 0.

    If `is_slider` is True, intermediate squares on collinear rays must satisfy
    the obstruction product prod_{n in P(f, t)} (1 - a_n) = 1.
    """

    name: str
    symbol: str
    poly_fn: Callable[[int, int], int]
    is_slider: bool = False
    formula: str = ""

    def geom(self, u: int, v: int) -> bool:
        return not (u == 0 and v == 0) and self.poly_fn(u, v) == 0

    def roots_on_grid(self, width: int = 8, height: int = 8) -> List[List[int]]:
        """Solve P(u, v) = 0 across all squares of a width x height board."""
        table: List[List[int]] = []
        for s in range(width * height):
            c, r = s % width, s // width
            targets = [
                r2 * width + c2
                for r2 in range(height)
                for c2 in range(width)
                if self.geom(c2 - c, r2 - r)
            ]
            table.append(targets)
        return table


# Standard + fairy algebraic pieces synthesized purely from polynomial zero-loci
FAIRY_PIECES: Dict[str, PolynomialPiece] = {
    "R": PolynomialPiece("Rook", "R", lambda u, v: u * v, True, "u*v = 0"),
    "B": PolynomialPiece("Bishop", "B", lambda u, v: u * u - v * v, True, "u^2 - v^2 = 0"),
    "Q": PolynomialPiece("Queen", "Q", lambda u, v: u * v * (u * u - v * v), True, "u*v*(u^2 - v^2) = 0"),
    "N": PolynomialPiece("Knight", "N", lambda u, v: u * u + v * v - 5, False, "u^2 + v^2 - 5 = 0"),
    "K": PolynomialPiece("King", "K", lambda u, v: (u * u + v * v - 1) * (u * u + v * v - 2), False, "(u^2 + v^2 - 1)(u^2 + v^2 - 2) = 0"),
    "C": PolynomialPiece("Camel", "C", lambda u, v: u * u + v * v - 10, False, "u^2 + v^2 - 10 = 0"),
    "Z": PolynomialPiece("Zebra", "Z", lambda u, v: u * u + v * v - 13, False, "u^2 + v^2 - 13 = 0"),
    "G": PolynomialPiece("Giraffe", "G", lambda u, v: u * u + v * v - 17, False, "u^2 + v^2 - 17 = 0"),
    "A": PolynomialPiece(
        "Archbishop", "A",
        lambda u, v: (u * u - v * v) * (u * u + v * v - 5),
        True, "(u^2 - v^2)(u^2 + v^2 - 5) = 0",
    ),
    "H": PolynomialPiece(
        "Chancellor", "H",
        lambda u, v: (u * v) * (u * u + v * v - 5),
        True, "u*v*(u^2 + v^2 - 5) = 0",
    ),
    "M": PolynomialPiece(
        "Amazon", "M",
        lambda u, v: u * v * (u * u - v * v) * (u * u + v * v - 5),
        True, "u*v*(u^2 - v^2)*(u^2 + v^2 - 5) = 0",
    ),
}
