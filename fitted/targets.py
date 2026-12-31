"""Combine two pre-specified grids without filling in missing jobs."""
if not __debug__:
    raise SystemExit("Run with assertions enabled")

from pathlib import Path
import csv
import sys
from collections import Counter

ARMS = ('integer','first','fit','backup')
COLS = 'policy pairs forward backward hash_matches exact_joins order1260 verified selected_word'.split()

def collect(sources, out):
    with out.open('w',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['trial','prefix_limit','forward_cap','backward_cap']+COLS)
        for length,src in zip((55,56),sources,strict=True):
            for trial in range(96,112):
                with (src/str(trial)/'paired.csv').open() as stream:
                    head,*rows = csv.reader(stream)
                if head!=COLS or [r[0] for r in rows]!=list(ARMS):
                    raise ValueError(f'Missing or malformed run {trial} length {length}')
                for row in rows:
                    w.writerow([trial,length,*([2**24,2**25] if length==55 else ['','']),*row])


def check(path,verify):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    assert [(int(r['prefix_limit']),int(r['trial']),r['policy']) for r in rows]==[
        (n,t,p) for n in (55,56) for t in range(96,112) for p in ARMS]
    for n in (55,56):
        for p in ARMS:
            arm = [r for r in rows if int(r['prefix_limit'])==n and r['policy']==p]
            count = Counter()
            for r in arm:
                if r['forward']=='limit':
                    raise ValueError('Resource limit. Do not count this trial as unsuccessful.')
                f,b = int(r['forward']),int(r['backward'])
                assert 0<=int(r['verified'])<=int(r['order1260'])<=int(r['exact_joins'])<=int(r['hash_matches'])
                pairs = int(r['pairs'])
                assert f>=0 and b>=0 and 0<=pairs<=n
                assert int(r['hash_matches'])<=f*b
                if pairs<n:
                    assert f==b==0
                if n==55:
                    assert f<=int(r['forward_cap'])==2**24 and b<=int(r['backward_cap'])==2**25
                else:
                    assert r['forward_cap']==r['backward_cap']==''
                count.update(forward=f,backward=b,verified=int(r['verified']),
                             incomplete=int(r['pairs'])<n,solved=bool(r['selected_word']))
                assert bool(r['selected_word'])==(int(r['verified'])>0)
                if r['selected_word']:
                    word = r['selected_word'].split()
                    assert len(word)==162
                    verify(word,emit=lambda *args:None)
            print(n,p,dict(count))


if __name__=='__main__':
    collect(list(map(Path,sys.argv[1:3])),Path(sys.argv[3]))
