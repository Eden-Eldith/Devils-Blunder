#!/bin/sh
# Run from any directory. Set OMP_NUM_THREADS to control peak memory.
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' INT TERM HUP
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}"
g++ -std=c++17 -O3 -fopenmp batch_walk.cpp -o "$tmp/batch_walk"
python3 batch.py ../certificate.txt "$tmp"
"$tmp/batch_walk" "$tmp" > "$tmp/walks.csv"
python3 verify_batch.py "$tmp" ../certificate.txt
cmp tiles.csv "$tmp/tiles.csv"
cmp walks.csv "$tmp/walks.csv"
echo 'Both CSV files match the recorded run.'
