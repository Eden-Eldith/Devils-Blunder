#!/bin/sh
set -eu
cd "$(dirname "$0")"
echo 'Blunderbust certificate, 30 December'
python independent.py algebra/result/certificate.txt
python -m construction.first_tile algebra/result/certificate.txt
echo 'Original certificate, 25 December'
python -m construction.tensors
python independent.py
python -m construction.first_tile
