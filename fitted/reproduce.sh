#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}"
export OPENBLAS_NUM_THREADS=1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
if [ "${1:-verify}" = verify ]; then
    python fitted/evidence.py
    python fitted/controls.py > "$tmp/controls.log"
    cmp "$tmp/controls.log" fitted/result/controls.log
    cat "$tmp/controls.log"
    for name in backup-162 fit-best novelty-best backup-best; do
        base=fitted/result/$name
        python independent.py "$base.txt" > "$tmp/sticker.log"
        cmp "$tmp/sticker.log" "$base/sticker.log"
        python extra-checks/verify_batch.py "$base" "$base.txt"
    done
    exit 0
fi
# No previous result, weight, seed, log or archive goes into the search directory.
mkdir -p "$tmp/controller/blunderbust/applications" "$tmp/fitted" "$tmp/algebra"
cp independent.py "$tmp/"
cp controller/blunderbust/*.py "$tmp/controller/blunderbust/"
cp controller/blunderbust/applications/*.py "$tmp/controller/blunderbust/applications/"
cp controller/model.py controller/run.py controller/ending.py controller/join.cpp "$tmp/controller/"
cp algebra/boards.py "$tmp/algebra/"
cp fitted/study.py fitted/paired.py fitted/targets.py fitted/values.py fitted/scan.cpp "$tmp/fitted/"
case "$1" in
    study)
        (cd "$tmp"
         g++ -std=c++17 -O3 -fopenmp -march=native fitted/scan.cpp -o scan
         python -E -B fitted/study.py ./scan run)
        for f in digests.csv results.csv local.csv weights.txt fit-best.txt backup-best.txt novelty-best.txt; do
            cmp "$tmp/run/$f" "fitted/result/$f"
        done ;;
    paired|targets)
        (cd "$tmp"
         g++ -std=c++17 -O3 -msse4.1 -fopenmp controller/join.cpp -o join
         if [ "$1" = paired ]; then
             python -E -B fitted/paired.py ./join run
         else
             python -E -B fitted/paired.py ./join cap 96 112 55
             python -E -B fitted/paired.py ./join full 96 112 56
             python -E -B fitted/targets.py cap full targets.csv
         fi)
        if [ "$1" = paired ]; then
            cmp "$tmp/run/paired.csv" fitted/result/paired.csv
            cmp "$tmp/run/backup-options.csv" fitted/result/backup-options.csv
            python - "$tmp/run/paired.csv" <<'PY'
import csv,sys
from pathlib import Path
with open(sys.argv[1]) as f:
    row, = (r for r in csv.DictReader(f) if r['policy']=='backup')
if row['selected_word'].split()!=Path('fitted/result/backup-162.txt').read_text().split():
    raise SystemExit('Wrong selected word')
PY
        else
            cmp "$tmp/targets.csv" fitted/result/targets.csv
        fi ;;
    *) echo 'Expected verify, study, paired or targets' >&2; exit 2 ;;
esac
echo "Matched the recorded $1 results from source."
