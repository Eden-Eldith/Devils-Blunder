"""Audit feature effects, fixed-state comparisons and stored outcomes without rerunning joins."""
from pathlib import Path
from collections import defaultdict
import csv
import hashlib
import sys

import numpy as np
from scipy.stats import binomtest
from wolfram import MODES, program
from values import ROOT,check_adaptation
sys.path.insert(0,str(ROOT))
from independent import verify, moves, P

HERE = Path(__file__).resolve().parent
RESULT = HERE/'result'
if not __debug__:
    raise SystemExit('Enable Python assertions')


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def features():
    options = defaultdict(list)
    for r in read(ROOT/'controller/result/options.csv'):
        options[int(r['first_pair'])].append(r)
    groups = [(k,rows) for k,rows in options.items() if len(rows)>1]
    assert len(groups)==49 and len(options)==74
    weights = dict(mob=6,chk=-5,cen=-1,kk=2,box=1)
    changed = defaultdict(list)
    varies = defaultdict(list)
    for k,rows in groups:
        costs = np.array([float(r['Q'])*32 for r in rows])
        assert np.array_equal(costs,[151+sum(w*int(r[f]) for f,w in weights.items()) for r in rows])
        for f,w in weights.items():
            term = np.array([int(r[f])*w for r in rows])
            if np.ptp(term):
                varies[f].append(k)
            other = costs-term
            if not np.array_equal(costs==costs.min(),other==other.min()):
                changed[f].append(k)
        reduced = np.array([6*int(r['mob'])-int(r['cen'])+2*int(r['kk']) for r in rows])
        assert np.array_equal(costs==costs.min(),reduced==reduced.min())
    print('49 decisions with alternatives. 25 forced.')
    for f in weights:
        print(f,'varies',len(varies[f]),'removal changes minimum set',len(changed[f]))
    print('Distance changes the minimum set at pairs',changed['kk'])
    print('Selected first option',sum(int(v[0]['chosen']) for _,v in groups))
    assert not varies['chk'] and not varies['box']


def certificates():
    report = (RESULT/'wolfram.txt').read_text()
    for mode in MODES:
        stem = mode if mode=='backup-162' else mode+'-best'
        tokens = (RESULT/(stem+'.txt')).read_text().split()
        tests,used,support = verify(tokens,emit=lambda *args:None)
        h = P(53)
        for t in tokens:
            h = h*moves[t]
        digest,output = report.split('\n'+mode+'\nInput SHA-256  ')[1].splitlines()[:2]
        assert digest == hashlib.sha256(program(mode).encode()).hexdigest()
        assert hashlib.sha256(bytes(h.array_form)).hexdigest() in output
        assert f'{{{len(tokens)}, 1260, Cycles' in output
        assert f', {tests}, True, 0}}' in output
        assert f'80, True, {{{min(used.values())}, {max(used.values())}}}' in output
        print(stem,len(tokens),'turns',tests,'comparisons',support,'stickers moved by h^630')
    pairs = {r['policy']:r for r in read(RESULT/'paired.csv')}
    assert pairs['backup']['selected_word'].split()==(RESULT/'backup-162.txt').read_text().split()
    assert pairs['integer']['selected_word']==pairs['reduced']['selected_word']
    for row in pairs.values():
        if row['selected_word']:
            verify(row['selected_word'].split(),emit=lambda *args:None)


def schedules(directory):
    records = read(directory/'results.csv')
    data = {}
    for key in ('novelty','fit','backup'):
        rows = sorted((r for r in records if r['policy']==key),key=lambda r:int(r['seed']))
        assert [int(r['seed']) for r in rows]==list(range(64))
        a = np.array([float(r['shortest'] or 'inf') for r in rows])
        assert np.array_equal(np.isfinite(a),[int(r['found']) for r in rows])
        data[key] = a
        assert min(a)==len((directory/(key+'-best.txt')).read_text().split())
        print(key,'solved',np.isfinite(a).sum(),'median of successes',np.median(a[np.isfinite(a)]),
              'best',int(min(a)),'schedule',a.argmin())
    for x,y in [('fit','novelty'),('backup','novelty'),('backup','fit')]:
        u,v = data[x],data[y]
        w,l = int((u<v).sum()),int((v<u).sum())
        print(x,'vs',y,w,l,64-w-l,'sign test',round(binomtest(w,w+l).pvalue,6))
    v = np.loadtxt(directory/'local.csv',skiprows=1,delimiter=',')
    assert v.shape==(4800,11) and (v[:,10:11]<=v[:,7:10]).all()
    assert np.array_equal(v[:,0],np.repeat(np.arange(64),75))
    print('Local costs on first-eligible states',v[:,7:].mean(0))
    print('Fit vs two backups, choices changed',int((v[:,4]!=v[:,5]).sum()))


if __name__=='__main__':
    check_adaptation()
    features()
    certificates()
    schedules(RESULT)
    from targets import check
    check(RESULT/"targets.csv",verify)
