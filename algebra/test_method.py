"""Behavioural tests. Run inside the isolated directory without either certificate."""
from unittest.mock import patch
import numpy as np
import blunderbust as bb
from boards import Turns
import discover as runner
from discover import prefixes, endings, terminal_set, pull


def reject(call, pattern):
    try:
        call()
    except ValueError as exc:
        if pattern in str(exc):
            return
        raise
    raise AssertionError('method bypassed ' + pattern)


def test():
    for function in ('geom', 'poly', 'bitboard_from_squares', 'squares_from_bitboard'):
        value = [] if function == 'squares_from_bitboard' else (1 if function == 'poly' else 0)
        with patch.object(bb, function, return_value=value):
            reject(runner.discover, 'strip')
    print('No turn compiler without rook roots and square masks.')
    t = Turns()
    prefix, roots, state = prefixes(t)
    levels, edges = endings(t, prefix, state)
    wins, _ = terminal_set(t, roots, levels, edges)
    path, _, _ = pull(edges, wins)
    without = wins.copy()
    without[path[-1]] = False
    alternate, _, _ = pull(edges, without)
    if alternate[-1] == path[-1] or not without[alternate[-1]]:
        raise AssertionError('no genuine alternate ending')
    reject(lambda: pull(edges, np.zeros_like(wins)), 'no winning')

    def from_prefixes():
        # Reuse the expensive tensors. Exercise the real top-level selector,
        # including its witness extraction and certificate serialisation.
        with patch.object(runner, 'prefixes', return_value=(prefix, roots, state)), \
             patch.object(runner, 'endings', return_value=(levels, edges)), \
             patch.object(runner, 'terminal_set', return_value=(wins, [0] * 4)):
            return runner.discover()

    original, report = from_prefixes()
    if report['chosen_path'] != path:
        raise AssertionError('discovery bypassed pull')
    for api, function in ((bb.BooleanAlgebra, 'combine_attacker'),
                          (bb, 'compose_length_mask'), (bb, 'bucket_screen')):
        with patch.object(api, function, return_value=0):
            reject(from_prefixes, 'no winning')
    with patch.object(bb.ProofCountAlgebra, 'combine_attacker', return_value=1):
        modified, report = from_prefixes()
        unweighted = report['chosen_path']
        if unweighted == path or original == modified:
            raise AssertionError('counts had no effect')
    print('No witness without terminal wins, Boolean pull, length masks or bucket selection.')
    print('Chosen, chosen leaf excluded, equal branch weights:', path, alternate, unweighted)


if __name__ == '__main__':
    test()
