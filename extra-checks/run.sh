#!/bin/sh
# usage: sh run.sh /path/to/certificate.txt   (needs python3, numpy, g++)
set -eu
cert=$(realpath "$1"); cd "$(dirname "$0")"
python3 cubie_check.py "$cert"
python3 tables.py "$cert" | grep tile
g++ -O3 -o walk walk.cpp
for t in t0 t252R t252U t420R t420U; do ./walk $t.bin; done
rm -f t*.bin walk
