"""
Dual-domain Bitboard Generating Function masks and PyAna arithmetic-interval codec.

Implements P. C. O'Brien's Bitboard Generating Function (13 Dec 2026):
  1. Square-address domain: B_S(x) = sum_{n in S} x^n evaluated at x = 2.
  2. Continuation-length domain: L(p) = OR_{w in W(p)} 2^{|w|}, distinct from
     physical square addresses; composes upward via shift L(parent) = OR (L(c) << 1).
  3. Per-check reply masks R_m preserving move identity (from, to, promo).
  4. PyAna uniform arithmetic-interval path codec (R = 2,001: 2,000 standard
     chess move ranks + 1 delimiter, 5-symbol restart blocks, 11 bits/symbol).
  5. Safe EBNF evaluator for bitboard mask expressions.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from blunderbust.rules import (
    B,
    BLACK,
    FULL_BOARD_MASK,
    K,
    Move,
    N,
    P,
    PROMO_PIECES,
    Q,
    R,
    ROOTS,
    State,
    WHITE,
    apply,
    geom,
    in_check,
    legal_moves,
    move_uci,
    parse_sq,
    sq,
    sq_name,
)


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


def check_masks(S: State) -> Tuple[int, int, int, Dict[Move, int]]:
    """Compute dual-domain check masks from the current position alone.

    Returns (lengths, sources, mate_landings, replies):
      - lengths:       length-domain bitmask L (bit 0 if terminal, bit 1 if
                       any mate-in-1 check exists, bit 2 if any check has replies)
      - sources:       square-domain mask F of checking piece source squares
      - mate_landings: square-domain mask of mating landing squares (R_m = 0)
      - replies:       dict mapping each checking move m -> reply landing mask R_m
    """
    moves = legal_moves(S)
    lengths = 1 if not moves else 0
    sources = 0
    landings = 0
    replies: Dict[Move, int] = {}
    for m in moves:
        child = apply(S, m)
        if not in_check(child):
            continue
        reply = 0
        for _, t, _ in legal_moves(child):
            reply |= 1 << t
        replies[m] = reply
        sources |= 1 << m[0]
        lengths |= 1 << (2 if reply else 1)
        if not reply:
            landings |= 1 << m[1]
    return lengths, sources, landings, replies


def compose_length_mask(child_masks: Iterable[int], is_terminal: bool = False) -> int:
    """Algebraic shift composition in B[z]: L(parent) = OR_c (L(c) << 1) | terminal."""
    out = 1 if is_terminal else 0
    for lm in child_masks:
        out |= (lm << 1) & FULL_BOARD_MASK
    return out


def window_length_mask(
    ply: int,
    depth: int,
    alpha: int,
    beta: int,
    mate_score: int = 32000,
    max_ply: int = 246,
) -> int:
    """Construct the PyAna Mode 3 admissible mate-length bitmask Q.

    Q = OR_{k in K_+ union K_-} 2^k, where:
      D   = min(63, depth, max_ply - ply - 1)
      K_+ = {odd  k in [1..D] :  mate_score - ply - k >= beta}
      K_- = {even k in [1..D] : -mate_score + ply + k <= alpha}
    """
    cap = min(63, depth, max_ply - ply - 1)
    q = 0
    for k in range(1, cap + 1):
        if k & 1:
            if mate_score - ply - k >= beta:
                q |= 1 << k
        else:
            if -mate_score + ply + k <= alpha:
                q |= 1 << k
    return q


def bucket_screen(length_mask: int, source_mask: int, query_mask: int, own_occ: int) -> bool:
    """O(1) dual-domain bucket rejection test: returns True iff bucket may match."""
    return ((length_mask & query_mask) != 0) and ((source_mask & own_occ) != 0)


def move_word_support(moves: Sequence[Move]) -> Tuple[int, int, int]:
    """Return (square_support S(w), first_source F, length_bit 2^|w|) for an ordered word."""
    support = 0
    for f, t, _ in moves:
        support |= (1 << f) | (1 << t)
    first_src = (1 << moves[0][0]) if moves else 0
    length_bit = (1 << len(moves)) if len(moves) < 64 else 0
    return support, first_src, length_bit


# ---- PyAna Arithmetic-Interval Move Codec (R = 2,001, 5-symbol blocks) -----

class IntervalCodec:
    """Uniform integer arithmetic-interval codec for standard chess move words.

    Enumerates all 2,000 standard chess move symbols in (from, to, tag) order:
      - 1,456 nonzero rank/file/diagonal displacements
      -   336 knight displacements
      -   176 promotions (44 directed pawn promotion pairs x 4 promo pieces)
      -    28 en passant captures (14 rank-5 white + 14 rank-4 black pairs)
      -     4 castling moves (e1g1, e1c1, e8g8, e8c8)
    Plus delimiter symbol at rank 2,000 (radix R = 2,001).
    Encodes 5-symbol blocks without overflow in uint64 (2001^5 < 2^55), packing
    11 bits per symbol.
    """

    RADIX = 2001
    DELIMITER = 2000
    BLOCK_SIZE = 5
    BITS_PER_SYMBOL = 11

    def __init__(self) -> None:
        # Tag meanings: 0=normal, 1..4=promo(N,B,R,Q), 5=en_passant, 6=castle
        symbols: List[Tuple[int, int, int]] = []
        cuts = [0] * 65
        for f in range(64):
            cuts[f] = len(symbols)
            fc, fr = f & 7, f >> 3
            # 1. Nonzero rank/file/diagonal displacements (Q polynomial roots)
            q_targets = sorted(ROOTS[(Q, f)])
            # 2. Knight displacements (N polynomial roots)
            n_targets = sorted(ROOTS[(N, f)])
            geom_targets = sorted(set(q_targets) | set(n_targets))
            for t in geom_targets:
                symbols.append((f, t, 0))
            # 3. Promotions (rank 6->7 for White, rank 1->0 for Black, |u| <= 1)
            if fr == 6:
                for u in (-1, 0, 1):
                    if 0 <= fc + u <= 7:
                        t = sq(fc + u, 7)
                        for pr in (N, B, R, Q):
                            symbols.append((f, t, pr))
            elif fr == 1:
                for u in (-1, 0, 1):
                    if 0 <= fc + u <= 7:
                        t = sq(fc + u, 0)
                        for pr in (N, B, R, Q):
                            symbols.append((f, t, pr))
            # 4. En passant (rank 4->5 for White, rank 3->2 for Black, |u| == 1)
            if fr == 4:
                for u in (-1, 1):
                    if 0 <= fc + u <= 7:
                        symbols.append((f, sq(fc + u, 5), 5))
            elif fr == 3:
                for u in (-1, 1):
                    if 0 <= fc + u <= 7:
                        symbols.append((f, sq(fc + u, 2), 5))
            # 5. Castling (e1->g1/c1, e8->g8/c8)
            if f == 4:
                symbols.append((4, 6, 6))
                symbols.append((4, 2, 6))
            elif f == 60:
                symbols.append((60, 62, 6))
                symbols.append((60, 58, 6))
        cuts[64] = len(symbols)
        assert len(symbols) == 2000, f"Expected 2000 symbols, got {len(symbols)}"
        self.symbols = symbols
        self.cuts = cuts
        self.rank_of: Dict[Tuple[int, int, int], int] = {sym: i for i, sym in enumerate(symbols)}

    def move_rank(self, f: int, t: int, tag: int = 0) -> int:
        return self.rank_of[(f, t, tag)]

    def encode_ranks(self, ranks: Sequence[int]) -> bytes:
        """Encode a sequence of integer ranks in [0..2000] into packed bytes."""
        bit_buf = 0
        bit_len = 0
        out = bytearray()
        for start in range(0, len(ranks), self.BLOCK_SIZE):
            block = ranks[start : start + self.BLOCK_SIZE]
            z = 0
            for a_i in block:
                if not (0 <= a_i < self.RADIX):
                    raise ValueError(f"Symbol rank out of range: {a_i}")
                z = z * self.RADIX + a_i
            nbits = self.BITS_PER_SYMBOL * len(block)
            bit_buf = (bit_buf << nbits) | z
            bit_len += nbits
            while bit_len >= 8:
                bit_len -= 8
                out.append((bit_buf >> bit_len) & 0xFF)
                bit_buf &= (1 << bit_len) - 1
        if bit_len > 0:
            out.append((bit_buf << (8 - bit_len)) & 0xFF)
        return bytes(out)

    def decode_ranks(self, payload: bytes, count: int) -> List[int]:
        """Decode `count` integer ranks from an encoded interval stream."""
        total_bits = self.BITS_PER_SYMBOL * count
        raw = int.from_bytes(payload, "big")
        pad = len(payload) * 8 - total_bits
        if pad < 0:
            raise ValueError("Payload too short for requested symbol count")
        raw >>= pad
        # Slice blocks from left to right
        blocks: List[int] = []
        rem = count
        while rem > 0:
            k = min(self.BLOCK_SIZE, rem)
            blocks.append(k)
            rem -= k
        result_blocks: List[List[int]] = []
        for k in reversed(blocks):
            nbits = self.BITS_PER_SYMBOL * k
            z = raw & ((1 << nbits) - 1)
            raw >>= nbits
            syms = [0] * k
            for i in range(k - 1, -1, -1):
                z, syms[i] = divmod(z, self.RADIX)
            result_blocks.append(syms)
        out: List[int] = []
        for b in reversed(result_blocks):
            out.extend(b)
        return out


# ---- Safe EBNF Bitboard Mask Expression Evaluator --------------------------

_TOKEN_RE = re.compile(
    r"\s*(?:(0x[0-9a-fA-F]+)|(#[0-9]+)|([a-h][1-8])|([0-9]+)|([|^&~(){},]))"
)


class MaskEvaluator:
    """Evaluator for Phil's bitboard generating-function mask syntax.

    Supports square literals (e1), bit addresses (#40), decimal and hex masks,
    set literals ({e1, g1}), complement (~), intersection (&), symmetric
    difference (^), union (|), and parentheses.
    """

    @classmethod
    def evaluate(cls, expr: str) -> int:
        tokens: List[Tuple[str, str]] = []
        pos = 0
        while pos < len(expr):
            if expr[pos].isspace():
                pos += 1
                continue
            m = _TOKEN_RE.match(expr, pos)
            if not m:
                raise ValueError(f"Unexpected token at position {pos}: {expr[pos:]!r}")
            pos = m.end()
            if m.group(1):
                tokens.append(("HEX", m.group(1)))
            elif m.group(2):
                tokens.append(("ADDR", m.group(2)))
            elif m.group(3):
                tokens.append(("SQ", m.group(3)))
            elif m.group(4):
                tokens.append(("DEC", m.group(4)))
            else:
                tokens.append(("OP", m.group(5)))
        parser = _MaskParser(tokens)
        val = parser.parse_expr()
        if parser.pos != len(tokens):
            raise ValueError(f"Trailing tokens: {tokens[parser.pos:]}")
        return val & FULL_BOARD_MASK


class _MaskParser:
    def __init__(self, tokens: List[Tuple[str, str]]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Optional[Tuple[str, str]]:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consume(self, expected_op: Optional[str] = None) -> Tuple[str, str]:
        tok = self.peek()
        if tok is None:
            raise ValueError("Unexpected end of expression")
        if expected_op is not None and (tok[0] != "OP" or tok[1] != expected_op):
            raise ValueError(f"Expected {expected_op!r}, got {tok}")
        self.pos += 1
        return tok

    def parse_expr(self) -> int:
        val = self.parse_xor()
        while self.peek() == ("OP", "|"):
            self.consume("|")
            val |= self.parse_xor()
        return val

    def parse_xor(self) -> int:
        val = self.parse_meet()
        while self.peek() == ("OP", "^"):
            self.consume("^")
            val ^= self.parse_meet()
        return val

    def parse_meet(self) -> int:
        val = self.parse_unary()
        while self.peek() == ("OP", "&"):
            self.consume("&")
            val &= self.parse_unary()
        return val

    def parse_unary(self) -> int:
        if self.peek() == ("OP", "~"):
            self.consume("~")
            return (~self.parse_unary()) & FULL_BOARD_MASK
        return self.parse_atom()

    def parse_atom(self) -> int:
        tok = self.peek()
        if tok is None:
            raise ValueError("Unexpected end of expression")
        kind, text = tok
        if kind == "SQ":
            self.consume()
            return 1 << parse_sq(text)
        if kind == "ADDR":
            self.consume()
            idx = int(text[1:])
            if not (0 <= idx < 64):
                raise ValueError(f"Address out of range 0..63: {text}")
            return 1 << idx
        if kind == "HEX":
            self.consume()
            val = int(text, 16)
            if not (0 <= val <= FULL_BOARD_MASK):
                raise ValueError(f"Hex mask out of uint64 range: {text}")
            return val
        if kind == "DEC":
            self.consume()
            val = int(text, 10)
            if not (0 <= val <= FULL_BOARD_MASK):
                raise ValueError(f"Decimal mask out of uint64 range: {text}")
            return val
        if tok == ("OP", "("):
            self.consume("(")
            val = self.parse_expr()
            self.consume(")")
            return val
        if tok == ("OP", "{"):
            self.consume("{")
            val = 0
            if self.peek() != ("OP", "}"):
                while True:
                    mtok = self.consume()
                    if mtok[0] == "SQ":
                        val |= 1 << parse_sq(mtok[1])
                    elif mtok[0] == "ADDR":
                        idx = int(mtok[1][1:])
                        if not (0 <= idx < 64):
                            raise ValueError(f"Address out of range 0..63: {mtok[1]}")
                        val |= 1 << idx
                    else:
                        raise ValueError(f"Invalid set member: {mtok}")
                    if self.peek() == ("OP", ","):
                        self.consume(",")
                    else:
                        break
            self.consume("}")
            return val
        raise ValueError(f"Unexpected token: {tok}")
