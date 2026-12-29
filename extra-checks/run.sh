#!/bin/sh
# Usage: sh run.sh /path/to/certificate.txt (Python 3, NumPy, g++)
set -eu
cert=$(realpath "$1")
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' INT TERM HUP
cd "$tmp"
python3 "$here/cubie_check.py" "$cert"
python3 "$here/tables.py" "$cert" > tables.log
grep tile tables.log
g++ -O3 -o walk "$here/walk.cpp"
for t in t0 t252R t252U t420R t420U; do ./walk "$t.bin"; done
