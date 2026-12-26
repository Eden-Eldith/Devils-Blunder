#!/bin/sh
set -eu
cd "$(dirname "$0")"
python tensors.py
python independent.py
python first_tile.py
