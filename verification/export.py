"""Print one of the five standalone Wolfram Language inputs used on 29 Dec."""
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


def pack():
    raw = (HERE.parent / "certificate.txt").read_bytes()
    if hashlib.sha256(raw).hexdigest() != "eb36952205413d39c7ec301dd0a8da8f12bd6b2239e266b1f380fe1dc62533e1":
        raise ValueError("seed differs from the verified certificate")
    tokens = raw.decode("ascii").split()
    if len(tokens) != 15600:
        raise ValueError("expected 7,800 pairs")
    first = [f+s for f in "UR" for s in ("", "'")]
    second = [f+s for f in "FBDL" for s in ("", "'")]
    bits = 0
    for a, b in zip(tokens[::2], tokens[1::2]):
        bits = (bits << 5) | (8*first.index(a) + second.index(b))
    return base64.b64encode(bits.to_bytes(4875, "big")).decode("ascii")


def program(part):
    files, expression = PARTS[part]
    code = "".join((HERE / (n+".wl")).read_text(encoding="utf-8") for n in files.split())
    if part != "algebra":
        # Supply exactly the same list of integers as the local token reader.
        line, = [s for s in code.splitlines() if s.startswith("codes = ")]
        prefix = 'codes=IntegerDigits[FromDigits[Normal[BaseDecode["' + pack() + '"]],256],32,7800];'
        code = prefix + code.replace(line, "")
    return code + expression


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("part", choices=PARTS)
    print(program(parser.parse_args().part), end="")
