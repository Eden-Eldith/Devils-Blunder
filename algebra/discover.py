"""Discover a repeating-word certificate from six boards and a target order."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np
import blunderbust as bb
from boards import MOVES, Turns, board, coefficients, identity, order_targets
from targets import Targets

LANES = 64
PAIRS = 4096
DEPTH = 4
INTERNAL = [i for i, m in enumerate(MOVES) if m[0] in 'UR' and '2' not in m]
EXTERNAL = [i for i, m in enumerate(MOVES) if m[0] in 'FBDL' and '2' not in m]
INVERSE = np.array([i + (1, -1, 0)[i % 3] for i in range(18)])


def prefixes(turns):
    """Compare all 18 actual successor boards before committing each turn."""
    rng = np.random.Generator(np.random.PCG64(54))
    length = 2 * PAIRS - DEPTH
    moves = np.empty((length, LANES), np.uint8)
    roots = np.empty((length // 2, LANES, 6), np.uint64)
    state = np.tile(identity(), (LANES, 1))
    for ply in range(length):
        if ply % 2 == 0:
            roots[ply // 2] = state
        candidates = turns.successors(state, range(18))
        # Each lane gets fresh target coefficients. Break equal distances by
        # move number. R fixes the same origin convention as the worked example.
        target = rng.integers(1 << 54, size=state.shape, dtype=np.uint64)
        distance = np.bitwise_count(candidates ^ target).sum(axis=2)
        legal = [MOVES.index('R')] if ply == 0 else (EXTERNAL if ply % 2 else INTERNAL)
        scores = distance[legal]
        if ply % 2 and ply > 1:
            scores[np.asarray(legal)[:, None] == INVERSE[moves[ply-2]]] = 1000
        moves[ply] = np.asarray(legal)[scores.argmin(axis=0)]
        state = candidates[moves[ply], np.arange(LANES)]
    return moves, roots, state


def endings(turns, prefix, state):
    """Branch all legal signed turns for the final two pairs."""
    levels = [state]
    edges = []
    lane = np.arange(len(state))
    for step in range(DEPTH):
        moves = EXTERNAL if step % 2 else INTERNAL
        candidates = turns.successors(levels[-1], moves)
        legal = np.ones((len(lane), len(moves)), bool)
        if step % 2:
            previous = prefix[-1, lane] if step == 1 else edges[-2][1][edges[-1][0]]
            legal &= moves != INVERSE[previous, None]
            if step == DEPTH - 1:
                legal &= moves != INVERSE[prefix[1, lane], None]
        parent, col = np.nonzero(legal)
        edges.append((parent, np.asarray(moves)[col]))
        levels.append(candidates[col, parent])
        lane = lane[parent]
    return levels, edges


def ancestry(edges, leaf):
    path = [leaf]
    for parent, _ in reversed(edges):
        path.append(int(parent[path[-1]]))
    return path[::-1]


def terminal_set(turns, roots, levels, edges):
    """A leaf wins only if it meets all three seed conditions."""
    targets = Targets(turns)
    order, square = order_targets(levels[-1])
    covered = np.zeros_like(order)
    wins = np.zeros_like(order)
    for leaf in np.flatnonzero(order & square):
        path = ancestry(edges, leaf)
        h = coefficients(levels[-1][leaf:leaf+1])[0]
        boards = np.vstack([roots[:, path[0]], *[levels[j][path[j]] for j in range(0, DEPTH, 2)]])
        all_roots = coefficients(boards)
        if targets.cover(h, all_roots):
            covered[leaf] = True
            wins[leaf] = targets.separated(h, all_roots)
    return wins, [int(x.sum()) for x in (order, order & square, covered, wins)]


def pull(edges, wins):
    """Existential Boolean pull, length masks and counts on the continuation tree."""
    logic, count = bb.BooleanAlgebra(), bb.ProofCountAlgebra()
    values = [logic.mate_terminal() if w else logic.nonmate_terminal() for w in wins]
    counts = [count.mate_terminal() if w else count.nonmate_terminal() for w in wins]
    lengths = [bb.compose_length_mask([], bool(w)) for w in values]
    choices, reached = [], [sum(values)]
    for depth, (parents, moves) in enumerate(reversed(edges), 1):
        limits = np.r_[0, 1 + np.flatnonzero(np.diff(parents)), len(parents)]
        select, above, sizes, masks = [], [], [], []
        for lo, hi in zip(limits, limits[1:]):
            live = logic.combine_attacker(values[lo:hi])
            length = bb.compose_length_mask(lengths[lo:hi])
            source = board(int(moves[i]) for i in range(lo, hi) if values[i])
            legal = board(EXTERNAL if depth % 2 else INTERNAL)
            if live and bb.bucket_screen(length, source, 1 << depth, legal):
                # Prefer the child with the most surviving complete suffixes.
                valid = [i for i in range(lo, hi) if values[i] and
                         lengths[i] & (1 << (depth - 1)) and bb.a(legal, int(moves[i]))]
                select.append(max(valid, key=counts.__getitem__))
                sizes.append(count.combine_attacker(counts[lo:hi]))
                masks.append(length)
                above.append(1)
            else:
                select.append(None)
                sizes.append(0)
                masks.append(0)
                above.append(0)
        choices.append(select)
        values, counts, lengths = above, sizes, masks
        reached.append(sum(values))
    if not any(values):
        raise ValueError('no winning continuation')
    node = max((i for i, v in enumerate(values) if v), key=counts.__getitem__)
    path = [node]
    for select in reversed(choices):
        path.append(select[path[-1]])
    return path, reached, counts[node]


def discover():
    turns = Turns()
    prefix, roots, state = prefixes(turns)
    levels, edges = endings(turns, prefix, state)
    wins, filters = terminal_set(turns, roots, levels, edges)
    path, reached, multiplicity = pull(edges, wins)
    suffix = [int(moves[path[j+1]]) for j, (_, moves) in enumerate(edges)]
    word = [MOVES[m] for m in prefix[:, path[0]].tolist() + suffix]
    raw = (' '.join(word) + '\n').encode('ascii')
    record = dict(prefix_plies=len(prefix), widths=list(map(len, levels)),
                  prefix_successors=18 * prefix.size, order_1260=filters[0],
                  also_square_safe=filters[1], also_all_layers=filters[2],
                  also_separated=filters[3],
                  winning_nodes_from_leaves=reached, chosen_path=path,
                  winning_suffixes_in_lane=multiplicity, suffix=word[-DEPTH:],
                  prefix_moves_sha256=sha256(prefix.tobytes()).hexdigest(),
                  leaf_planes_sha256=sha256(levels[-1].astype('<u8').tobytes()).hexdigest(),
                  winning_bitmap_sha256=sha256(wins.tobytes()).hexdigest(),
                  turns=len(word), certificate_sha256=sha256(raw).hexdigest())
    return raw, record


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=False)
    raw, record = discover()
    text = json.dumps(record, indent=2) + '\n'
    (out / 'certificate.txt').write_bytes(raw)
    (out / 'record.json').write_text(text, encoding='ascii')
    print(text, end='')
