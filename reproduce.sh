#!/bin/sh
set -eu
cd "$(dirname "$0")"
python -c 'from tensors import T; T[:12].tofile("moves")'
g++ -O3 -std=c++17 seed.cpp -o seed
./seed
python - <<'PY'
from tensors import *
b=np.fromfile('found.bin',np.uint8)
assert [tokens[i] for i in b]==Path('certificate.txt').read_text().split()
print('regenerated candidate matches the entire seed')
PY
