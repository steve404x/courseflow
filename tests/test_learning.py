# SPDX-License-Identifier: MIT OR GPL-3.0-only
import datetime as dt,json,sqlite3,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from model import DB
from learning import streaks,interval,distribute,summary,first_gap,DAY
import appearance

class StudyChecks(unittest.TestCase):
    def setUp(self):
        home=tempfile.TemporaryDirectory();self.addCleanup(home.cleanup)
        self.db=db=DB(Path(home.name)/'library.sqlite')
        self.addCleanup(db.db.close)
        self.today=dt.date(2028,2,25)
        self.c=db.do("insert into courses(title,path) values('Flight','/a')")
        for i in range(4):
            db.do('insert into lessons(course,path,section,name,duration,ord) values(?,?,?,?,?,?)',self.c,'/a/'+str(i),'Flight','Part '+str(i),1800,i)
    def test_schedule(self):
        db=self.db;db.mark(1,True)
        db.schedule([(2,self.today.isoformat())])
        self.assertEqual(db.proposal(self.c,self.today,60,True),[(3,'2028-02-25'),(4,'2028-02-28')])
        db.schedule(db.proposal(self.c,self.today,60,True))
        self.assertEqual(db.proposal(self.c,self.today,60,True),[])
        db.schedule([(2,'2031-01-01')])
        self.assertEqual(db.agenda()[0]['day'],'2028-02-25')
        self.assertFalse(db.all('select * from activity'))
        db.mark(2,True);self.assertEqual(db.agenda()[0]['done'],1)
        db.do('update courses set hidden=1');self.assertEqual(db.agenda(),[])
    def test_large_and_unknown(self):
        self.db.do('update lessons set duration=0 where id=2')
        plan=self.db.proposal(self.c,self.today,15,False)
        self.assertEqual(plan[-1],(4,'2028-02-28'))
        self.assertEqual(len({r[1] for r in plan}),4)
        with self.assertRaises(ValueError):distribute([],self.today,0,False)
    def test_cards(self):
        db=self.db;t=dt.date.today()
        key=db.save_card('Test?','Answer',1,14.2)
        r=db.rate_card(key,2,t)
        self.assertEqual(db.deck()[0]['due'],(t+2*DAY).isoformat())
        self.assertIsNone(db.rate_card(key,2,t))
        self.assertTrue(db.undo_grade(r));self.assertFalse(db.undo_grade(r))
        self.assertEqual(db.deck()[0]['due'],t.isoformat())
        self.assertEqual(db.deck()[0]['at'],14.2)
        r1=db.rate_card(key,0,t);r2=db.rate_card(key,3,t)
        self.assertFalse(db.undo_grade(r1))
        self.assertTrue(db.undo_grade(r2));self.assertTrue(db.undo_grade(r1))
        db.save_card('Revised','Different',key=key)
        self.assertEqual(db.deck()[0]['lesson'],1)
        db.do('delete from lessons where id=1')
        self.assertIsNone(db.deck()[0]['lesson'])
        with self.assertRaises(ValueError):db.save_card('  ',' ')
        self.assertEqual(interval(200,3),365)
    def test_plan_review_and_backup(self):
        db=self.db;key=db.save_card('Q','A')
        db.rate_card(key,3,dt.date.today())
        db.schedule([(1,'2028-02-29')])
        db.draft(1,9.5,'A draft')
        db.do("insert into marks values(1,1,4,'Text','Note',1)");db.star(1)
        file=db.path.with_name('backup.sqlite')
        dest=sqlite3.connect(file);db.db.backup(dest);dest.close()
        other=DB(file);self.addCleanup(other.db.close)
        self.assertEqual(other.deck()[0]['interval'],4)
        self.assertEqual(other.notebook()[0]['starred'],1)
        self.assertEqual(other.agenda()[0]['day'],'2028-02-29')
        self.assertEqual(other.one('select at from drafts')[0],9.5)
        db.draft(1,3,'');self.assertFalse(db.all('select * from drafts'))
        db.do('delete from marks');self.assertFalse(db.all('select * from stars'))
    def test_first_gap(self):
        self.assertEqual(first_gap([],50),0)
        self.assertEqual(first_gap([[0,6],[28,50]],50),6)
        self.assertIsNone(first_gap([[0,6],[6.1,50]],50))
        self.assertEqual(first_gap([[0,6],[6.1,48]],50),48)
    def test_streaks_and_comparisons(self):
        t=self.today
        daily={t-DAY*j:60*(j+1) for j in (1,2,5,6,7,8)}
        self.assertEqual(streaks(daily,t),(2,4))
        self.assertEqual(streaks(daily,t+DAY),(0,4))
        self.assertEqual(streaks({},t),(0,0))
        stats=summary(daily,t,5,3)
        self.assertEqual((stats['total'],stats['previous'],stats['hit'],stats['active']),(300,1800,1,2))
    def test_portable_styles(self):
        self.assertEqual(appearance.NAMES, ('Ice Blue','Snow White','Sage Green','Autumn','Sky Blue','Lavender'))
        for name in appearance.NAMES:
            for mode in range(3):
                for tint,glass in ((100,0),(0,100),(70,80)):
                    v=dict(appearance.DEFAULTS,glassTheme=name,mode=mode,colorIntensity=tint,glassIntensity=glass)
                    data=appearance.encode(**v)
                    self.assertEqual(appearance.decode(data),v)
                    self.assertEqual(json.loads(data)['wallpaper'],'Theme only')
        obj=json.loads(appearance.encode(**appearance.DEFAULTS))
        for bad in [dict(schema=5),dict(theme=None),dict(theme=''),dict(goal=1),dict(colorIntensity=101),
                    dict(glassIntensity=True),dict(mode='unknown'),dict(wallpaper=3),dict(schema=True)]:
            with self.assertRaises(ValueError):appearance.decode(json.dumps(dict(obj,**bad)).encode())
        for bad in (b'{}',b'x'*8193,b'{"theme":"Test",'+appearance.encode(**appearance.DEFAULTS)[1:]):
            with self.assertRaises(ValueError):appearance.decode(bad)

    def test_previous_release_styles(self):
        db=self.db
        for old_index in range(40):
            db.set_many(dict(theme=old_index,mode=1,colorIntensity=44,glassIntensity=75,wallpaper=8))
            self.assertEqual(appearance.values(db),dict(appearance.DEFAULTS,glassTheme='Ice Blue',mode=1,colorIntensity=44,glassIntensity=75))
        old=dict(schema=2,theme='Aqua Mint',mode='system',colorIntensity=11,glassIntensity=32,wallpaper='Tide')
        prefs=appearance.decode(json.dumps(old).encode())
        self.assertEqual(prefs,dict(appearance.DEFAULTS,glassTheme='Ice Blue',mode=2,colorIntensity=11,glassIntensity=32))
        old['schema']=1;del old['wallpaper']
        self.assertEqual(appearance.decode(json.dumps(old).encode()),prefs)

    def test_mode_and_restart(self):
        db=self.db
        db.set('dark',True)
        self.assertEqual(appearance.values(db)['mode'],1)
        db.set_many(dict(theme=1,wallpaper=4,goal=27))
        db.set_many(dict(appearance.DEFAULTS,glassTheme='Snow White',mode=0,colorIntensity=29,glassIntensity=82))
        other=DB(db.path);self.addCleanup(other.db.close)
        self.assertEqual(appearance.values(other),dict(appearance.DEFAULTS,glassTheme='Snow White',mode=0,colorIntensity=29,glassIntensity=82))
        self.assertEqual(other.get('goal'),27)
        other.set_many(dict(glassTheme='Light Blue',mode=1))
        self.assertEqual(appearance.values(db),dict(appearance.DEFAULTS,glassTheme='Sky Blue',mode=1,colorIntensity=29,glassIntensity=82))

    def test_video_theme_file(self):
        data=b'{"schema":2,"theme":"Light Blue","mode":"dark","colorIntensity":75,"glassIntensity":80,"wallpaper":"Theme only"}'
        prefs=appearance.decode(data)
        self.db.set_many(prefs)
        self.assertEqual(json.loads(appearance.encode(**appearance.values(self.db))),dict(json.loads(data),theme='Sky Blue'))

    def test_out_of_range_preferences(self):
        self.db.set_many(dict(glassTheme=1,mode=-1,glassIntensity=False,colorIntensity=101))
        self.assertEqual(appearance.values(self.db),dict(appearance.DEFAULTS,glassTheme='Ice Blue'))
