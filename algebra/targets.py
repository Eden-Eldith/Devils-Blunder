"""Compute the terminal set before the continuation pull. No external tables."""
from collections import defaultdict
from itertools import combinations
import numpy as np
import blunderbust as bb
from boards import FACES, apply, board, identity


def orbit(start, actions):
    seen = {start}
    queue = [start]
    for w in queue:
        for action in actions:
            v = action(w)
            if v not in seen:
                queue.append(v)
                seen.add(v)
    return seen


def projection(mask, generators):
    """U,R orbit of the six label planes restricted to corners or to edges."""
    initial = tuple(int(x) & mask for x in identity())
    return orbit(initial, [lambda s, g=g: tuple(apply(g, w) for w in s)
                           for g in generators])


class Targets:
    def __init__(self, turns):
        faces = turns.plans[::3]
        k = faces[:2]
        self.fixed = [i for i in range(54) if i % 9 != 4 and
                      all(bb.a(p[0], i) for p in k)]
        edges = [i for i in range(54) if i % 9 in (1, 3, 5, 7)]
        corners = [i for i in range(54) if i % 9 in (0, 2, 6, 8)]
        # One distinguished sticker per edge. A=<U,R,D,L> preserves this set.
        self.ref = [i for i in edges if FACES[i // 9] in 'UD' or
                    (FACES[i // 9] in 'FB' and i % 9 in (3, 5))]
        ref = board(self.ref)
        self.images = orbit(ref, [lambda w, g=g: apply(g, w) for g in faces])
        if len(self.images) != 2048 or len(self.fixed) != 16:
            raise ValueError('unexpected board orbit')
        self.positions = {m: bb.squares_from_bitboard(m) for m in self.images}
        self.project = [(part, projection(board(part), k)) for part in (edges, corners)]
        if [len(image) for _, image in self.project] != [5040, 29160]:
            raise ValueError('unexpected projection orbit')

    def possible_k(self, delta):
        # A failure in either projection rules out K. Reject the candidate
        # conservatively if both pass. The checker later tests exact membership.
        for part, image in self.project:
            planes = tuple(board(i for i in part if bb.a(int(delta[i]), j))
                           for j in range(6))
            if planes not in image:
                return False
        return True

    def cover(self, h, roots):
        layer = {}
        for mask in sorted(self.images):
            current = mask
            while current not in layer:
                layer[current] = mask
                current = board(h[self.positions[current]].tolist())
        touched = {layer[board(row)] for row in roots[:, self.ref].tolist()}
        return len(touched) == len(set(layer.values())) == 80

    def separated(self, h, roots):
        powers = np.empty((1260, 54), np.uint8)
        powers[0] = np.arange(54)
        for j in range(1, len(powers)):
            powers[j] = h[powers[j - 1]]
        sig = roots[:, self.fixed]
        bins = defaultdict(list)
        for i, row in enumerate(powers.min(0)[sig].tolist()):
            bins[bytes(row)].append(i)
        # Every set of exponents is an exact 1,260-bit support polynomial.
        allowed = {}
        for a in range(54):
            for j, b in enumerate(powers[:, a].tolist()):
                allowed[a, b] = allowed.get((a, b), 0) | (1 << j)
        for group in bins.values():
            for i, v in combinations(group, 2):
                common = (1 << 1260) - 1
                for a, b in zip(sig[i].tolist(), sig[v].tolist()):
                    common &= allowed[a, b]
                    if not common:
                        break
                while common:
                    low = common & -common
                    j = low.bit_length() - 1
                    delta = np.argsort(roots[v])[powers[j, roots[i]]]
                    if self.possible_k(delta):
                        return False
                    common ^= low
        return True
