#!/bin/sh
set -eu
cd "$(dirname "$0")"
for file in boards bounds outer verify batch; do
    python "$file.py"
done
