# SPDX-License-Identifier: MIT OR GPL-3.0-only
"""Additional local study records. Existing progress tables retain their original layout."""
import datetime as dt
import json
from collections import Counter
EXTRA="""
CREATE TABLE IF NOT EXISTS plan(lesson integer primary key references lessons(id) on delete cascade,day text not null);
CREATE INDEX IF NOT EXISTS plan_date ON plan(day);
CREATE TABLE IF NOT EXISTS drafts(lesson integer primary key references lessons(id) on delete cascade,at real not null,body text not null);
CREATE TABLE IF NOT EXISTS stars(mark integer primary key references marks(id) on delete cascade);
CREATE TABLE IF NOT EXISTS cards(id integer primary key autoincrement,lesson integer references lessons(id) on delete set null,
 at real,front text not null,back text not null,due text not null,interval integer not null default 0);
CREATE INDEX IF NOT EXISTS due_date ON cards(due);
CREATE TABLE IF NOT EXISTS reviews(id integer primary key autoincrement,card integer references cards(id) on delete cascade,
 day text,grade integer,old_due text,old_interval integer);
CREATE INDEX IF NOT EXISTS review_date ON reviews(day);
"""
DAY=dt.timedelta(days=1)

def interval(previous,grade):
    if grade not in range(4):raise ValueError('Invalid rating')
    return min(365,(0,max(1,round(previous*1.2)),max(2,previous*2),max(4,previous*3))[grade])

def streaks(daily,today):
    best=run=current=0;last=None
    for day in sorted(d for d,v in daily.items() if v>0 and d<=today):
        run=run+1 if last and day==last+DAY else 1
        best=max(best,run);last=day
    if last and today-last<=DAY:current=run
    return current,best

def summary(daily,today,n,goal):
    data=[daily.get(today-DAY*i,0) for i in range(n*2)]
    vals=data[:n];total=sum(vals);active=sum(v>0 for v in vals)
    return dict(total=total,previous=sum(data[n:]),active=active,hit=sum(v>=60*goal for v in vals),
                mean=total/max(1,active),best=max(vals),days=n)

def first_gap(spans,duration):
    end=0.
    for a,b in sorted(spans):
        if a-end>=1:return end
        end=max(end,b)
    return end if duration-end>=1 else None

def distribute(rows,start,minutes,weekdays,occupied=None):
    """Keep lectures intact. One oversized lecture is allowed on an otherwise empty day."""
    if minutes<1:raise ValueError('Minutes must be positive')
    loads=Counter(occupied or {})
    day=start;out=[];budget=minutes*60
    for r in rows:
        if r['done']:continue
        secs=max(1,r['duration']-r['seen']) if r['duration'] else budget
        while (weekdays and day.weekday()>4) or (loads[day]>0 and loads[day]+secs>budget):
            day+=DAY
        loads[day]+=secs;out.append((r['id'],day.isoformat()))
    return out

class Learning:
    def set_many(self,prefs):
        with self.db:self.db.executemany('insert or replace into prefs values(?,?)',[(k,json.dumps(v)) for k,v in prefs.items()])
    def agenda(self):
        return self.all("""select p.day,l.*,c.title from plan p join lessons l on p.lesson=l.id join courses c on c.id=l.course
            where l.present and not c.hidden order by p.day,c.id,coalesce(l.custom,l.ord),l.id""")
    def proposal(self,course,start,minutes,weekdays):
        scheduled=set();loads=Counter()
        for r in self.agenda():
            scheduled.add(r['id'])
            if not r['done']:
                loads[dt.date.fromisoformat(r['day'])]+=max(1,r['duration']-r['seen']) if r['duration'] else minutes*60
        return distribute((r for r in self.lessons(course) if r['id'] not in scheduled),start,minutes,weekdays,loads)
    def schedule(self,items):
        with self.db:self.db.executemany('insert or ignore into plan(lesson,day) values(?,?)',items)
    def save_card(self,front,back,lesson=None,at=None,key=None):
        if not front.strip() or not back.strip():raise ValueError('Fill in both sides.')
        if key is not None:
            self.do('update cards set front=?,back=? where id=?',front.strip(),back.strip(),key)
            return key
        return self.do('insert into cards(lesson,at,front,back,due) values(?,?,?,?,?)',lesson,at,front.strip(),back.strip(),dt.date.today().isoformat())
    def deck(self):
        return self.all("""select a.*,l.name,c.title,l.present from cards a left join lessons l on a.lesson=l.id
                  left join courses c on l.course=c.id order by due,a.id""")
    def rate_card(self,key,grade,today):
        with self.db:
            c=self.one('select * from cards where id=?',key)
            if not c or c['due']>today.isoformat():return None
            days=interval(c['interval'],grade)
            rec=self.db.execute('insert into reviews(card,day,grade,old_due,old_interval) values(?,?,?,?,?)',
                (key,today.isoformat(),grade,c['due'],c['interval'])).lastrowid
            self.db.execute('update cards set due=?,interval=? where id=?',((today+days*DAY).isoformat(),days,key))
            return rec
    def undo_grade(self,review):
        with self.db:
            r=self.one('select * from reviews where id=?',review)
            if not r or self.one('select 1 from reviews where card=? and id>?',r['card'],review):return False
            self.db.execute('update cards set due=?,interval=? where id=?',(r['old_due'],r['old_interval'],r['card']))
            self.db.execute('delete from reviews where id=?',(review,))
            return True
    def star(self,key):
        with self.db:
            if not self.db.execute('delete from stars where mark=?',(key,)).rowcount:
                self.db.execute('insert into stars values(?)',(key,))
    def notebook(self):
        return self.all("""select m.*,l.name,c.title,l.course,s.mark is not null as starred from marks m join lessons l on m.lesson=l.id
                 join courses c on c.id=l.course left join stars s on s.mark=m.id
                 where not c.hidden and l.present order by m.created desc,m.id desc""")
    def draft(self,lid,at,text):
        if text.strip():self.do('insert or replace into drafts values(?,?,?)',lid,at,text)
        else:self.do('delete from drafts where lesson=?',lid)
