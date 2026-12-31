"""Reconstruct the 20 archived Wolfram outputs with Python. No kernel required."""
from collections import Counter
from hashlib import sha256
from itertools import product
from math import lcm
from pathlib import Path
import re
import sys

if not __debug__:
    raise SystemExit("Enable assertions")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
from independent import (A, D, E, G, Group, K, L, P, R, U, act, closure, moves,
                         ops, spectrum, states, verify)
from controller.limit import types, layer_periods
from sympy import expand, symbols


def wl(value):
    """The recorded outputs use only lists, integers, Booleans and a few literal forms."""
    if isinstance(value,(tuple,list)):
        return '{'+','.join(map(wl,value))+'}'
    return str(value)


def compare(path, expected):
    # Treat the saved text as data. Never evaluate it.
    result = dict(re.findall(r'^([\w-]+)\nInput SHA-256  [0-9a-f]{64}\nOut\[1\]= (.+)$',
                             path.read_text(),re.M))
    assert set(result)==set(expected),path
    for key,value in expected.items():
        if ''.join(result[key].split())!=wl(value):
            raise ValueError(f"Archived result disagrees with the calculation: {path} {key}")
    print(path.relative_to(ROOT),len(expected),'outputs matched')


def local_identities():
    a,b,c,d,k,n,m = symbols('a b c d k n m')
    def join(x,y):
        assert x[2]==y[0]
        return x[0],expand(x[1]+y[1]),y[2]
    def reverse(x):
        return x[2],-x[1],x[0]
    ab,bc,cd,da = [(i,t,(i+1)%4) for i,t in enumerate((a,b,c,d))]
    delta = a+c-reverse(da)[1]-reverse(bc)[1]
    before = [1,0,3,2]
    before[0],before[2] = before[2],before[0]
    return [
        join(join(ab,bc),cd)==join(ab,join(bc,cd)),
        expand((a+c)+(b+d)-(a+b)-(d+c))==expand(-a-b+a+b)==0,
        join(join(ab,bc),join(cd,da))==(0,delta,0),
        P(before).cyclic_form==[[0,3,2,1]],
        expand(delta.subs(d,1260*k-a-b-c)-1260*k)==0,
        expand((-b-a).subs(b,1260*k-a)+1260*k)==0 and
        expand((b-a).subs(b,1260*k+a)-1260*k)==0,
        min(2-cut-request for cut,request in product((0,1),repeat=2))>=0,
        expand((n-1)+(m-1)+2-(n+m))==0,
        min((G.order()+j-1)//j for j in range(1,1261))==34326986725785600,
        [j for j in range(-1259,1260) if j%1260==0]==[0],
    ]


def group_data():
    orders = [Group(U**a*R**b,t**2).order()
              for a,b,t in product((1,-1),(1,-1),(U,R))]
    p,q = U*R,R**2
    witnesses = {~p*~q*p*q}
    for _ in range(4):
        witnesses |= {~x*w*x for x in (p,q) for w in witnesses}
    commute = all(a*b==b*a for a,b in [(U,D),(R,L)])
    groups = [G.order(),A.order(),K.order(),orders,Group(list(witnesses)).order(),
              [len((t**2).support()) for t in ops],commute]
    bounds = [max(lcm(a,b) for i,a in spectrum(8,3) for j,b in spectrum(12,2)
                  if i==j==parity) for parity in (0,1)]
    return [groups,[bounds,G.order(),G.order()//max(bounds)],local_identities()]


def paired_minimum():
    eligible = {(c, (tuple(sorted((k for k,_ in b),reverse=True)),e))
                for c,_ in types(8,3) for e,b in types(12,2) if lcm(c,e)==1260}
    periods = {tuple(sorted(layer_periods(b).items())) for e,b in types(12,2)
               if any(lcm(c,e)==1260 for c,_ in types(8,3))}
    orbit_counts, = periods
    small = sum(length*n for length,n in orbit_counts if 4%length==0)
    return [sorted(eligible),all(moves[f](30)==30 for f in 'URFB'),small,
            2*(sum(n for _,n in orbit_counts)+1)]


def digest(data):
    return '"'+sha256(bytes(data)).hexdigest()+'"'


def seed_data(path):
    word = path.read_text().split()
    tests,used,_ = verify(word,emit=lambda *args:None)
    h = P(53)
    roots = []
    for a,b in zip(word[::2],word[1::2]):
        roots.append(h)
        h = h*moves[a]*moves[b]
    fixed = [i for i in range(54) if U(i)==R(i)==i and i%9!=4]
    labels = list(range(54))
    for cycle in h.cyclic_form:
        for i in cycle:
            labels[i] = min(cycle)
    bins = Counter(tuple(labels[y[i]] for i in fixed) for y in ((~x).array_form for x in roots))
    pairs = sum(n*(n-1)//2 for n in bins.values())
    half = [[i+1 for i in cycle] for cycle in (h**630).cyclic_form]
    seed = [len(word),h.order(),'Cycles['+wl(half)+']',len(fixed),
            len(bins),max(bins.values()),pairs]
    distinct = [pairs,tests,True,0]  # verify() checks the fixed addresses and exact membership.
    remaining = set(states)
    sizes = Counter()
    while remaining:
        orbit = closure(next(iter(remaining)),[h.array_form])
        sizes[len(orbit)]+=1
        remaining.difference_update(orbit)
    invariant = all(set(act(g.array_form,E))==set(E) for g in (U,R,D,L))
    layers = [invariant,len(states),sum(sizes.values()),sorted(sizes.items()),
              len(used),sum(used.values())==len(roots),[min(used.values()),max(used.values())]]
    return seed,distinct,layers,h,roots,word


def partition(h,roots,word):
    # Recover each exact stabiliser from sticker permutations, without a CSV.
    powers = [(j,h**j) for j in range(1,1261) if 1260%j==0]
    fixed = [i for i in range(54) if U(i)==R(i)==i and i%9!=4]
    tile_orders,case_orders = Counter(),Counter()
    cases,assignment = {},[]
    for i,x in enumerate(roots):
        xi = ~x
        signature = [xi(a) for a in fixed]
        for j,y in powers:
            if any(y(a)!=a for a in signature):
                continue
            s = xi*y*x
            if K.contains(s):
                break
        else:
            raise AssertionError(i)
        order = 1260//j
        key = s,word[2*i]
        tile_orders[order]+=1
        if key not in cases:
            cases[key] = len(cases)
            case_orders[order]+=1
        assignment.append(cases[key])
    def visits(counts):
        return sum(K.order()//d*n for d,n in counts.items())
    return [sorted(tile_orders.items()),sorted(case_orders.items()),visits(case_orders),
            visits(tile_orders)], [len(assignment)==len(roots),digest(assignment),digest(h.array_form)]


if __name__=='__main__':
    common = group_data()
    for folder in [ROOT,ROOT/'algebra/result',ROOT/'controller/result']:
        seed,distinct,layers,h,roots,word = seed_data(folder/'certificate.txt')
        stab,mapping = partition(h,roots,word)
        data = dict(algebra=common,distinct=[seed,distinct,f'<|False->{distinct[1]}|>'],
                    layers=[seed,layers],stabilisers=[seed,stab],partition=[seed,stab,mapping])
        if folder==ROOT/'controller/result':
            data['minimum'] = paired_minimum()
        compare(HERE/'results.txt' if folder==ROOT else folder/'wolfram.txt',data)
    data = {}
    folder = ROOT/'fitted/result'
    for name in ('backup-162','fit','novelty','backup'):
        stem = name if name=='backup-162' else name+'-best'
        seed,distinct,layers,h,_,_ = seed_data(folder/(stem+'.txt'))
        data[name] = [seed,distinct,layers,digest(h.array_form)]
    compare(folder/'wolfram.txt',data)
