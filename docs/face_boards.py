"""Rebuild the six-board plate and standalone move explorer from the square masks."""
if not __debug__:
    raise SystemExit("Run with assertions enabled")

from pathlib import Path
from html import escape
from xml.etree import ElementTree
import sys
import csv
import json

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np
sys.path.insert(0, str(HERE.parent / "algebra"))
from boards import MOVES, FACES as faces, Turns, identity, coefficients

tokens = [f + s for f in faces for s in ('', "'")] + [f + '2' for f in faces]
engine = Turns()
ids = [MOVES.index(t) for t in tokens]
T = coefficients(engine.successors(identity()[None, :], ids)[:, 0])

COLOURS = dict(U='#eaf4ff', R='#ff827e', F='#52dcac',
               D='#ffda63', L='#ffab58', B='#77b4ff')
NAMES = dict(U='UP', R='RIGHT', F='FRONT', D='DOWN', L='LEFT', B='BACK')
INK, LIGHT, SOFT = '#0b182c', '#f5f7fc', '#b8cbe1'


def plate(m):
    """Display one solved-to-successor pair. Sticker labels are original addresses."""
    token, pull = tokens[m], T[m]
    face = token[0]
    push = np.argsort(pull)
    # Arrange the four neighbouring faces in transfer order, then axis and opposite.
    moved = np.flatnonzero(pull != np.arange(54))
    axis = faces.index(face)
    strips = {int(i)//9: int(push[i])//9 for i in moved if i//9 != axis}
    order = [faces.index('F') if faces.index('F') in strips else min(strips)]
    for _ in range(3):
        order.append(strips[order[-1]])
    if len(set(order)) < 4:  # Two independent swaps for a half-turn.
        other = min(set(strips)-set(order))
        order = order[:2]+[other, strips[other]]
    order += [axis, next(i for i in range(6) if i not in strips and i != axis)]
    assert sorted(order) == list(range(6))
    origin = {f: 48+196*i for i, f in enumerate(order)}
    def colour(f):
        return COLOURS[faces[f]]
    direction = {'':'clockwise',"'":'anticlockwise','2':'half-turn'}[token[1:]]
    title = f'{token}   /   {NAMES[face].title()} face, {direction}'
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 868" width="1240" height="868" role="img">',
           f'<title>{title}</title>',
           '<desc>Six reduced chessboards before and after a turn. Numbers track original sticker addresses. Four arrows connect the transferred strips.</desc>',
           '<rect width="1240" height="868" rx="22" fill="#0b182c"/>']
    def label(x,y,s,size=18,c=LIGHT,b=500,anchor='start'):
        out.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, sans-serif" font-size="{size}" font-weight="{b}" text-anchor="{anchor}" fill="{c}">{escape(str(s))}</text>')
    label(48,46,'ALGEBRA CHESS     /     DEVIL’S BLUNDER',17,'#52dcac',700)
    label(1192,46,title,18,SOFT,700,'end')
    label(46,100,'Six faces, six 3×3 chessboards',42,LIGHT,700)
    label(48,138,'Each number follows one sticker. The arrows show where the four strips go.',22,SOFT)
    for f in order:
        x = origin[f]
        label(x,191,faces[f]+'   '+NAMES[faces[f]],19,colour(f),700)
        for y0, state in [(209,range(54)),(506,pull)]:
            for k in range(9):
                i = 9*f+k
                a = int(state[i])
                x1,y1 = x+56*(k%3),y0+56*(k//3)
                active = i in moved
                out.append(f'<rect x="{x1}" y="{y1}" width="52" height="52" rx="8" fill="{colour(a//9)}" fill-opacity="{1 if active else .20}"/>')
                label(x1+26,y1+34,f'{a:02}',22,INK if active else LIGHT,700 if active else 500,'middle')
    for f,g in strips.items():
        x = origin[f]+82
        z = origin[g]+82
        # Gap at crossings keeps each coloured route legible.
        path=f'M{x},383 C{x},432 {z},442 {z},483'
        for col,w in [(INK,14),(colour(f),6)]:
            out.append(f'<path d="{path}" fill="none" stroke="{col}" stroke-width="{w}"/>')
        out.append(f'<path d="M{z-10},478 h20 l-10,18 Z" fill="{colour(f)}"/>')
    for f,s,n in [(axis,'ROTATE','8 stickers'),(order[-1],'FIXED','0 stickers')]:
        label(origin[f]+82,434,s,18,colour(f),700,'middle')
        label(origin[f]+82,460,n,17,SOFT,500,'middle')
    out.append('<path d="M48 705 H1192" stroke="#41536b"/>')
    src = next(int(i) for i in moved if i//9 == order[0])
    dest = int(push[src])
    assert pull[dest] == src
    label(48,749,'ONE STICKER',16,colour(order[0]),700)
    label(48,796,f'{faces[src//9]} {src:02}  →  {faces[dest//9]} {dest:02}',30,LIGHT,700)
    label(48,833,f'after[{dest}] = before[{src}]',19,SOFT)
    label(445,749,'ONE TURN',16,'#52dcac',700)
    label(445,796,'12 + 8 = 20',30,LIGHT,700)
    label(445,833,'34 addresses stay fixed',19,SOFT)
    label(840,749,'ALL LEGAL TURNS',16,'#52dcac',700)
    label(840,796,'18 × 54',30,LIGHT,700)
    label(840,833,'18 possible next states',19,SOFT)
    out.append('</svg>')
    svg=''.join(out)
    ElementTree.fromstring(svg)
    return svg


if __name__ == '__main__':
    from construction.cube import ops
    for i,t in enumerate(tokens):
        power = {'':1, "'":-1, '2':2}[t[1:]]
        perm = ops[faces.index(t[0])]**power
        assert np.array_equal(np.argsort(T[i]),perm.array_form)
        assert (T[i] != np.arange(54)).sum() == 20
    default = tokens.index('R')
    (HERE/'face-boards.svg').write_text(plate(default)+'\n', encoding='utf-8')
    # Index k is the state before seed turn k. The final state is the seed product.
    def dataset(file, table_path, size, ncases):
        word = file.read_text(encoding='ascii').split()
        seed = [tokens.index(t) for t in word]
        cases = [None] * size
        if len(seed) != 2 * len(cases):
            raise ValueError('Expected two moves for each seed tile')
        with table_path.open(encoding='ascii') as table:
            for row in csv.DictReader(table):
                for index in map(int, row['seed_tiles_zero_based'].split()):
                    if not 0 <= index < len(cases) or cases[index] is not None or word[2*index] != row['turn']:
                        raise ValueError(f'Invalid tile assignment for pair {index}')
                    cases[index] = int(row['case'])
        if set(cases) != set(range(ncases)):
            raise ValueError('Incomplete walk case map')
        return dict(seed=seed, cases=cases)

    result = HERE.parent / 'algebra/result'
    run = HERE.parent / 'controller/result'
    short = dataset(run/'certificate.txt', run/'tiles.csv', 81, 22)
    short['layers'] = json.loads((run/'record.json').read_text())['root_layers']
    short['trace'] = []
    with (run/'decisions.csv').open() as trace:
        for i, row in enumerate(csv.DictReader(trace),1):
            step = [i, row['turns'], row['options'], row['minima'], row['Q']]
            start = 2*len(short['trace'])
            moves = [tokens.index(t) for t in row['turns'].split()]
            if (not moves or len(moves)%2 or moves!=short['seed'][start:start+len(moves)]
                    or int(row['through_pair'])*2!=start+len(moves)):
                raise ValueError('Integer trace does not match the selected seed')
            short['trace'].extend([step]*(len(moves)//2))
    if len(short['trace']) != 81:
        raise ValueError('Bad trace length')
    fitted = HERE.parent/'fitted/result'
    extra = {stem:dataset(fitted/(stem+'.txt'),fitted/stem/'tiles.csv',size,n)
             for stem,size,n in [('backup-162',81,36),('fit-best',198,57),
                                 ('novelty-best',199,48),('backup-best',219,55)]}
    backup = extra['backup-162']
    backup['trace'] = []
    groups = {}
    with (fitted/'backup-options.csv').open() as f:
        for row in csv.DictReader(f):
            groups.setdefault(int(row['first_pair']),[]).append(row)
    for i,(k,options) in enumerate(groups.items(),1):
        row, = [r for r in options if int(r['chosen'])]
        plan = row['plan'].split()
        best = min(float(r['score']) for r in options)
        ties = sum(float(r['score'])==best for r in options)
        start = len(backup['trace'])
        if (start+1!=k or float(row['score'])!=best or
                [tokens.index(t) for t in plan]!=backup['seed'][2*start:2*start+len(plan)]):
            raise ValueError('Fitted trace does not match seed or minimum')
        decision = [i,row['plan'],len(options),ties,round(best,6)]
        backup['trace'].extend([decision]*(len(plan)//2))
    if len(backup['trace'])!=55 or len(groups)!=47:
        raise ValueError('Incomplete fitted trace')
    data = dict(extra=extra,short=short, faces=faces, names={f: name.title() for f, name in NAMES.items()},
                colours=COLOURS, tokens=tokens, pulls=T.tolist(),
                plans=[[[d, str(m)] for d, m in engine.plans[i].items()] for i in ids],
                fresh=dataset(result/'certificate.txt', result/'tiles.csv', 4096, 161),
                original=dataset(HERE.parent/'certificate.txt', HERE.parent/'extra-checks/tiles.csv', 7800, 226))
    template = (HERE / 'explorer.html.in').read_text(encoding='utf-8')
    page = template.replace('__BOARD_DATA__', json.dumps(data, separators=(',', ':')))
    (HERE / 'face-boards.html').write_text(page, encoding='utf-8')
