"""Cube adapter. The signed edge operators come from the six bitboards."""
from pathlib import Path
import sys
from collections import Counter, defaultdict
import numpy as np
import blunderbust as bb
from blunderbust.endgame import solve_pull_cpu
from blunderbust.applications.plan_filter import DualDomainSequenceCache

sys.path.append(str(Path(__file__).resolve().parents[1] / 'algebra'))
from boards import Turns, identity, coefficients, MOVES, FACES

INSIDE = ('U', "U'", 'R', "R'")
OUTSIDE = ('F', "F'", 'B', "B'", 'D', "D'", 'L', "L'")
PAIRS = [(a,b) for b in OUTSIDE for a in INSIDE]
ID = np.arange(12)
POW = 1 << ID
MASKS = np.arange(4096)
BITS = ((MASKS[:, None] & POW) != 0).astype(int)


def transform(p, m):
    return m ^ (BITS @ (1 << p))


def signed_edges():
    t = Turns()
    faces = t.plans[::3]
    slots = [i for i in range(54) if i % 9 in (1,3,5,7)]
    def incident(i):
        return ''.join(f for f, g in zip(FACES, faces) if not bb.a(g[0], i))
    grouped = defaultdict(list)
    for i in slots:
        grouped[incident(i)].append(i)
    names = [''.join(sorted(n, key=FACES.index)) for n in 'UR UF UL UB DR DF DL DB FR FL BL BR'.split()]
    ordered = [sorted(grouped[key], key=lambda x: 'UDFBRL'.index(FACES[x//9])) for key in names]
    lookup = {v:(i,flip) for i,row in enumerate(ordered) for flip,v in enumerate(row)}
    raw = coefficients(t.successors(identity()[None], range(18))[:, 0])
    plans = [raw[MOVES.index(a)][raw[MOVES.index(b)]] for a,b in PAIRS]
    ops = []
    for plan in plans:
        entries = [lookup[plan[x]] for x,y in ordered]
        perm = np.array([i for i,flip in entries])
        mask = bb.bitboard_from_squares(i for i,flip in entries if flip)
        ops.append((perm, mask))
    return np.array(plans), ops


def inv(op):
    p, m = op
    r = np.argsort(p)
    return r, int(transform(r, 0)[m])


def compose(s, op):
    p,m = s
    q,b = op
    return p[q], int(m ^ (BITS[b] @ (1 << p)))


def product(seq, ops):
    s = (ID, 0)
    for token in seq:
        s = compose(s,ops[token])
    return s


def orbit_table(goal):
    action = transform(*goal)
    layer = np.full(4096, -1, int)
    groups = []
    for i in MASKS[BITS.sum(1)%2==0]:
        if layer[i] >= 0:
            continue
        members = []
        while layer[i] < 0:
            layer[i] = len(groups)
            members.append(int(i))
            i = action[i]
        groups.append(members)
    assert sorted(map(len, groups)) == [4]*8+[28]*72
    return layer, groups


def objective(trial, ops):
    # Choose a seven-cycle, two flipped transpositions and a fixed edge.
    # The DL sticker stays put before the final D or L connector.
    rng = np.random.default_rng(trial)
    q = 16 + (trial % 4)*4
    y = int(np.where(ops[q][0] == 6)[0][0])
    a,b,c,*ring = rng.permutation([i for i in range(12) if i not in (6,y)])
    p = ID.copy()
    p[6], p[y] = y,6
    p[a],p[b] = b,a
    p[ring] = np.roll(ring,-1)
    goal = p, (1 << y) | (1 << a)
    return goal, q


class Planning:
    def __init__(self, ops):
        # r is the desired orientation expressed in the current frame.
        # After pair g the new residual is g^{-1}r. The terminal is 0.
        self.ops = ops
        self.step = np.stack([transform(*inv(s)) for s in ops[:16]], axis=1)
        self.nodes = np.where((BITS.sum(1)%2==0) & (BITS[:,6]==0))[0]
        src = self.nodes
        edges = [(src, target[src]) for target in self.step.T]
        legal = np.isin(MASKS, src)
        # The single forced reply leaves the state unchanged.
        self.d = solve_pull_cpu(4096, MASKS==0, legal, legal.astype(int),
                                ~legal, edges, [(src, src)])[1]
        assert (self.d[src]>=0).all()
        self.trace = []
        self.cache = DualDomainSequenceCache(4096)
        # Cache every shortest initial segment of up to three pairs. A
        # different-length entry can coexist with the shortest route.
        plans = {0:[()]}
        for dist in range(1, int(self.d.max())+1):
            for r in np.flatnonzero(self.d==dist):
                row = []
                for token, child in enumerate(self.step[r]):
                    if self.d[child] == dist-1:
                        for tail in plans[child]:
                            row.append((token,)+tail)
                plans[r] = sorted(set(path[:3] for path in row))
                for plan in plans[r]:
                    for k in range(1,len(plan)+1):
                        if k == len(plan) or plan[:k] not in self.cache.buckets[r].plans:
                            self.cache.insert(r, plan[:k])
        self.stats = Counter()

    def query(self, r, depth, first):
        choices, n = self.cache.query_screened(r,1 << depth,first)
        self.stats.update(queries=1, scanned=n, accepted=len(choices), skipped=int(n==0))
        return choices


def prefix(planning, trial, n, goal, policy='universal_5int', *, rank=None):
    """At each step rank cached shortest paths into unvisited layers."""
    ops = planning.ops
    rng = np.random.default_rng(100000 + trial)
    layers, groups = orbit_table(goal)
    sizes = np.array(list(map(len,groups)))
    nodes = planning.nodes
    labels = layers[nodes]
    visited = np.zeros(80,bool)
    visited[0] = True
    current = (ID,0)
    word, log = [], []
    planning.trace = log
    planning.scores = []
    planning.stats.clear()
    turns = np.array([o[1] for o in ops[:16]])
    while len(word)<n:
        p, m = current
        action = transform(p,m)
        residual = transform(*inv(current))[nodes]
        dist = planning.d[residual]
        target = (~visited[labels]) & (sizes[labels]==4)
        if not target.any():
            target = ~visited[labels]
        incoming = layers[action[turns]]
        allowed = bb.bitboard_from_squares(np.where(~visited[incoming])[0].tolist())
        if not allowed:
            return None
        # Query for the least available horizon to a target. No silent fallback.
        options = {}
        for d in sorted(set(dist[target].tolist())):
            step = min(d,3,n-len(word))
            for r in residual[target & (dist==d)]:
                for path in planning.query(r,step,allowed):
                    if path in options:
                        continue
                    s, seen = current, []
                    for token in path:
                        s = compose(s, ops[token])
                        z = layers[s[1]]
                        if visited[z] or z in seen:
                            break
                        seen.append(z)
                    else:
                        options[path] = (s,seen)
            if options:
                break
        if not options:
            return None
        feats = []
        for (p1,m1),seen in options.values():
            after = visited.copy()
            after[seen] = True
            exits = layers[m1 ^ (BITS[turns] @ (1 << p1))]
            left = ~after[labels]
            rare = left & (sizes[labels]==4)
            remain = rare if rare.any() else left
            # Reduce the other side's mobility (blocked exits), reward a
            # rare hit, and minimise distance to the next target and its box.
            rem = planning.d[transform(*inv((p1,m1)))[nodes[remain]]]
            mob = int(after[exits].sum())
            chk = int(sizes[seen[-1]]==4)
            cen = len(np.unique(exits[~after[exits]]))
            kk = int(rem.min())
            box = int((sizes[~after]==4).sum())
            feats.append([mob,chk,cen,kk,box,0,0])
        if rank is None:
            costs = bb.eval_small_integer_formula(np.asarray(feats),policy)
            ties = np.flatnonzero(costs == costs.min())
            k = int(rng.choice(ties))
        else:
            costs, k = rank(options, np.array(feats), visited, labels, rng)
            ties = np.flatnonzero(costs == costs.min())
            assert k in ties
        for i,path in enumerate(options):
            planning.scores.append([len(word)+1, path, float(costs[i]), i==k, feats[i][:5]])
        pick = list(options)[k]
        current, seen = options[pick]
        visited[seen] = True
        word.extend(pick)
        log.append([len(word),len(options),len(ties),float(costs[k]),list(pick),list(map(int,seen)),feats[k][:5]])
    if np.any((sizes==4) & ~visited):
        return None
    return word, log, visited
