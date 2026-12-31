"""Release regressions. Run from a source checkout or an extracted archive."""
import ast
import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

import fitz

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'extra-checks'
WORD = ROOT/'controller/result/certificate.txt'
VERIFY = DATA/'verify_batch.py'
PY = sys.executable


def records():
    with (DATA/'records.csv').open() as f:
        return list(csv.DictReader(f))


class Release(unittest.TestCase):
    def test_paper(self):
        author = "Phillip Charles O'Brien"
        orcid = "0009-0007-3961-1182"
        with fitz.open(ROOT/'paper/main.pdf') as doc:
            self.assertEqual(doc.metadata['author'], author)
            self.assertIn(orcid, doc[0].get_text())
            self.assertIn('CC BY 4.0', doc[0].get_text())
            text = [p.get_text() for p in doc]
            self.assertNotIn('??', ''.join(text))
            links = [link for page in doc for link in page.get_links()]
            urls = {x['uri'] for x in links if x['kind']==fitz.LINK_URI}
            self.assertIn('https://orcid.org/'+orcid, urls)
            self.assertIn('https://doi.org/10.5281/zenodo.25642532', urls)
            for link in links:
                if link['kind'] != fitz.LINK_URI:
                    self.assertTrue(0 <= link.get('page',-1) < len(doc), link)
            for _, title, page in doc.get_toc():
                self.assertTrue(1 <= page <= len(doc), title)
        # Read the actual glyphs in the typeset word and in the six cycle rows.
        page, = [s for s in text if '1–9' in s and '73–81' in s]
        table = ''.join(page.split('1–9')[-1].split()).replace('′', "'")
        self.assertEqual(re.findall("[URFDLB]'?",table),WORD.read_text().split())
        page, = [s for s in text if 'Disjoint cycles on sticker addresses' in s]
        rows = re.findall(r'^([URFDLB])\n((?:\([\d ]+\) *){5})',page,re.M)
        self.assertEqual(''.join(f for f,_ in rows),'URFDLB')
        printed = [[list(map(int,c.split())) for c in re.findall(r'\((.*?)\)',line)]
                   for _,line in rows]
        tree = ast.parse((ROOT/'independent.py').read_text())
        cycles, = [ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
                   and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='CYCLES']
        self.assertEqual(printed,cycles)

    def test_relative_links(self):
        for doc in ROOT.rglob('*.md'):
            for link in re.findall(r'\]\(([^)\s]+)\)',doc.read_text()):
                url = urlsplit(link)
                if url.scheme or url.netloc:
                    continue
                p = (doc.parent/unquote(url.path)).resolve() if url.path else doc
                self.assertTrue(p.exists(), (doc,link))
                if url.fragment and p.suffix=='.md':
                    titles = re.findall(r'^#+ (.*)$',p.read_text(),re.M)
                    anchors = {re.sub(r'[^\w -]', '', t.lower()).replace(' ','-') for t in titles}
                    self.assertIn(unquote(url.fragment), anchors, (doc,link))

    def test_records_and_explorer(self):
        rows = records()
        self.assertEqual(len(rows),7)
        self.assertEqual(len({r['tokens_sha256'] for r in rows}),7)
        html = (ROOT/'docs/face-boards.html').read_text()
        data = json.loads(re.search(r'const \{faces,.*?\} = (.*);',html)[1])
        self.assertEqual(len(data['tokens']),18)
        for m, pull in enumerate(data['pulls']):
            self.assertEqual(sorted(pull),list(range(54)))
            # Each individual input bit must arrive at exactly its expected destination.
            for i in range(54):
                result = 0
                for shift, mask in data['plans'][m]:
                    value = (1<<i) & int(mask)
                    result |= value<<shift if shift>=0 else value>>-shift
                self.assertEqual(result,1<<pull.index(i))
        for row in rows:
            seed = ROOT/row['seed']
            folder = ROOT/row['folder']
            subprocess.run([PY,VERIFY,folder,seed],check=True,capture_output=True)
            mode = {'controller':'short','algebra':'fresh','extra-checks':'original'}.get(
                row['folder'].split('/')[0])
            obj = data[mode] if mode else data['extra'][seed.stem]
            self.assertEqual([data['tokens'][i] for i in obj['seed']],seed.read_text().split())
            with (folder/'tiles.csv').open() as source:
                for r in csv.DictReader(source):
                    for i in r['seed_tiles_zero_based'].split():
                        self.assertEqual(obj['cases'][int(i)],int(r['case']))
        self.assertEqual([i for i,l in enumerate(data['short']['layers']) if l==0],[0,80])

    def test_changed_connector_and_tables(self):
        # This legal change leaves every protected U/R turn untouched.
        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp)/'changed.txt'
            tokens = WORD.read_text().split()
            self.assertEqual(tokens[1],'B')
            tokens[1] = 'L'
            changed.write_text(' '.join(tokens))
            r = subprocess.run([PY,VERIFY,WORD.parent,changed],capture_output=True)
            self.assertNotEqual(r.returncode,0)
            self.assertIn(b'No saved walks',r.stderr)
            for name in ['tiles.csv','walks.csv','replay.log']:
                (Path(tmp)/name).write_bytes((WORD.parent/name).read_bytes())
            f = Path(tmp)/'walks.csv'
            f.write_text(f.read_text().replace('PASS','FAIL',1))
            r = subprocess.run([PY,VERIFY,tmp,WORD],capture_output=True)
            self.assertNotEqual(r.returncode,0)

    def test_assertions_required(self):
        for script in [ROOT/'independent.py', DATA/'cubie_check.py', VERIFY,
                       ROOT/'initial-bounds/verify.py', ROOT/'fitted/study.py']:
            r = subprocess.run([PY,'-O',script],capture_output=True)
            self.assertNotEqual(r.returncode,0,script)
            self.assertIn(b'assert',r.stderr.lower(),script)

    def test_partitioned_join(self):
        # A small suffix of the printed certificate has a known real join.
        # Exercise the same compiled code with one pass and with four.
        import numpy as np
        sys.path.insert(0,str(ROOT/'controller'))
        from model import signed_edges, PAIRS, objective
        from run import join_input, route
        _, ops = signed_edges()
        goal, q = objective(12,ops)
        tokens = WORD.read_text().split()
        path = [PAIRS.index(x) for x in zip(tokens[::2],tokens[1::2])]
        _, layers = route(ops,path,goal)
        used = np.zeros(80,dtype=bool)
        used[layers[:71]]=True
        data = join_input(ops,goal,q,path[:70],used,5)
        with tempfile.TemporaryDirectory() as tmp:
            outputs = []
            for resident in (18,16):
                exe = Path(tmp)/'join'
                subprocess.run(['g++','-std=c++17','-msse4.1','-fopenmp','-O2',
                                f'-DRESIDENT_BITS={resident}',ROOT/'controller/join.cpp',
                                '-o',exe],check=True)
                for cap in (0,17):
                    r = subprocess.run([exe,'18',str(cap)],input=data,capture_output=True,
                                       text=True,timeout=30,check=True)
                    outputs.append((r.stderr,sorted(r.stdout.splitlines())))
            self.assertTrue(outputs[0][1])
            self.assertEqual(outputs[:2],outputs[2:])

    def test_bad_native_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp/'moves').write_bytes(bytes(54*12))
            (tmp/'perms.bin').write_bytes(bytes(32*48))
            for src, args in [('controller/join.cpp',[]), ('construction/seed.cpp',[]),
                              ('initial-bounds/find.cpp',[]), ('fitted/scan.cpp',['bad']),
                              ('extra-checks/walk.cpp',['moves']),
                              ('extra-checks/batch_walk.cpp',['.', '4294967297'])]:
                exe = tmp/'test'
                subprocess.run(['g++','-std=c++17','-fopenmp','-msse4.1',ROOT/src,'-o',exe],
                               check=True)
                r = subprocess.run([exe,*args],cwd=tmp,input=b'24 12\n0 4 12\n',
                                   timeout=5,capture_output=True)
                self.assertEqual(r.returncode,2,src)


if __name__=='__main__':
    unittest.main(verbosity=2)
