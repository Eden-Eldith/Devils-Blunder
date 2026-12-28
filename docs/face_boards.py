"""Rebuild the six-board plate and standalone move explorer from the verifier."""
from pathlib import Path
from html import escape
from xml.etree import ElementTree
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np
from tensors import T, tokens, faces, ops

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
    for i,t in enumerate(tokens):
        power = {'':1, "'":-1, '2':2}[t[1:]]
        perm = ops[faces.index(t[0])]**power
        assert np.array_equal(np.argsort(T[i]),perm.array_form)
        assert (T[i] != np.arange(54)).sum() == 20
    default = tokens.index('R')
    (HERE/'face-boards.svg').write_text(plate(default)+'\n', encoding='utf-8')
    options = ''.join(f'<option value="{i}" {"selected" if i==default else ""}>{t}</option>' for i,t in enumerate(tokens))
    views = ''.join(f'<div {"" if i==default else "hidden"}>{plate(i)}</div>' for i in range(len(tokens)))
    page = """<!doctype html><html lang="en-GB"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Algebra Chess | Six face boards</title>
<style>body{max-width:1140px;background:#060f1c;color:#eaf4ff;font:18px/1.5 system-ui;margin:1rem auto;padding:0 2vw}svg{width:100%;height:auto}select,button{font:inherit;color:inherit;border:1px solid #5b7991;border-radius:8px;background:#132b42;padding:.35em .75em}button{cursor:pointer}header{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:1rem}strong{color:#52dcac}code{color:#ffda63}</style>
<header><label>Turn <select>OPTIONS</select></label><button>Next turn</button><span>′ reverses a turn. 2 makes a half-turn.</span></header>
<main>VIEWS</main>
<p><strong>“each side is just another chessboard gpt”</strong> — Research correspondence, 25 December 2026</p>
<p>Each face is a chessboard reduced to 3×3. The top row shows the solved cube. The lower row shows one move from that same position. Bright squares change occupants. Read each face straight on. The boards are arranged in transfer order for the selected move.</p>
<p>Each face uses nine consecutive addresses, read across then down, in the storage order U, R, F, D, L, B. For move <i>m</i>, destination <i>j</i> reads from <code>T[m,j]</code>. The single expression <code>state[T]</code> computes all 18 successors from a 54-entry NumPy array.</p>
<script>
const sel=document.querySelector('select'),views=[...document.querySelectorAll('main div')];
function draw(){views.forEach((v,i)=>v.hidden=i!==sel.selectedIndex)}
sel.onchange=draw;
document.querySelector('button').onclick=()=>{sel.selectedIndex=(sel.selectedIndex+1)%views.length;draw()};
draw()
</script></html>"""
    (HERE/'face-boards.html').write_text(page.replace('OPTIONS',options).replace('VIEWS',views),encoding='utf-8')
