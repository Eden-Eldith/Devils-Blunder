"""Print one of the five standalone Wolfram Language inputs for either certificate."""
import argparse
import base64
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = {
    "algebra": ("geometry groups bounds substitution",
                "{groupsResult,boundsResult,symbolicResult}"),
    "distinct": ("geometry seed distinct",
                 "{seedResult,distinctResult,Counts[member /@ diffs]}"),
    "layers": ("geometry seed layers", "{seedResult,layersResult}"),
    "partition": ("geometry seed stabilisers partition", "{seedResult,stabiliserResult,partitionResult}"),
    "stabilisers": ("geometry seed stabilisers", "{seedResult,stabiliserResult}"),
}


FRESH = HERE.parent / "algebra" / "result"
FRESH_HASH = "005885c2930bf1c08746804a644008d0d4256497a95ff97356c055675f3e7c61"


def pack(fresh=False):
    root = FRESH if fresh else HERE.parent
    raw = (root / "certificate.txt").read_bytes()
    if hashlib.sha256(raw).hexdigest() != (FRESH_HASH if fresh else "eb36952205413d39c7ec301dd0a8da8f12bd6b2239e266b1f380fe1dc62533e1"):
        raise ValueError("seed differs from the verified certificate")
    tokens = raw.decode("ascii").split()
    if len(tokens) != (8192 if fresh else 15600):
        raise ValueError("unexpected seed length")
    first = [f+s for f in "UR" for s in ("", "'")]
    second = [f+s for f in "FBDL" for s in ("", "'")]
    bits = 0
    for a, b in zip(tokens[::2], tokens[1::2]):
        bits = (bits << 5) | (8*first.index(a) + second.index(b))
    return base64.b64encode(bits.to_bytes(len(tokens)*5//16, "big")).decode("ascii")


def program(part, fresh=False):
    files, expression = PARTS[part]
    code = "".join((HERE / (n+".wl")).read_text(encoding="utf-8") for n in files.split())
    if part != "algebra":
        # Supply exactly the same list of integers as the local token reader.
        line, = [s for s in code.splitlines() if s.startswith("codes = ")]
        pairs = 4096 if fresh else 7800
        code = code.replace("Range[7800]", f"Range[{pairs}]").replace(
            "Length[codes]!=7800", f"Length[codes]!={pairs}")
        prefix = 'codes=IntegerDigits[FromDigits[Normal[BaseDecode["' + pack(fresh) + '"]],256],32,' + str(pairs) + '];'
        code = prefix + code.replace(line, "")
    return code + expression


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("part", choices=PARTS)
    parser.add_argument("--algebra-seed", action="store_true")
    args = parser.parse_args()
    print(program(args.part, args.algebra_seed), end="")
