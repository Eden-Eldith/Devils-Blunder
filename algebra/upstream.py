"""Check each copied definition against an original Blunderbust source zip."""
import ast
from pathlib import Path
import sys
from zipfile import ZipFile

NAMES = {
    'rules': ['a', 'poly', 'geom'],
    'masks': ['bitboard_from_squares', 'squares_from_bitboard',
              'compose_length_mask', 'bucket_screen'],
    'mate': ['QuantifierAlgebra', 'BooleanAlgebra', 'ProofCountAlgebra'],
}


def extract(archive):
    parts = ['"""Verbatim definitions from P. C. O’Brien’s Blunderbust 0.1.0. See LICENSE-Blunderbust."""',
             'from typing import Generic, Iterable, List, Sequence, TypeVar']
    for module, names in NAMES.items():
        src = archive.read('blunderbust/' + module + '.py').decode('utf8')
        parts.append('# ' + module + '.py')
        decls = [s for s in src.splitlines() if s.startswith(
            ('P, N, B, R, Q, K =', 'FULL_BOARD_MASK =', 'TVal ='))]
        parts.extend(decls)
        defs = {node.name: node for node in ast.parse(src).body
                if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        for name in names:
            parts.append('\n' + ast.get_source_segment(src, defs[name]) + '\n')
    return '\n'.join(parts)


if __name__ == '__main__':
    with ZipFile(sys.argv[1]) as z:
        if extract(z) != Path(__file__).with_name('blunderbust.py').read_text('utf8'):
            raise SystemExit('Blunderbust source mismatch')
    print('All ten definitions and their constants match the source archive.')
