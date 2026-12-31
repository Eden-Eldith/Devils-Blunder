"""Hold the 162-turn target and join split fixed. Recompute whole continuations."""
import csv
from collections import Counter
from pathlib import Path
import sys
import subprocess
import numpy as np
from values import fit, check_adaptation, ROOT
from model import signed_edges, Planning, objective, prefix, PAIRS, transform, inv
from run import join_input, digits, same, product, evaluate, route
from ending import finish
sys.path.insert(0,str(ROOT))
from independent import verify

if not __debug__:
    raise SystemExit('Run with assertions enabled')


def policy(name,work,table):
    def rank(options,features,visited,labels,rng):
        if name in ('fit','backup','exact'):
            # Same next eight unvisited target layers for every candidate.
            # Score a hit in transit as zero. Otherwise take the closest
            # reachable representative of that layer in the candidate frame.
            upcoming = np.flatnonzero(~visited)[:8]
            targets = [work.nodes[labels==z] for z in upcoming]
            values = table[name]
            costs = []
            for state,seen in options.values():
                frame = transform(*inv(state))
                costs.append(np.mean([0 if z in seen else values[frame[masks]].min()
                                      for z,masks in zip(upcoming,targets)]))
            costs = np.round(costs,10)
        elif name in ('first','equal'):
            costs = np.zeros(len(options))
        else:
            weights = {'blocked':[6,0,0,0,0], 'exits':[6,0,-1,0,0],
                       'reduced':[6,0,-1,2,0]}[name]
            costs = features[:,:5] @ weights
        idx = 0 if name=='first' else int(rng.choice(np.flatnonzero(costs==min(costs))))
        return costs,idx
    return rank


def join(exe,ops,plans,goal,q,w,used,capped):
    k = 67-len(w)  # keep the reverse side at 13 pairs
    data = join_input(ops,goal,q,w,used,k)
    for bits in ((25,) if capped else ((24,26,28) if k==11 else (26,27,28))):
        sub = subprocess.run([exe,str(bits),str(2**24 if capped else 0)],text=True,input=data,capture_output=True)
        if not sub.returncode:
            break
        if sub.returncode!=3 or 'table limit' not in sub.stderr:
            raise RuntimeError(f"join failed with status {sub.returncode} at {bits} bits: "
                               f"{sub.stderr.strip() or 'no diagnostics, check available memory'}")
    if sub.returncode:
        return (-1,-1,-1),{}
    counts = tuple(map(int,sub.stderr.split()))
    ends = {}
    powers = [product([0]*j,[goal]) for j in range(1,28,4)]
    for a,b,z in sorted(tuple(map(int,row.split())) for row in sub.stdout.splitlines()):
        path = digits(a,k)+digits(b,13)[::-1]+[q+z]
        h = product(w+path,ops)
        if any(same(h,g) for g in powers):
            ends[tuple(path)] = evaluate(plans,w+path)
    return counts,ends


def tokens(w):
    return ' '.join(t for k in w for t in PAIRS[k])


def experiment(exe,output,trial=12,length=55):
    check_adaptation()
    plans,ops = signed_edges()
    work = Planning(ops)
    nodes = work.nodes
    g = np.searchsorted(nodes,work.step[nodes].T)
    assert np.array_equal(nodes[g],work.step[nodes].T)
    values, _, _ = fit(nodes,g,work.d[nodes])
    tables = {}
    for key, row in [('fit',values[0]),('backup',values[2]),('exact',work.d[nodes])]:
        tables[key] = np.full(4096,np.nan)
        tables[key][nodes] = row
    goal,q = objective(trial,ops)
    memo = {}
    output.mkdir(parents=True,exist_ok=True)
    with (output/'paired.csv').open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow('policy pairs forward backward hash_matches exact_joins order1260 verified selected_word'.split())
        arms = ('integer','reduced','first','equal','blocked','exits','fit','backup','exact')
        if trial != 12:
            arms = ('integer','first','fit','backup')
        for name in arms:
            rank = None if name=='integer' else policy(name,work,tables)
            attempt = prefix(work,trial,length,goal,rank=rank)
            if trial==12 and name=='backup':
                with (output/'backup-options.csv').open('w',newline='') as trace:
                    rows = csv.writer(trace,lineterminator='\n')
                    rows.writerow(['first_pair','plan','score','chosen'])
                    for pos,path,cost,pick,_ in work.scores:
                        rows.writerow([pos,tokens(path),cost,int(pick)])
            if attempt is None:
                written = [k for a in work.trace for k in a[4]]
                writer.writerow([name,len(written),0,0,0,0,0,0,''])
                print(name,'prefix incomplete',len(written),flush=True)
                continue
            w,history,used = attempt
            if name=='integer':
                baseline = w
            if name=='reduced':
                assert w==baseline
            if tuple(w) not in memo:
                memo[tuple(w)] = join(exe,ops,plans,goal,q,w,used,trial!=12 and length==55)
            counts,ends = memo[tuple(w)]
            if counts[0]<0:
                writer.writerow([name,len(w),'limit','','','','','',''])
                print(name,'resource limit',flush=True)
                continue
            n = Counter(ends.values())[1260]
            selected = ''
            valid = 0
            if n:
                # All arms take the same first eligible finish. Also check every
                # order-1260 alternative before counting complete certificates.
                play = finish(ops,goal,w,used,ends,choose_first=True)[0]
                selected = tokens(play)
                assert len(play)==81
                for path,order in ends.items():
                    if order!=1260:
                        continue
                    route(ops,w+list(path),goal)
                    verify(tokens(w+list(path)).split(),emit=lambda *args:None)
                    valid += 1
            writer.writerow([name,len(w),*counts,len(ends),n,valid,selected])
            f.flush()
            print(name,counts,len(ends),valid,flush=True)


if __name__=='__main__':
    run = Path(sys.argv[2])
    if len(sys.argv)==3:
        experiment(sys.argv[1],run)
    else:
        for trial in range(int(sys.argv[3]),int(sys.argv[4])):
            print('Trial',trial,flush=True)
            experiment(sys.argv[1],run/str(trial),trial,int(sys.argv[5]))
