"""Compare evaluator inputs, tile map and seed product to recorded results."""
import ast
import csv
import hashlib
import re
import subprocess
import sys
from export import HERE, PARTS, program, FRESH

root = HERE.parent
if sys.argv[1:] not in ([], ["--algebra-seed"], ["--controller"]):
    raise SystemExit("Usage: python verification/compare.py [--algebra-seed | --controller]")
fresh = bool(sys.argv[1:])
short = "--controller" in sys.argv
if short:
    FRESH = root / "controller/result"
    sys.path.insert(0, str(root / "controller"))
    from wolfram import PARTS, program as short_program
report = ((FRESH / "wolfram.txt") if fresh else (HERE / "results.txt")).read_text(encoding="utf-8")


def check(name, raw, expected):
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected:
        raise ValueError(f"{name} differs: {actual}")
    print(name, actual)


for section in PARTS:
    sha = re.search(rf"\n{section}\nInput SHA-256  ([0-9a-f]{{64}})", report)
    check(section, (short_program(section) if short else program(section, fresh)).encode("utf-8"), sha[1])
mapping = [None]*(81 if short else 4096 if fresh else 7800)
with ((FRESH if fresh else root / "extra-checks") / "tiles.csv").open(encoding="ascii") as f:
    for row in csv.DictReader(f):
        for item in row["seed_tiles_zero_based"].split():
            i = int(item)
            if not 0 <= i < len(mapping) or mapping[i] is not None:
                raise ValueError(f"invalid or repeated index {i}")
            mapping[i] = int(row["case"])
case_hash, product_hash = re.findall(r'"([a-f0-9]{64})"', report)
check("case per seed tile", bytes(mapping), case_hash)
out = subprocess.check_output([sys.executable, "-m", "construction.tensors"] + ([str(FRESH / "certificate.txt")] if fresh else []), cwd=root, text=True)
prefix = "final forward permutation "
line, = (s for s in out.splitlines() if s.startswith(prefix))
check("seed product", bytes(ast.literal_eval(line[len(prefix):])), product_hash)
