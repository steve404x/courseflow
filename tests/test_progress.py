# SPDX-License-Identifier: MIT OR GPL-3.0-only
import datetime as dt
from pathlib import Path
import sys, tempfile, unittest, json, random
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from model import DB,Tracker,periods,merge,covered,subtitles

class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=DB(Path(self.temp.name)/'test.sqlite')
        self.course=self.db.do("insert into courses(title,path) values('Biology','/course')")
        self.id=self.db.do("insert into lessons(course,section,path,name) values(?,'','/test.mp4','Intro')",self.course)
    def tearDown(self):
        self.db.db.close()
        self.temp.cleanup()
    def test_skip_and_replay(self):
        t=Tracker()
        for i in range(21):t.sample(i,i,100,1)
        t.gap()
        for i in range(21):t.sample(21+i,i,100,1)
        t.gap()
        for i in range(6):t.sample(42+i,95+i,100,1)
        self.assertEqual(covered(t.spans),25)
        self.assertEqual(t.elapsed,45)
        self.db.progress(self.id,t,100,100)
        self.assertFalse(self.db.lesson(self.id)['done'])
        self.db.mark(self.id,True)
        self.assertTrue(self.db.lesson(self.id)['done'])
        self.assertEqual(sum(self.db.stats()[0].values()),45)
        self.db.mark(self.id,False)
        self.assertFalse(self.db.lesson(self.id)['done'])
    def test_threshold(self):
        t=Tracker([[0,50],[51,90.9999]])
        self.db.progress(self.id,t,91,100)
        self.assertFalse(self.db.lesson(self.id)['done'])
        t=Tracker(json.loads(self.db.lesson(self.id)['spans']))
        t.sample(0,51,100,1);t.gap();t.sample(1,50,100,1);t.sample(2,51,100,1)
        self.db.progress(self.id,t,51,100)
        self.assertTrue(self.db.lesson(self.id)['done'])
        self.db.mark(self.id,False);self.db.progress(self.id,t,53,100)
        self.assertFalse(self.db.lesson(self.id)['done'])
    def test_speed(self):
        t=Tracker()
        for i in range(46):t.sample(i,2*i,100,2)
        self.db.progress(self.id,t,90,100)
        self.assertEqual(self.db.lesson(self.id)['seen'],90)
        self.assertEqual(sum(self.db.stats()[0].values()),45)
        self.assertTrue(self.db.lesson(self.id)['done'])
    def test_pauses_and_seeks(self):
        t=Tracker()
        for i,v in enumerate([0,1,1,1,80,81,0,1,2,3]):t.sample(i,v,100,1)
        self.assertEqual(t.spans,[[0,3],[80,81]])
        self.assertEqual(t.elapsed,5)
    def test_overlaps(self):
        rng=random.Random(24);used=set();spans=[]
        for _ in range(250):
            start=rng.randrange(1000);end=start+rng.randrange(40)
            spans=merge(spans,start,end,1000);used.update(range(start,min(end,1000)))
            self.assertEqual(covered(spans),len(used))
    def test_periods(self):
        day=dt.date(2026,1,2)
        for i in range(4):
            buckets=periods({day:60,day-dt.timedelta(days=2):60},i,day)
            self.assertEqual(sum(s for _,s,*_ in buckets),120)
    def test_subs(self):
        self.assertEqual(list(subtitles(b'WEBVTT\n\n00:00:01.020 --> 00:00:02.500\n<i>demo</i>\n')),[(1.02,2.5,'demo')])

if __name__=='__main__':unittest.main()
