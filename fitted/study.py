"""The 64-schedule fitted experiment, using the repository's bitboards and pull loop."""
import csv
import hashlib
from pathlib import Path
import subprocess
import sys
import numpy as np

from values import fit, check_adaptation, ROOT
from model import signed_edges, PAIRS, BITS, Turns, bb, solve_pull_cpu, DualDomainSequenceCache

if not __debug__:
    raise SystemExit("Enable assertions")

# Preserve the uploaded study's pair numbering and address order.
ORDER = [4*b+a for a in range(4) for b in (0,1,4,5,6,7,2,3)]
MODES = ('novelty','fit','backup')
EVEN = np.flatnonzero(BITS.sum(1)%2==0)


def tables():
    # The BGF operators store source addresses. Invert once for forward action.
    plans,_ = signed_edges()
    forward = np.argsort(plans[ORDER],axis=1)
    e = [1,3,5,7,21,23,28,30,32,34,48,50]
    fixed = [op[0] for op in Turns().plans[::3]]

    def incident(x):
        return tuple(bb.a(mask,x) for mask in fixed)

    other = []
    for x in e:
        y, = [y for y in range(54) if y!=x and incident(x)==incident(y)]
        other.append(y)
    positions = e+other+[i for i in range(54) if i%9 in (0,2,6,8)]
    lookup = np.argsort(positions+list(range(4,54,9)))
    perms = lookup[forward[:,positions]]
    rows = np.arange(12)+12*BITS[EVEN]
    graph = index(perms[:,rows])
    assert np.all(np.sort(graph)==np.arange(2048))
    return perms,graph


def index(stickers):
    words = ((1<<(stickers%12))*(stickers>=12)).sum(-1)
    return np.searchsorted(EVEN,words)


def prepare(directory):
    check_adaptation()
    perms,graph = tables()
    src = np.arange(2048)
    yes = np.ones(len(src),bool)
    d = solve_pull_cpu(len(src),src==0,yes,yes.astype(int),~yes,
                       [(src,v) for v in graph],[(src,src)])[1]
    assert np.bincount(d).tolist()==[1,8,149,1108,772,10]
    q, weights, r2 = fit(EVEN,graph,d)
    np.savetxt(directory/'weights.txt',weights,fmt='%.10f')
    db = DualDomainSequenceCache(2048)
    allowed = [sum(1<<u for u in range(32) if i<0 or u%8!=(i%8^1))
               for i in list(range(32))+[-1]]
    for t in np.argsort(d)[1:]:
        for m in np.flatnonzero(d[graph[:,t]]==d[t]-1):
            s = graph[m,t]
            if s==0:
                db.insert(int(t),(int(m),))
                continue
            tails,_ = db.query_screened(int(s),1<<int(d[s]),allowed[m])
            for tail in tails:
                db.insert(int(t),(int(m),)+tail)
    buckets = {k:[p for i in np.flatnonzero(d==k)
                  for p in db.query_screened(int(i),1<<k,2**32-1)[0]] for k in range(1,6)}
    assert [len(buckets[k]) for k in range(1,6)]==[16,448,10736,101224,27024]
    buckets[6] = [a+b for a in buckets[5] for b in buckets[1] if a[-1]%8^1!=b[0]%8]
    assert len(buckets[6])==324288
    for k in range(3,7):
        np.array(buckets[k],np.uint8).tofile(directory/f'p{k}')
    perms.astype(np.uint8).tofile(directory/'perms.bin')
    print('R2',r2,'RMSE from round 0 to diameter',np.sqrt(np.mean((q-d)**2,axis=1)))
    return d,db,allowed,graph,perms,q


