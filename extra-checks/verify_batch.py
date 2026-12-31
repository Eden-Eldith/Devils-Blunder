"""Check the complete partition and reconcile the five scalar reference walks."""
import csv
import hashlib
import re
import sys
from pathlib import Path

if not __debug__:
    raise SystemExit("Assertions must be enabled")

if len(sys.argv) != 3:
    raise SystemExit("Usage: python extra-checks/verify_batch.py result-folder seed.txt")

here = Path(__file__).resolve().parent
folder = Path(sys.argv[1])
seed = Path(sys.argv[2]).read_text(encoding="ascii").split()

def digest(text):
    return hashlib.sha256(text.encode("ascii")).hexdigest()

# Pin the complete word, including the connector in every pair. Matching just
# the protected turns would let a changed seed inherit another word's walks.
with (here/'records.csv').open() as f:
    records = list(csv.DictReader(f))
key = digest(' '.join(seed))
match = [row for row in records if row['tokens_sha256'] == key]
if len(match) != 1:
    raise SystemExit("No saved walks for this complete seed. Check new words with independent.py.")
record, = match
recorded = here.parent / record['folder']
assert (here.parent/record['seed']).read_text().split() == seed
assert len(seed) == 2*int(record['pairs'])
logfile = folder/'replay.log'
if not logfile.is_file():
    logfile = recorded/'replay.log'
log = logfile.read_text(encoding="ascii")
with (folder/'tiles.csv').open() as f:
    groups = list(csv.DictReader(f))
with (folder/'walks.csv').open() as f:
    walks = list(csv.DictReader(f))
assert len(groups) == len(walks) == int(record['cases'])
turns = ['U', "U'", 'R', "R'"]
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
    assert 0 < int(r['cycles']) == int(r['switches']) + 1 <= n
    ids = list(map(int, g['seed_tiles_zero_based'].split()))
    assert len(ids) == int(g['count']) > 0
    for i in ids:
        assert 0 <= i < size and i not in by_tile and seed[2*i] == g['turn']
        by_tile[i] = r
    visits += n
    weighted += n * len(ids)
assert set(by_tile) == set(range(size))

files = dict(re.findall(r'^(\S+\.bin) tile (\d+) ', log, re.M))
refs = re.findall(r'^(\S+\.bin) +vertices (\d+) cycles (\d+) switches (\d+) '
                  r'\| walked (\d+), repeats no, all visited yes, product exactly identity yes$',
                  log, re.M)
assert len(refs) == len(files) == 5 and {row[0] for row in refs} == set(files)
for name, *counts in refs:
    r = by_tile[int(files[name])]
    assert counts == [r[key] for key in ('vertices','cycles','switches','walked')]
for name, data in (('tiles', (folder/'tiles.csv').read_text()),
                   ('walks', (folder/'walks.csv').read_text()), ('replay', log)):
    if digest(data) != record[name+'_sha256']:
        raise SystemExit(f"Changed {name} data for {record['seed']}")
print(f'{len(walks)} cases passed, {len(by_tile)} seed tiles covered, {len(refs)} scalar matches')
print(f'{visits} vertices walked, {weighted} vertices represented by tile multiplicity')
