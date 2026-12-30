"""Print independent checks for one schedule winner, with no implicit default."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "verification"
MODES = ("novelty","fit","backup","backup-162")


def program(mode):
    if mode not in MODES:
        raise ValueError(mode)
    name = "backup-162.txt" if mode=="backup-162" else f"{mode}-best.txt"
    w = (HERE/"result"/name).read_text().split()
    if len(w)%2:
        raise ValueError("Incomplete pair")
    inside = [f+s for f in 'UR' for s in ('',"'")]
    outside = [f+s for f in 'FBDL' for s in ('',"'")]
    codes = [8*inside.index(a)+outside.index(b) for a,b in zip(w[::2],w[1::2])]
    src = ''.join((SHARED/(k+'.wl')).read_text() for k in ('geometry','seed','distinct','layers'))
    line, = [s for s in src.splitlines() if s.startswith('codes = ')]
    src = src.replace(line,'codes = {'+','.join(map(str,codes))+'};')
    return src.replace('Length[codes]!=7800',f'Length[codes]!={len(codes)}') + (
        '{seedResult,distinctResult,layersResult,Hash[ByteArray[h-1],"SHA256","HexString"]}')


if __name__=='__main__':
    print(program(sys.argv[1]),end='')
