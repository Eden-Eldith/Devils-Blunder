#!/bin/sh
# Copy the discovery code alone. No seed, table, result file or verifier is an input.
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' INT TERM HUP
unset PYTHONPATH
cp algebra/blunderbust.py algebra/boards.py algebra/targets.py algebra/discover.py "$tmp/"
(cd "$tmp" && python -B discover.py fresh)
for f in certificate.txt record.json; do cmp "$tmp/fresh/$f" "algebra/result/$f"; done
echo 'Isolated discovery matches the certificate and record byte for byte.'
python independent.py "$tmp/fresh/certificate.txt" > "$tmp/sticker.log"
cmp "$tmp/sticker.log" algebra/result/sticker.log
cat "$tmp/sticker.log"
python -m construction.first_tile "$tmp/fresh/certificate.txt"
python extra-checks/verify_batch.py algebra/result "$tmp/fresh/certificate.txt"
python verification/compare.py --algebra-seed
mkdir "$tmp/test"
cp "$tmp"/*.py algebra/test_method.py "$tmp/test/"
(cd "$tmp/test" && python -B test_method.py) > "$tmp/controls.log"
python algebra/crosscheck.py >> "$tmp/controls.log"
cat "$tmp/controls.log"
cmp "$tmp/controls.log" algebra/result/controls.log
