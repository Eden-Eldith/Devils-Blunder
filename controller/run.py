"""Select a route with Blunderbust, then join edge-compatible continuations."""
import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from math import lcm
from pathlib import Path

import numpy as np
from ending import finish
from model import (signed_edges, Planning, objective, prefix, PAIRS, orbit_table,
                   product, compose, inv, transform, ID)

if not __debug__:
    raise SystemExit('Enable assertions')



def join_input(ops, goal, q, path, used, k):
    layer, groups=orbit_table(goal)
    free=np.flatnonzero(~used).tolist()
    labels={v:1<<j for j,v in enumerate(free)}
    def emit(op):
        return ' '.join(map(str,[op[1],*op[0]]))
    base=ops[:16]+[inv(x) for x in ops[:16]]+[product(path,ops)]
    base.extend(compose(goal,inv(ops[q+j])) for j in range(4))
    assert all(p[6]==6 and m&64==0 for p,m in base)
    data = [f'{len(free)} {k}'] + [emit(z) for z in base]
    turns = [product([0]*(4*i),[goal]) for i in range(7)]
    assert not any(m for p,m in turns)
    actions=np.stack([transform(*op) for op in turns])
    rows=actions.argmin(0)
    for i in range(4096):
        j=rows[i]
        data.append(str(labels.get(layer[i],0))+' '+emit((turns[j][0],actions[j,i])))
    return '\n'.join(data)+'\n'

def digits(w,k):
    return [(w>>(4*j))&15 for j in reversed(range(k))]

def order(p):
    x = np.arange(54)
    n = 0
    seen=set()
    d=1
    for a in x:
        if a in seen:continue
        v = a
        n = 0
        while v not in seen:
            seen.add(v)
            n+=1
            v=p[v]
        d=lcm(d,n)
    return d

def evaluate(plans, w):
    p=np.arange(54)
    for token in w:
        p=p[plans[token]]
    return order(p)


def same(a, b):
    return a[1] == b[1] and np.array_equal(a[0], b[0])


def route(ops, w, goal):
    h = product(w, ops)
    j, = [j for j in range(1,28,4) if same(h, product([0]*j, [goal]))]
    layer, _ = orbit_table(h)
    s = (ID, 0)
    seen = []
    for token in w:
        seen.append(int(layer[s[1]]))
        s = compose(s, ops[token])
    assert sorted(seen[:80]) == list(range(80)) and seen[80] == seen[0]
    return j, seen


def solve(exe, out, bits=26):
    trial, free, k = 12, 24, 12
    plans, ops = signed_edges()
    work = Planning(ops)
    goal, q = objective(trial, ops)
    word, history, used = prefix(work, trial, 79-free, goal)
    # No word or layer sequence is supplied. All endpoint data come from
    # the target generator and the prefix selected by the live controller.
    buf = join_input(ops, goal, q, word, used, k)
    sub = subprocess.run([exe,str(bits)], input=buf, text=True, capture_output=True)
    if sub.returncode:
        raise RuntimeError(f"join failed with status {sub.returncode} at {bits} bits: "
                               f"{sub.stderr.strip() or 'no diagnostics, check available memory'}")
    forwards, backwards, matches = map(int, sub.stderr.split())
    orders = Counter()
    endpoints = {}
    for a,b,z in sorted(tuple(map(int,line.split())) for line in sub.stdout.splitlines()):
        w = word + digits(a,k) + digits(b,free+1-k)[::-1] + [q+z]
        # A 63-bit key only proposes matches. Test the exact edge product.
        if not any(same(product(w,ops), product([0]*j,[goal])) for j in range(1,28,4)):
            continue
        d = evaluate(plans, w)
        orders[d] += 1
        endpoints[tuple(w[len(word):])] = d
    w, closing, endstats = finish(ops, goal, word, used, endpoints, scores=work.scores)
    j, seen = route(ops, w, goal)
    # Control only, after the word is fixed. Use first eligible instead of Q.
    first = finish(ops, goal, word, used, endpoints, choose_first=True)[0]
    endstats['first_eligible_control'] = ' '.join(PAIRS[first[len(word)]])
    endstats['selected_first_pair'] = ' '.join(PAIRS[w[len(word)]])
    control_raw = ' '.join(' '.join(PAIRS[i]) for i in first)+'\n'
    endstats['first_eligible_sha256'] = hashlib.sha256(control_raw.encode()).hexdigest()
    history += closing
    assert len(w) == 81
    out.mkdir(parents=True, exist_ok=True)
    raw = ' '.join(' '.join(PAIRS[i]) for i in w)+'\n'
    (out/'certificate.txt').write_bytes(raw.encode('ascii'))
    with (out/'decisions.csv').open('w', newline='') as f:
        rows = csv.writer(f, lineterminator='\n')
        rows.writerow('through_pair options minima Q turns layer_ids mob chk cen kk box'.split())
        for i,n,t,c,path,ls,feats in history:
            rows.writerow([i,n,t,c,' '.join(' '.join(PAIRS[a]) for a in path),
                           ' '.join(map(str,ls)), *feats])
    with (out/'options.csv').open('w',newline='') as f:
        rows = csv.writer(f,lineterminator='\n')
        rows.writerow('first_pair turns Q chosen mob chk cen kk box'.split())
        for i,path,cost,selected,feats in work.scores:
            rows.writerow([i,' '.join(' '.join(PAIRS[a]) for a in path),cost,int(selected),*feats])
    report = {
        'trial': trial, 'seed_turns': 2*len(w), 'prefix_turns': 2*len(word),
        'distance_histogram': np.bincount(work.d[work.nodes]).tolist(),
        'cached_plans': sum(len(z.plans) for z in work.cache.buckets),
        'prefix_cache': dict(work.stats), 'closing': endstats, 'decisions': len(history),
        'scored': sum(a[1] for a in history),
        'unique_minimum': sum(a[2]==1 for a in history),
        'reduced_choices': sum(a[2]<a[1] for a in history),
        'forward_paths': forwards, 'backward_paths': backwards,
        'hash_matches': matches, 'exact_join_orders': dict(orders),
        'edge_target_exponent': j, 'root_layers': seen,
        'final_turns': ' '.join(PAIRS[w[-1]]),
    }
    (out/'record.json').write_text(json.dumps(report, sort_keys=True, indent=2)+'\n')
    print({k:v for k,v in report.items() if k!='root_layers'})


if __name__ == '__main__':
    solve(sys.argv[1],Path(sys.argv[2]))
