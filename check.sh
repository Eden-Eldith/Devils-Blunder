#!/bin/sh
set -eu
cd "$(dirname "$0")"
echo 'Integer-score certificate, 30 December'
python independent.py controller/result/certificate.txt
for stem in backup-162 fit-best novelty-best backup-best; do
    echo "Fitted study, $stem"
    python independent.py "fitted/result/$stem.txt"
done
echo '8,192-turn certificate, 30 December'
python independent.py algebra/result/certificate.txt
python -m construction.first_tile algebra/result/certificate.txt
echo 'Original certificate, 25 December'
python -m construction.tensors
python independent.py
python -m construction.first_tile
