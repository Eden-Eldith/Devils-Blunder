"""Compare all twelve files and undo the one core extraction in memory."""
from pathlib import Path
from zipfile import ZipFile
import sys

root = Path(__file__).resolve().parent
files = sorted((root/'blunderbust').rglob('*.py'))
if len(files)!=12:
    raise SystemExit('Expected 12 Blunderbust source files')
with ZipFile(sys.argv[1]) as z:
    for src in files:
        key = src.relative_to(root).as_posix()
        raw = src.read_bytes()
        if key == 'blunderbust/endgame.py':
            text = raw.decode()
            first = text.index('def solve_pull_cpu(')
            stop = text.index('def solve_3piece_fast_cpu(')
            body = text[text.index('    DTM_w =',first):text.index('    return DTM_w, DTM_b, W, Lo, k',first)]
            text = text[:first]+text[stop:]
            start = text.index('    DTM_w, DTM_b, W, Lo, k = solve_pull_cpu(')
            finish = text.index('    t_total =',start)
            raw = (text[:start]+body+text[finish:]).encode()
        if raw != z.read(key):
            raise SystemExit('Source mismatch in '+key)
print('All 12 files match after reversing the endgame loop extraction.')