def generate(table,mode,seed,local_rows):
    d,db,allowed,graph,perms,q = table
    schedule = np.random.default_rng(seed).permutation(2048)
    seen = {0}
    hist = []
    relative = np.arange(2048)
    last = -1
    for si,goal in enumerate(schedule):
        if goal in seen or d[relative[goal]]!=4:
            continue
        plans,_ = db.query_screened(int(relative[goal]),1<<4,allowed[last])
        if not plans:
            continue
        v = np.array(plans,int)
        inv = np.argsort(relative)
        perm = np.broadcast_to(np.arange(24),(len(v),24))
        path = []
        for m in v.T:
            perm = perms[m[:,None],perm]
            path.append(inv[index(np.argsort(perm,axis=1)[:,:12])])
        path = np.array(path).T
        assert (path[:,-1]==goal).all()
        legal = ~(np.isin(path,list(seen)).any(1) |
                  (np.diff(np.sort(path,axis=1),axis=1)==0).any(1))
        if not legal.any():
            continue
        future = [x for x in schedule[si+1:si+64] if x not in seen][:8]
        assert len(future)==8
        ids = np.broadcast_to(relative[future],(len(v),8))
        for m in v.T:
            ids = graph[m[:,None],ids]
        covered = (path[:,:,None]==future).any(1)

        def cost(values):
            return np.where(covered,0,values[ids]).mean(1).round(10)

        def best(values):
            return int(np.argmin(np.where(legal,cost(values),np.inf)))

        if mode=='novelty':
            # Only the first admissible plan is played. Alternatives are
            # measured at that same position for the local comparison.
            pick = int(np.flatnonzero(legal)[0])
            choices = [pick,best(q[0]),best(q[2]),best(d)]
            local_rows.append([seed,len(hist),int(legal.sum()),*choices,*cost(d)[choices]])
        else:
            pick = best(q[2 if mode=='backup' else 0])
        for m,u in zip(v[pick],path[pick]):
            hist.append(int(m))
            seen.add(int(u))
            relative = graph[m,relative]
            last = m
        assert relative[goal]==0
        if len(hist)>=300:
            break
    assert len(hist)==300 and len(seen)==301
    return bytes(hist)


def decode(ids):
    return ' '.join(t for m in ids for t in PAIRS[ORDER[m]])


def check(directory,mode,seed,word,log):
    from independent import TileCollision, verify
    header,*lines = log.decode().splitlines()
    _,tested,_,orders = header.split()
    prev = 0
    for line in lines:
        n,*tail = map(int,line.split()[1:])
        assert n+len(tail)>=prev
        prev = n+len(tail)
        raw = decode(list(word[:n])+tail)
        try:
            verify(raw.split(),emit=lambda *args:None)
        except TileCollision:
            continue
        return [mode,seed,int(tested),int(orders),len(lines),1,2*prev],raw
    return [mode,seed,int(tested),int(orders),len(lines),0,''],None


def study(directory,exe):
    sys.path.insert(0,str(ROOT))
    directory.mkdir(parents=True,exist_ok=True)
    table = prepare(directory)
    local_rows,rows,digests = [],[],[]
    best = {}
    for seed in range(64):
        for mode in MODES:
            name = mode+str(seed)
            word = generate(table,mode,seed,local_rows)
            (directory/(name+'.bin')).write_bytes(word)
            log = subprocess.check_output([str(exe),name],cwd=directory)
            digests.append([mode,seed,hashlib.sha256(word).hexdigest(),hashlib.sha256(log).hexdigest()])
            row,raw = check(directory,mode,seed,word,log)
            rows.append(row)
            if raw and (mode not in best or row[-1]<best[mode]):
                best[mode] = row[-1]
                (directory/(mode+'-best.txt')).write_bytes((raw+'\n').encode('ascii'))
        print(seed,[r[-1] for r in rows[-3:]],flush=True)
    for name,fields,body in [
        ('results','policy seed tested order1260 layer_pass found shortest',rows),
        ('digests','policy seed prefix_sha256 scan_sha256',digests),
        ('local','seed offset options first fit backup exact first_cost fit_cost backup_cost exact_cost',local_rows)]:
        with (directory/(name+'.csv')).open('w',newline='') as f:
            writer = csv.writer(f,lineterminator='\n')
            writer.writerow(fields.split())
            writer.writerows(body)


if __name__=='__main__':
    study(Path(sys.argv[2]),Path(sys.argv[1]).resolve())
