#!/bin/sh
set -eu
cd "$(dirname "$0")"
python -m construction.tensors
python independent.py
python -m construction.first_tile
