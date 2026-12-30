"""Check the complete partition and reconcile the five scalar reference walks."""
import csv
import re
import sys
from pathlib import Path

if not __debug__:
    raise SystemExit("Assertions must be enabled")

folder = Path(sys.argv[1])
with (folder/'tiles.csv').open() as f:
    groups = list(csv.DictReader(f))
with (folder/'walks.csv').open() as f:
    walks = list(csv.DictReader(f))
assert len(groups) == len(walks)
turns = ['U', "U'", 'R', "R'"]
seed = Path(sys.argv[2]).read_text().split()
assert len(seed)>=162 and len(seed)%2==0
size = len(seed) // 2
assert groups
by_tile = {}
visits = weighted = 0
for k, (g, r) in enumerate(zip(groups, walks)):
    assert int(r['case']) == int(g['case']) == k and r['status'] == 'PASS'
    d = int(g['order'])
    assert d == int(r['order']) and d in (1, 3, 5)
    assert int(r['token']) == turns.index(g['turn'])
    n = int(r['walked'])
    assert n == int(r['vertices']) == 73483200 // d
    assert int(r['cycles']) == int(r['switches']) + 1
    ids = list(map(int, g['seed_tiles_zero_based'].split()))
    assert len(ids) == int(g['count']) > 0
    for i in ids:
        assert 0 <= i < size and i not in by_tile and seed[2*i] == g['turn']
        by_tile[i] = r
    visits += n
    weighted += n * len(ids)
assert set(by_tile) == set(range(size))

here = Path(__file__).resolve().parent
root = here.parent
reference = [(root/'certificate.txt',here), (root/'algebra/result/certificate.txt',root/'algebra/result'),
             (root/'controller/result/certificate.txt',root/'controller/result')]
location = root/'fitted/result'
reference.extend((path,location/path.stem) for path in location.glob('*.txt') if path.stem in
                 ('backup-162','fit-best','novelty-best','backup-best'))
recorded = next((d for path,d in reference if path.is_file() and path.read_text().split()==seed),folder)
counts = {here:226, root/'algebra/result':161, root/'controller/result':22,
          location/'backup-162':36, location/'fit-best':57,
          location/'novelty-best':48, location/'backup-best':55}
if recorded in counts:
    assert len(walks) == counts[recorded]
if folder.resolve()!=recorded.resolve() and (recorded/'tiles.csv').exists():
    assert (folder/'tiles.csv').read_bytes()==(recorded/'tiles.csv').read_bytes()
    assert (folder/'walks.csv').read_bytes()==(recorded/'walks.csv').read_bytes()
log = ((folder if (folder/'replay.log').is_file() else recorded) / 'replay.log').read_text()
files = dict(re.findall(r'^(\S+\.bin) tile (\d+) ', log, re.M))
refs = re.findall(r'^(\S+\.bin) +vertices (\d+) cycles (\d+) switches (\d+) '
                  r'\| walked (\d+), repeats no, all visited yes, product exactly identity yes$',
                  log, re.M)
assert len(refs) == len(files) == 5 and {row[0] for row in refs} == set(files)
for name, *counts in refs:
    r = by_tile[int(files[name])]
    assert counts == [r[key] for key in ('vertices','cycles','switches','walked')]
print(f'{len(walks)} cases passed, {len(by_tile)} seed tiles covered, {len(refs)} scalar matches')
print(f'{visits} vertices walked, {weighted} vertices represented by tile multiplicity')
