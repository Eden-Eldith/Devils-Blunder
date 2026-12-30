"""Emit the standalone inputs used for the short seed and the paired lower bound."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "verification"
sys.path.insert(0, str(SHARED))
from export import PARTS as ORIGINAL
PARTS = dict(ORIGINAL, minimum=("geometry bounds minimum", "minimumResult"))


def program(part):
    names, expression = PARTS[part]
    code = "".join(((HERE if n == "minimum" else SHARED) / (n+".wl")).read_text()
                   for n in names.split())
    if "seed" in names.split():
        w = (HERE / "result/certificate.txt").read_text().split()
        if len(w) != 162:
            raise ValueError("Unexpected seed length")
        first = [f+s for f in "UR" for s in ("", "'")]
        second = [f+s for f in "FBDL" for s in ("", "'")]
        digits = [str(8*first.index(a)+second.index(b)) for a,b in zip(w[::2],w[1::2])]
        line, = [s for s in code.splitlines() if s.startswith("codes = ")]
        code = code.replace(line, "codes = {"+",".join(digits)+"};").replace("7800","81")
    return code + expression


if __name__ == "__main__":
    print(program(sys.argv[1]), end="")
