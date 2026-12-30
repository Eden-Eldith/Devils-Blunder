#!/bin/sh
# Build a fresh source-only tree. No seed or recorded outputs enter it.
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' INT TERM HUP
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$tmp/controller/blunderbust/applications" "$tmp/algebra"
cp controller/blunderbust/*.py "$tmp/controller/blunderbust/"
cp controller/blunderbust/applications/*.py "$tmp/controller/blunderbust/applications/"
cp controller/model.py controller/run.py controller/ending.py controller/join.cpp "$tmp/controller/"
cp algebra/boards.py "$tmp/algebra/"
python controller/limit.py
(
    cd "$tmp/controller"
    g++ -O3 -std=c++17 -msse4.1 -fopenmp join.cpp -o join
    python -E -B run.py ./join ../generated
)
for f in certificate.txt decisions.csv options.csv record.json; do
    cmp "$tmp/generated/$f" "controller/result/$f"
done
python controller/controls.py "$tmp/generated" > "$tmp/controls.log"
cmp "$tmp/controls.log" controller/result/controls.log
cat "$tmp/controls.log"
python independent.py "$tmp/generated/certificate.txt" > "$tmp/sticker.log"
cmp "$tmp/sticker.log" controller/result/sticker.log
cat "$tmp/sticker.log"
python extra-checks/verify_batch.py controller/result "$tmp/generated/certificate.txt"
python verification/compare.py --controller
echo 'Seed, decision trace, options, controls and recorded checks agree.'
