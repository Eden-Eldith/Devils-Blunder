#!/bin/sh
# Run from any directory. Set OMP_NUM_THREADS to control peak memory.
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' INT TERM HUP
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}"
g++ -std=c++17 -O3 -fopenmp batch_walk.cpp -o "$tmp/batch_walk"
case "${1:-original}" in
    original) cert=../certificate.txt; reference=. ;;
    controller) cert=../controller/result/certificate.txt; reference=../controller/result ;;
    algebra) cert=../algebra/result/certificate.txt; reference=../algebra/result ;;
    backup-162|fit-best|novelty-best|backup-best)
        cert=../fitted/result/$1.txt; reference=../fitted/result/$1 ;;
    *) echo 'Expected original, controller, algebra or a fitted result stem' >&2; exit 2 ;;
esac
python3 batch.py "$cert" "$tmp"
"$tmp/batch_walk" "$tmp" "$(( $(wc -l < "$tmp/tiles.csv") - 1 ))" > "$tmp/walks.csv"
python3 verify_batch.py "$tmp" "$cert"
cmp "$reference/tiles.csv" "$tmp/tiles.csv"
cmp "$reference/walks.csv" "$tmp/walks.csv"
echo 'Both CSV files match the recorded run.'
