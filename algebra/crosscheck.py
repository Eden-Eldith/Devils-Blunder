"""Post-discovery audit of the entire candidate batch with geometric rotations."""
from collections import defaultdict
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys
import numpy as np
from boards import MOVES, Turns, coefficients
from discover import prefixes, endings

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from construction.tensors import tokens, T
from construction.cube import K, P

if not __debug__:
    raise SystemExit('Enable assertions')

record = json.loads((HERE / 'result/record.json').read_text())
moves = T[[tokens.index(m) for m in MOVES]]
unit = np.arange(54, dtype=np.uint8)
fixed = np.where((moves[0] == unit) & (moves[3] == unit) & (unit % 9 != 4))[0]
ref = [1, 3, 5, 7, 21, 23, 28, 30, 32, 34, 48, 50]


def same_layer_test(h, roots):
    # Every root gives a member of the 2048-set orbit. Close under h.
    covered = set()
    for row in roots[:, ref]:
        ids = np.sort(row)
        while ids.tobytes() not in covered:
            covered.add(ids.tobytes())
            ids = np.sort(h[ids])
    return len(covered) == 2048


def distinct(h, roots):
    powers = np.empty((1260, 54), np.uint8)
    powers[0] = unit
    for j in range(1, 1260):
        powers[j] = powers[j - 1, h]
    sig = roots[:, fixed]
    bins = defaultdict(list)
    for i, key in enumerate(powers.min(0)[sig]):
        bins[key.tobytes()].append(i)
    for group in bins.values():
        for a, b in combinations(group, 2):
            js = np.flatnonzero(powers[:, sig[a, 0]] == sig[b, 0])
            for col in range(1, len(fixed)):
                js = js[powers[js, sig[a, col]] == sig[b, col]]
                if not len(js):
                    break
            for j in js:
                delta = np.argsort(roots[b])[powers[j, roots[a]]]
                if K.contains(P(delta.tolist())):
                    return False
    return True


def main():
    t = Turns()
    prefix, boards, state = prefixes(t)
    levels, edges = endings(t, prefix, state)
    assert sha256(prefix.tobytes()).hexdigest() == record['prefix_moves_sha256']
    assert sha256(levels[-1].astype('<u8').tobytes()).hexdigest() == record['leaf_planes_sha256']
    assert (prefix[0] == MOVES.index('R')).all()
    assert (prefix[0::2] < 6).all() and (prefix[1::2] >= 6).all()
    assert (prefix % 3 != 2).all()
    connectors = prefix[1::2]
    assert not np.any((connectors[:-1] // 3 == connectors[1:] // 3) &
                      (connectors[:-1] != connectors[1:]))
    assert np.array_equal(coefficients(t.successors(boards[0, :1], range(18))[:, 0]), moves)
    current = np.tile(unit, (len(state), 1))
    roots = []
    for i, choice in enumerate(prefix):
        if not i % 2:
            roots.append(current)
        current = np.take_along_axis(current, moves[choice], axis=1)
    roots = np.array(roots).transpose(1, 0, 2)
    assert np.array_equal(coefficients(boards.reshape(-1, 6)).reshape(boards.shape[:2] + (54,)),
                          roots.transpose(1, 0, 2))
    replay = [current]
    for i, (parents, choices) in enumerate(edges):
        # Enumerate the legal continuations independently, in face order.
        expected = []
        for node in range(len(replay[-1])):
            for move in range(18):
                if move % 3 == 2 or (move < 6) != (i % 2 == 0):
                    continue
                if i % 2:
                    previous = prefix[-1, edges[0][0][node]] if i == 1 else edges[1][1][edges[2][0][node]]
                    if (move // 3 == previous // 3 and move != previous):
                        continue
                    if i == 3:
                        lane = edges[0][0][edges[1][0][edges[2][0][node]]]
                        first = prefix[1, lane]
                        if move // 3 == first // 3 and move != first:
                            continue
                expected.append((node, move))
        assert np.array_equal(expected, np.column_stack([parents, choices]))
        replay.append(np.take_along_axis(replay[-1][parents], moves[choices], axis=1))
    for a, b in zip(replay, levels):
        assert np.array_equal(a, coefficients(b))
    leaves = replay[-1]
    # Power full permutations independently of the packed substitution code.
    def power(n):
        out, g = np.broadcast_to(unit, leaves.shape), leaves
        while n:
            if n % 2:
                out = np.take_along_axis(out, g, axis=1)
            n //= 2
            g = np.take_along_axis(g, g, axis=1)
        return (out != unit).sum(1)
    order = power(1260) == 0
    half = power(630)
    for support in (half, power(420), power(252), power(180)):
        order &= support != 0
    safe = order & (half != 20)
    hits = np.zeros_like(order)
    covers = 0
    for leaf in np.flatnonzero(safe):
        j = edges[2][0][edges[3][0][leaf]]
        lane = edges[0][0][edges[1][0][j]]
        starts = np.vstack((roots[lane], replay[0][lane], replay[2][j]))
        if same_layer_test(leaves[leaf], starts):
            covers += 1
            hits[leaf] = distinct(leaves[leaf], starts)
    assert [order.sum(), safe.sum(), covers, hits.sum()] == [
        record[key] for key in ('order_1260', 'also_square_safe', 'also_all_layers', 'also_separated')]
    assert sha256(hits.tobytes()).hexdigest() == record['winning_bitmap_sha256']
    assert hits[record['chosen_path'][-1]]
    print('All 18 moves, all prefix roots and every suffix state agree.')
    print('Leaf count, order, face squares, coverage, distinctness:',
          len(hits), order.sum(), safe.sum(), covers, hits.sum())


if __name__ == '__main__':
    main()
