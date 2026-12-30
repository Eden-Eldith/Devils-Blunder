"""Check regeneration against the supplied 64-schedule ZIP without running its code."""
import csv
from hashlib import sha256
import io
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np

if not __debug__:
    raise SystemExit('Enable assertions')
result = Path(__file__).resolve().parent/'result'
with ZipFile(sys.argv[1]) as archive:
    def rows(name):
        return list(csv.DictReader(io.StringIO(archive.read(name).decode('ascii'))))

    with (result/'results.csv').open() as f:
        new = list(csv.DictReader(f))
    key = lambda row:(row['policy'],int(row['seed']))
    assert sorted(new,key=key)==sorted(rows('results.csv'),key=key)
    with (result/'digests.csv').open() as f:
        hashes = list(csv.DictReader(f))
    assert len(new)==len(hashes)==len({key(r) for r in hashes})==192
    assert list(map(key,new))==list(map(key,hashes))
    for record in hashes:
        mode,seed = key(record)
        base = ('' if mode=='novelty' else 'new/') + mode + str(seed)
        for ext,field in [('.bin','prefix_sha256'),('.log','scan_sha256')]:
            assert sha256(archive.read(base+ext)).hexdigest()==record[field],base+ext
    for name in ['novelty-best.txt','fit-best.txt','backup-best.txt']:
        assert archive.read(name)==(result/name).read_bytes()
    assert archive.read('certificate.txt')==archive.read('backup-best.txt')
    np.testing.assert_array_equal(np.loadtxt(result/'local.csv',skiprows=1,delimiter=','),
                                  np.loadtxt(io.BytesIO(archive.read('new/local.csv')),delimiter=','))
    np.testing.assert_allclose(np.loadtxt(result/'weights.txt'),
                               np.loadtxt(io.BytesIO(archive.read('new/weights.txt'))),atol=1e-9,rtol=0)
print('192 generated prefixes, 192 scans, results, 4,800 local decisions, weights and three winners agree.')
