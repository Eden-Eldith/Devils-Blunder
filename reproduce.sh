#!/bin/sh
# Use the 162-turn Blunderbust path by default. The original remains reproducible.
set -eu
cd "$(dirname "$0")"
case "${1:-controller}" in
    controller) exec sh controller/reproduce.sh ;;
    algebra) exec sh algebra/reproduce.sh ;;
    original) ;;
    *) echo 'Expected controller, algebra or original' >&2; exit 2 ;;
esac
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' INT TERM HUP
python - "$tmp/moves" <<'PY'
import sys
from construction.tensors import T
T[:12].tofile(sys.argv[1])
PY
g++ -O3 -std=c++17 construction/seed.cpp -o "$tmp/seed"
(cd "$tmp" && ./seed)
python - "$tmp/found.bin" <<'PY'
from pathlib import Path
import sys
from construction.tensors import tokens

candidate = [tokens[i] for i in Path(sys.argv[1]).read_bytes()]
if candidate != Path("certificate.txt").read_text().split():
    raise SystemExit("Regenerated candidate differs from the certificate")
print("regenerated candidate matches the entire seed")
PY
