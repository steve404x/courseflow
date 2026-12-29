# SPDX-License-Identifier: MIT OR GPL-3.0-only
import os,sys,unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from model import DB
class ImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.base=base=Path(self.tmp.name);self.root=root=base/'Maths';root.mkdir()
        self.db=DB(base/'local.sqlite')
        self.db.do("insert into sources values(?,1)",str(base))
        for n in (1,2,10):(root/f'{n} Lecture {n}.webm').write_bytes(f'video content {n}'.encode())
        (root/'2 Lecture 2.en.vtt').write_text('WEBVTT\n\n00:00:10.000 --> 00:00:15.000\nA unique phrase\n')
        code=root/'2 Starter kit';code.mkdir();(code/'package.json').write_text('{}');(code/'main.ts').write_text('let text = "Hi"')
        (root/'3 sample.ts').write_text('let text = "Hi"')
        self.mock=patch('model.probe',return_value=(100,[],[]));self.mock.start()
        self.db.scan()
        self.cid=self.db.courses()[0]['id']
    def tearDown(self):self.mock.stop();self.db.db.close();self.tmp.cleanup()
    def test_order(self):
        rows=self.db.lessons(self.cid)
        self.assertEqual([r['name'] for r in rows],['Lecture 1','Lecture 2','Lecture 10'])
        self.assertEqual(len(self.db.all("select * from files where kind='asset'")),2)
        self.assertEqual(self.db.one("select lesson from files where path like '%Starter kit'")[0],rows[1]['id'])
        self.db.reorder(self.cid,rows[1]['id'],-1)
        (self.root/'11 New.mp4').write_bytes(b'new media')
        self.db.scan()
        self.assertEqual([r['name'] for r in self.db.lessons(self.cid)],['Lecture 2','Lecture 1','Lecture 10','New'])
        self.db.scan()
        self.assertEqual(len(self.db.lessons(self.cid)),4)
    def test_rename(self):
        r=self.db.lessons(self.cid)[0]
        self.db.mark(r['id'],True)
        self.assertEqual(sum(self.db.completions().values()),1)
        self.db.do("insert into marks(lesson,at,body,kind,created) values (?,3,'review','Note',1)",r['id'])
        Path(r['path']).rename(self.root/'01 Another name.webm')
        self.db.scan()
        new=self.db.lessons(self.cid)[0]
        self.assertEqual(new['id'],r['id'])
        self.assertTrue(new['done'])
        self.assertEqual(self.db.one('select body from marks where lesson=?',new['id'])[0],'review')
        self.db.mark(r['id'],False)
        self.assertFalse(self.db.completions())
    def test_search(self):
        self.assertEqual(self.db.one("select count(*) from captions")[0],1)
        if self.db.fts:self.assertEqual(self.db.one("select count(*) from phrase_index where phrase_index match ?",'"unique phr"')[0],1)
        (self.root/'2 Lecture 2.en.vtt').unlink()
        self.db.scan()
        self.assertEqual(len(self.db.all('select * from captions')),0)
        if self.db.fts:self.assertEqual(self.db.one("select count(*) from phrase_index where phrase_index match ?",'"unique phr"')[0],0)
if __name__=='__main__':unittest.main()
