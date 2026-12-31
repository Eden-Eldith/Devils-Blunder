"""Rebuild the five README/guide figures from the certificate and batch records."""
if not __debug__:
    raise SystemExit("Run with assertions enabled")

import csv
import runpy
import subprocess
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EXTRA = ROOT / 'extra-checks'
ink, teal, rust, pale = '#142e45', '#00796f', '#b44921', '#dce7ed'


def start(title, subtitle, height=330):
    global svg
    svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg',
                     viewBox=f'0 0 960 {height}', role='img')
    ET.SubElement(svg, 'title').text = title
    ET.SubElement(svg, 'desc').text = subtitle
    rect(0, 0, 960, height, '#f8fbfc')
    label(32, 43, title, 27, bold=True)
    label(32, 74, subtitle, 18)


def rect(x, y, width, height, colour):
    ET.SubElement(svg, 'rect', x=str(x), y=str(y), width=str(width),
                  height=str(height), fill=colour)


def label(x, y, value, size=18, colour=ink, anchor='start', bold=False):
    ET.SubElement(svg, 'text', x=str(x), y=str(y), fill=colour, **{
        'font-family': 'DejaVu Sans, sans-serif', 'font-size': str(size),
        'text-anchor': anchor, 'font-weight': 'bold' if bold else 'normal'
    }).text = str(value)


def save(name):
    ET.indent(svg)
    path = HERE / (name + '.svg')
    ET.ElementTree(svg).write(path, encoding='utf-8')
    ET.parse(path)


def diagrams():
    start('From the certificate to a repeating block',
          'The seed reaches every layer. Each substitution keeps the same cube product.', 255)
    for i, (title, value, note) in enumerate([
            ('01   SEED', '15,600 turns', '7,800 pairs'),
            ('02   COVERAGE', '80 layers', 'Order 1,260'),
            ('03   EXPAND', 'Fill each tile', 'Keep the product'),
            ('04   CONNECT', 'One cycle', 'N turns per block')]):
        x = 32 + 228*i
        colour = teal if i < 2 else rust
        rect(x, 108, 210, 4, colour)
        label(x, 141, title, 16, colour, bold=True)
        label(x, 177, value, 22, bold=True)
        label(x, 211, note)
    save('construction')
    start('A single face-square switch',
          'Follow the arrows. The two outside paths stay fixed while the selected edges change.', 365)
    for x, after in [(145, False), (615, True)]:
        for a, b, bend in [(0, 120, -53), (120, 0, 70)]:
            y = 130+a
            ET.SubElement(svg, 'path', d=f'M{x} {y} c0 {bend} 190 {bend} 190 0',
                          stroke=ink, fill='none', **{'stroke-width':'3'})
            label(x+95, y+int(.75*bend)+7, '◀' if a == 0 else '▶', 20, ink, 'middle')
        for dx, dy, arrow in ([(0,60,'▼'),(190,60,'▲')] if after else
                              [(95,0,'▶'),(95,120,'◀')]):
            colour = rust if after else teal
            rect(x+dx-(3 if after else 95),130+dy-(60 if after else 3),
                 6 if after else 190,120 if after else 6,colour)
            label(x+dx,138+dy,arrow,23,colour,'middle')
        for j, (dx,dy) in enumerate([(0,0),(190,0),(190,120),(0,120)]):
            rect(x+dx-5,125+dy,10,10,ink)
            label(x+dx+(-22 if dx==0 else 22),137+dy,'ABCD'[j],18,ink,'middle')
        label(x+95,346,'One cycle' if after else 'Two cycles',21,ink,'middle',True)
    save('switch')


def charts():
    subprocess.run([sys.executable, EXTRA/'verify_batch.py', EXTRA, ROOT/'certificate.txt'], check=True)
    with (EXTRA/'tiles.csv').open() as f:
        groups = list(csv.DictReader(f))
    with (EXTRA/'walks.csv').open() as f:
        walks = list(csv.DictReader(f))
    start('How often does each symmetry order occur?',
          'Each column has its own scale. Bar length shows the share of that column’s total.', 320)
    for j, (title, values) in enumerate([
            ('Seed tiles', [int(g['count']) for g in groups]),
            ('Distinct inputs', [1]*len(groups)),
            ('Vertices walked', [int(w['walked']) for w in walks])]):
        x = 142 + 268*j
        label(x, 117, title, 18, bold=True)
        for i, d in enumerate((1,3,5)):
            n = sum(v for v,g in zip(values,groups) if int(g['order']) == d)
            y = 154+60*i
            if not j:
                label(32, y, f'Order {d}')
            label(x, y, f'{n:,}')
            rect(x,y+10,235,10,pale)
            rect(x,y+10,235*n/sum(values),10,teal)
    save('orders')
    counts = Counter(ROOT.joinpath('certificate.txt').read_text().split()[1::2])
    start('Which turns link consecutive seed tiles?',
          'The second move of each pair is a connector. A prime marks an inverse turn.', 310)
    for i, (turn, n) in enumerate(sorted(counts.items())):
        x = 48+i*111
        h = 120*n/max(counts.values())
        rect(x,250-h,76,h,rust if "'" in turn else teal)
        label(x+38,240-h,n,18,ink,'middle')
        label(x+38,281,turn,19,ink,'middle',True)
    save('connectors')
    data = runpy.run_path(str(ROOT/'independent.py'))
    _, used, _ = data['verify']((ROOT/'certificate.txt').read_text().split(), reference=True)
    sizes = sorted(used.values(), reverse=True)
    assert len(sizes)==80 and sum(sizes)==7800
    start('All 80 layers contain a starting tile',
          'Seed tiles per layer, ranked from largest to smallest. Each bar represents one layer.', 350)
    for n in range(0,161,40):
        y = 295-n*1.15
        label(68,y+6,n,16,ink,'end')
        rect(80,y,850,1,pale)
    for i,n in enumerate(sizes):
        rect(82+i*10.6,295-n*1.15,8,n*1.15,teal)
    label(80,329,f'Most   {sizes[0]}',18,ink,'start',True)
    label(930,329,f'Fewest   {sizes[-1]}',18,ink,'end',True)
    save('layers')


if __name__ == '__main__':
    diagrams()
    charts()
