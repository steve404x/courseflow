# SPDX-License-Identifier: MIT OR GPL-3.0-only
"""Numbered library folders must not depend on saved titles or last playback."""
import sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from model import DB, course_label

class FolderOrderTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name)/'Sample'
        self.base.mkdir()
        self.index=Path(temp.name)/'library.sqlite'
        self.db=DB(self.index)
        self.addCleanup(lambda:self.db.db.close())
        probe=patch('model.probe',return_value=(100,[],[]))
        probe.start()
        self.addCleanup(probe.stop)

    def add(self, name, *files):
        folder=self.base/name
        folder.mkdir(parents=True,exist_ok=True)
        for file in files:
            (folder/file).write_bytes(file.encode())

    def test_saved_titles_and_activity_do_not_change_order(self):
        db=self.db
        for name in ('10. CSS','35. Backend','9 HTML','100. A','72. End'):
            self.add(name,'clip.mp4')
        db.do('insert into sources values(?,1)',str(self.base))
        db.scan()
        courses=db.courses()
        self.assertEqual([course_label(c) for c in courses],
                         ['9 HTML','10. CSS','35. Backend','72. End','100. A'])
        self.assertEqual(courses[0]['title'],'HTML')
        cid=courses[2]['id']
        db.do('update courses set title=? where id=?','A custom title',cid)
        lid=db.lessons(cid)[0]['id']
        db.do('update lessons set last=999,pos=50 where id=?',lid)
        done=db.lessons(courses[0]['id'])[0]['id']
        db.mark(done,True)
        db.db.close()
        self.db=db=DB(self.index)
        for _ in range(2):
            rows=db.courses()
            self.assertEqual([r['id'] for r in rows],[r['id'] for r in courses])
            self.assertEqual(course_label(rows[2]),'35. A custom title')
            self.assertEqual(db.resume(max(rows,key=lambda c:c['recent'])['id'])['pos'],50)
            self.assertTrue(db.lesson(done)['done'])
            db.scan()

    def test_resources_and_empty_folders(self):
        db=self.db
        self.add('9 Intro','a.mp4')
        self.add('10. Notes','a.pdf')
        self.add('11. End','b.mp4')
        self.add('12. Empty')
        self.add('Unrelated')
        db.do('insert into sources values(?,1)',str(self.base))
        db.scan()
        entries=db.library_entries(db.courses())
        self.assertEqual([course_label(c) for c in entries],['9 Intro','10. Notes','11. End','12. Empty'])
        self.assertEqual([c['resources'] for c in entries if c['id'] is None],[1,0])
        self.assertEqual(len(db.courses()),2)
        self.add('10. Notes','intro.mp4')
        db.scan()
        self.assertEqual(len(db.courses()),3)
        self.assertEqual(len(db.library_entries(db.courses())),4)
        db.do('delete from sources')
        self.assertEqual(len(db.library_entries(db.courses())),3)

    def test_single_course_subsections_and_manual_order(self):
        db=self.db
        for name in ('10. Alpha','09 Zebra','09 Zebra/Section 10','09 Zebra/Section 2'):
            self.add(name,'10 end.mp4','2 start.mp4')
        db.do('insert into sources values(?,0)',str(self.base))
        db.scan()
        cid=db.courses()[0]['id']
        rows=db.lessons(cid)
        self.assertEqual([r['section'] for r in rows[::2]],
                         ['09 Zebra','09 Zebra / Section 2','09 Zebra / Section 10','10. Alpha'])
        self.assertEqual(rows[0]['name'],'start')
        self.assertTrue(db.reorder(cid,rows[1]['id'],-1))
        db.scan()
        self.assertEqual(db.lessons(cid)[0]['name'],'end')

if __name__=='__main__':unittest.main()
