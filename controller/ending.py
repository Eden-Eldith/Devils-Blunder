"""Solve the finite game of edge-compatible endings, then play its winning policy."""
import numpy as np
import blunderbust as bb
from blunderbust.applications.plan_filter import DualDomainSequenceCache
from blunderbust.endgame import solve_pull_cpu
from model import product, compose, orbit_table


def finish(ops, goal, word, used, endpoints, choose_first=False, scores=None):
    # Each node is a partial continuation. A child is a real turn pair.
    # Keep losing plans in the cache too. The solver supplies eligibility.
    nodes = {(): 0}
    for path in endpoints:
        for i in range(1,len(path)+1):
            nodes.setdefault(path[:i],len(nodes))
    size = len(nodes)
    children = [{} for _ in nodes]
    edges = [[] for _ in ops]
    terminal = np.zeros(size, bool)
    cache = DualDomainSequenceCache(32*size)
    for path, v in nodes.items():
        if path:
            u, k = nodes[path[:-1]], path[-1]
            children[u][k] = v
            edges[k].append((u,v))
        if path in endpoints:
            terminal[v] = endpoints[path] == 1260
            for i, k in enumerate(path):
                cache.insert(32*nodes[path[:i]]+k, path[i:])
    moves = [tuple(np.array(row).T) for row in edges if row]
    ids = np.arange(size)
    legal = np.ones(size, bool)
    _, d, _, win, _ = solve_pull_cpu(size, terminal, legal, legal.astype(int),
                                     ~legal, moves, [(ids,ids)])
    if not win[0]:
        raise ValueError("No winning continuation for this prefix")
    layer, _ = orbit_table(goal)
    state = product(word,ops)
    covered = used.copy()
    path, log = (), []
    queries = skipped = scanned = saved = 0
    while not terminal[nodes[path]]:
        u = nodes[path]
        permitted = bb.bitboard_from_squares(k for k,v in children[u].items()
                                             if win[v] and d[v] == d[u]-1)
        options, feats = {}, []
        for k in sorted(children[u]):
            key = 32*u+k
            plans, count = cache.query_screened(key, 1 << int(d[u]), permitted)
            queries += 1
            scanned += count
            if not count:
                skipped += 1
                saved += len(cache.buckets[key].plans)
            if not plans:
                continue
            token = plans[0][0]
            nxt = compose(state,ops[token])
            z = int(layer[nxt[1]])
            after = covered.copy()
            after[z] = True
            exits = np.array([layer[compose(nxt,op)[1]] for op in ops[:16]])
            mob = int(after[exits].sum())
            cen = len(np.unique(exits[~after[exits]]))
            kk = int(d[children[u][token]])
            # All rare layers have already been covered. A terminal closes
            # on the start. It does not earn a fresh-layer bonus.
            feats.append([mob,0,cen,kk,0,0,0])
            options[token] = (nxt,after,z)
        costs = (np.zeros(len(options)) if choose_first else
                 bb.eval_small_integer_formula(np.asarray(feats),'universal_5int'))
        best = int(np.argmin(costs))
        if scores is not None:
            for i,token in enumerate(options):
                scores.append([len(word)+len(path)+1,(token,),float(costs[i]),i==best,feats[i][:5]])
        pick = list(options)[best]
        path += (pick,)
        state, covered, z = options[pick]
        log.append([len(word)+len(path),len(options),int((costs==costs.min()).sum()),
                    float(costs[best]),[pick],[z],feats[best][:5]])
    assert covered.all() and endpoints[path] == 1260
    return word+list(path), log, {
        'nodes': size, 'winning_nodes': int(win.sum()), 'winning_leaves': int(terminal.sum()),
        'distance': int(d[0]), 'queries': queries, 'skipped': skipped, 'scanned': scanned,
        'saved_plan_scans': saved, 'decisions': len(log),
    }
