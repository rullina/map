"""Exercise parallel claims and the public status feed against a disposable local origin."""
import concurrent.futures
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import cell
import assemble
from check_border_profile import Bounds


class Live(unittest.TestCase):
    def test_checked_in_cell_evidence(self):
        ids = cell.catalog()
        for path in (cell.ROOT / 'cells').glob('Q*/status.json'):
            q = path.parent.name
            with self.subTest(cell=q):
                self.assertIn(q, ids)
                cell.validate(q, json.loads(path.read_text(encoding='utf-8')))

    def test_ten_workers_and_duplicate(self):
        with tempfile.TemporaryDirectory() as parent:
            def git(root,*args):
                subprocess.run(['git', *args],cwd=root,check=True,capture_output=True)
            base=Path(parent)
            origin=base/'origin.git'
            git(base,'init','--bare','-b','main',str(origin))
            def checkout(name):
                folder=base/name
                git(base,'clone',str(origin),name)
                git(folder,'config','user.name','Integration test')
                git(folder,'config','user.email','test@example.invalid')
                return folder
            main=checkout('main')
            for path in ('map/progress.json','map/cells.csv','tools/cell.py'):
                (main/path).parent.mkdir(exist_ok=True)
                shutil.copyfile(cell.ROOT/path,main/path)
            git(main,'add','.')
            git(main,'commit','-m','start')
            git(main,'push','origin','main')
            def cli(root,*args):
                return subprocess.run([sys.executable,'tools/cell.py',*args],cwd=root,capture_output=True,text=True)
            def worker(i):
                root=checkout('w'+str(i))
                q='Q%02d'%(i if i<12 else 2)
                result=cli(root,'claim',q)
                if result.returncode:return False
                self.assertEqual(cli(root,'report',q,'model','Current '+q).returncode,0)
                return True
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
                self.assertEqual(sum(pool.map(worker,range(2,13))),10)
            git(main,'fetch','origin')
            state=json.loads(cli(main,'snapshot').stdout)
            self.assertEqual(len(state['records']),10)
            for q,r in state['records'].items():
                self.assertEqual(r['message'],'Current '+q)
                self.assertTrue(r['branch'])
                self.assertEqual(r['sectors'],[])
            self.assertEqual(state['accepted']['Q01'],list(range(5)))

    def test_assembly_denies_a_bad_edge_or_exit(self):
        south = ['S','Q02','93323493','',-1220,-206,0,0,35,35,193,4.5,'unknown']
        north = ['N','Q01','93323493','',-1220,-206,0,0,35,35,13,4.5,'unknown']
        a = dict(bounds=Bounds(-1369,-506,-1069,-206), seams=[south],
                 curves={'S':[(0,35),(300,35)]})
        b = dict(bounds=Bounds(-1369,-206,-1069,94), seams=[north],
                 curves={'N':[(0,35),(150,35),(300,35)]})
        assemble.check_pair('Q01',a,'Q02',b)
        b['curves']['N'][1]=(150,35.003)
        with self.assertRaisesRegex(ValueError,'height discrepancy'):
            assemble.check_pair('Q01',a,'Q02',b)
        b['curves']['N'][1]=(150,35)
        north[11]=3
        with self.assertRaisesRegex(ValueError,'unmatched exit'):
            assemble.check_pair('Q01',a,'Q02',b)

    def test_status_validation(self):
        record=dict(cell='Q02',phase='verify',message='Test',sectors=[],evidence='')
        for field,bad in [('cell','Q03'),('phase','done'),('sectors',['B2']),
                          ('sectors',['A0']),('evidence','docs/Q01/REVIEW.md'),
                          ('evidence','../notes'),('message','a'*281)]:
            with self.subTest(field=field),self.assertRaises(ValueError):
                cell.validate('Q02',{**record,field:bad})


if __name__=='__main__':
    unittest.main()
