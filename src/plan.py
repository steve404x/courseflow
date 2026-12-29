# SPDX-License-Identifier: MIT OR GPL-3.0-only
"""Weekly lecture planner and time-budgeted course scheduling."""
from ui import *
from model import dt,clock,span,course_label
from learning import DAY

def calendar(day):
    widget=Gtk.Calendar()
    widget.select_day(GLib.DateTime.new_local(day.year,day.month,day.day,12,0,0))
    return widget
def chosen(widget):return dt.date.fromisoformat(widget.get_date().format('%Y-%m-%d'))

class Planner:
    def add_lecture(self,day):
        courses=self.store.courses()
        if not courses:self.import_menu();return
        win,b=self.dialog('Add lecture',540)
        def short(text):return text if len(text)<50 else text[:46]+'…'
        picker=choice([short(course_label(c)) for c in courses],0,lambda i:populate(i))
        picker.set_enable_search(True)
        target=col();rows=[]
        def populate(i):
            clear(target)
            available=self.store.lessons(courses[i]['id'])
            dates=dict(self.store.all('select lesson,day from plan'))
            rows[:]=[r for r in available if not r['done']]
            if not rows:
                target.append(lab('Every available lecture in this course is complete.','dim'));return
            labels=[str(n+1)+'  ·  '+short(r['name']) for n,r in enumerate(rows)]
            def update():
                item=rows[lecture.get_selected()]
                old=dates.get(item['id'])
                detail.set_text(item['name']+'    ·    '+clock(item['duration'])+('    ·    Planned for '+old if old else ''))
                save.set_label('Move to this day' if old else 'Schedule')
                save.set_sensitive(old!=day.isoformat())
            def add():
                lid=rows[lecture.get_selected()]['id']
                self.store.do('insert or replace into plan values(?,?)',lid,day.isoformat())
                win.close();self.plan_day=day;self.redraw()
            selected=next((n for n,r in enumerate(rows) if r['id'] not in dates),0)
            lecture=choice(labels,selected,lambda *_:update());lecture.set_enable_search(True)
            detail=lab('','dim',True,True);save=btn('Schedule',add,None,'primary')
            target.append(lecture);target.append(detail)
            target.append(row(spacer(),btn('Cancel',win.close),save));update()
        b.append(lab(day.strftime('%A, %d %B %Y'),'title'))
        b.append(picker);b.append(target);populate(0);win.present()
    def pick_day(self,lesson,start=None):
        db=self.store;old=db.one('select day from plan where lesson=?',lesson)
        day=dt.date.fromisoformat(old[0]) if old else start or dt.date.today()
        win,b=self.dialog('Schedule lecture',405)
        cal=calendar(day);b.append(lab(db.lesson(lesson)['name'],'title',True,True));b.append(cal)
        def save(d):
            db.do('insert or replace into plan values(?,?)',lesson,d.isoformat())
            self.plan_day=d;win.close();self.redraw();self.toast('Scheduled for '+d.strftime('%a, %d %b'))
        def remove():
            db.do('delete from plan where lesson=?',lesson);win.close();self.redraw();self.toast('Removed from plan')
        b.append(row(btn('Today',lambda:save(dt.date.today())),btn('Tomorrow',lambda:save(dt.date.today()+DAY)),
                     spacer(),btn('Remove',remove,None,'danger') if old else None))
        b.append(row(spacer(),btn('Cancel',win.close),btn('Schedule',lambda:save(chosen(cal)),None,'primary')))
        win.present()
    def plan_course(self,k=None,start=None):
        courses=self.store.courses()
        if not courses:self.import_menu();return
        index=next((i for i,c in enumerate(courses) if c['id']==k),0)
        win,b=self.dialog('Plan a course',490)
        course=choice([course_label(c) for c in courses],index,lambda i:update())
        course.set_enable_search(True)
        b.append(row(lab('Course','bold'),grow(course)))
        cal=calendar(start or dt.date.today());b.append(cal)
        minutes=Gtk.SpinButton.new_with_range(1,1440,5);minutes.set_value(self.store.get('goal',60))
        work=Gtk.Switch(active=self.store.get('weekdays',False),valign=CENTER)
        b.append(row(lab('Minutes per day','bold',True),minutes,lab('Weekdays only'),work))
        summary=lab('','tag',True,True);b.append(summary)
        b.append(lab('Keeps each lecture in one piece, even if it takes longer than the daily goal. Completed and already scheduled lectures are skipped.','dim',True,True))
        def collect():
            return self.store.proposal(courses[course.get_selected()]['id'],chosen(cal),minutes.get_value_as_int(),work.get_active())
        def update(*_):
            items=collect();action.set_sensitive(bool(items))
            summary.set_text((str(len(items))+' lectures   ·   '+str(len(set(x[1] for x in items)))+' days   ·   Finish '+dt.date.fromisoformat(items[-1][1]).strftime('%d %b %Y')) if items else 'All lectures are complete or already scheduled.')
        def save():
            items=collect()
            if not items:update();return
            self.store.schedule(items);self.last_batch=items;self.store.set('weekdays',work.get_active())
            self.plan_day=dt.date.fromisoformat(items[0][1]);win.close();self.go('Planner')
        action=btn('Add to plan',save,None,'primary')
        b.append(row(spacer(),btn('Cancel',win.close),action))
        cal.connect('day-selected',update);minutes.connect('value-changed',update);work.connect('notify::active',update)
        update();win.present()
    def planner(self,b):
        db=self.store;today=dt.date.today();day=getattr(self,'plan_day',today)
        agenda=db.agenda();start=day-DAY*day.weekday()
        def select(d):self.plan_day=d;self.redraw(True)
        b.append(row(lab('Study planner','hero',True),btn('Today',lambda:select(today)),btn('Add lecture',lambda:self.add_lecture(day),'list-add'),
                 btn('Plan a course',lambda:self.plan_course(start=max(day,today)),'x-office-calendar','primary')))
        if getattr(self,'last_batch',None):
            def undo():
                with db.db:db.db.executemany('delete from plan where lesson=? and day=?',self.last_batch)
                self.last_batch=None;self.redraw()
            def dismiss():self.last_batch=None;self.redraw()
            b.append(row(lab('Added '+str(len(self.last_batch))+' lectures to your plan.','bold',True),btn('Undo',undo,'edit-undo'),ib('window-close','Dismiss',dismiss),css='callout'))
        top=row(ib('go-previous','Previous week',lambda:select(day-7*DAY)),lab(start.strftime('%d %b')+' – '+(start+6*DAY).strftime('%d %b %Y'),'title',True),
                ib('go-next','Next week',lambda:select(day+7*DAY)))
        week=row(gap=8);week.set_homogeneous(True)
        for i in range(7):
            d=start+i*DAY;items=[r for r in agenda if r['day']==d.isoformat()]
            todo=[r for r in items if not r['done']]
            count=str(len(todo))+' due' if todo else 'Done' if items else '—'
            labels=col(lab(d.strftime('%a').upper(),'eyebrow'),lab(d.day,'big'),lab(count,'small'),gap=6)
            for w in (labels.get_first_child(),labels.get_first_child().get_next_sibling(),labels.get_last_child()):w.set_xalign(.5)
            button=tile(labels,lambda target=d:select(target),'step',d.strftime('%A, %d %B'))
            if d==today:button.add_css_class('today')
            if d==day:button.add_css_class('focusday')
            week.append(grow(button))
        b.append(col(top,week,css='card',gap=15))
        def listing(label,items):
            mins=sum(max(0,r['duration']-r['seen']) for r in items if not r['done'])
            head=row(lab(label,'title',True),lab(f"{sum(r['done'] for r in items)} / {len(items)} complete   ·   {span(mins)} left",'dim'))
            panel=col(head,gap=8,css='card')
            if not items:panel.append(lab('No lectures scheduled. Use the calendar next to a lecture in your library to add it here.','dim',True,True))
            for r in items:
                due=dt.date.fromisoformat(r['day'])
                info=grow(col(lab(r['name'],'bold',True),lab(r['title']+'    ·    '+(clock(r['duration']) if r['duration'] else 'Unknown duration'),'small',True),gap=4))
                panel.append(row(self.check(r),grow(tile(info,lambda i=r['id']:self.play(i),'flatrow')),
                    btn(due.strftime('%d %b'),lambda i=r['id']:self.pick_day(i),'x-office-calendar','soft','Move or remove'),
                    ib('media-playback-start','Play lecture',lambda i=r['id']:self.play(i))))
            b.append(panel)
        listing(day.strftime('%A, %d %B'),[r for r in agenda if r['day']==day.isoformat()])
        late=[r for r in agenda if r['day']<today.isoformat() and r['day']!=day.isoformat() and not r['done']]
        if late:listing('Overdue',late)
        soon=[r for r in agenda if r['day']>today.isoformat() and r['day']!=day.isoformat() and not r['done']]
        if soon:listing('Coming up',soon[:8])
