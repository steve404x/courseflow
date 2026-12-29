# SPDX-License-Identifier: MIT OR GPL-3.0-only
from ui import *
from model import DB,span,course_label,clock,dt,ext,IMAGE
import threading,os,csv

class Library:
    def import_menu(self,paths=None):
        w,b=self.dialog('Import folders',480)
        def select(master):
            w.close()
            if paths:self.preview_import(paths,master)
            else:self.choose('Choose a master folder' if master else 'Choose a course',lambda p:self.preview_import([p],master),True)
        b.append(lab('How are your folders organised?','title'))
        for master,name,desc in [(False,'One folder per course','Use nested folders as sections within the course.'),(True,'Master folder','Import each immediate subfolder as a separate course.')]:
            b.append(tile(row(style(ic('folder-open' if not master else 'folder-projects',22),'chip','tone0'),grow(col(lab(name,'bold'),lab(desc,'dim',True,True),gap=3))),lambda master=master:select(master)))
        b.append(lab('Videos stay where they are. CourseFlow checks these folders for new lectures automatically.','dim',True,True))
        w.present()
    def preview_import(self,paths,master):
        w,b=self.dialog('Review import',570,455)
        cancel=threading.Event();cache={}
        w.connect('close-request',lambda *_:cancel.set() or False)
        heading=lab('Looking for videos…','title',True);status=lab('','dim',True)
        indicator=Gtk.ProgressBar();content=col()
        def accept():
            self.probes.update(cache)
            w.close();self.register_folders(paths,master)
        add=btn('Add to library',accept,None,'primary');add.set_sensitive(False)
        b.append(heading);b.append(indicator);b.append(status);b.append(scrolled(content))
        b.append(row(spacer(),btn('Cancel',w.close),add));w.present()
        def report(name,i,n,f):
            def update():
                if cancel.is_set():return
                heading.set_text(name);indicator.set_fraction(i/max(1,n));status.set_text(f'{i+1} / {n}    ·    '+f)
            later(update)
        def work():
            db=DB(':memory:');db.set('index',False)
            try:
                for p in paths:db.do('insert or replace into sources values(?,?)',str(p.resolve() if p.is_dir() else p.resolve().parent),int(master))
                db.scan(stop=cancel.is_set,report=report,cache=cache)
                courses=db.courses();details=[]
                for c in courses:
                    k=c['id'];n=db.one("select count(distinct section) from lessons where course=?",k)[0]
                    files,subs=db.one("select count(*),coalesce(sum(kind='sub'),0) from files where course=?",k)
                    details.append((course_label(c),f"{n} sections    ·    {c['n']} lectures    ·    {span(c['duration'])}",f"{files-subs} resources    ·    {subs} subtitles"))
                def ready():
                    if cancel.is_set():return
                    heading.set_text(f"{len(details)} course"+('s' if len(details)!=1 else '')+' found')
                    status.set_text('Your original files will stay in place.' if details else 'No videos found. Check the folder and import mode.')
                    indicator.set_fraction(1);add.set_sensitive(bool(details))
                    for name,info,extra in details:content.append(col(lab(name,'bold',True,True),lab(info,'dim'),lab(extra,'dim'),css='card',gap=4))
                later(ready)
            except Exception as e:later(status.set_text,str(e))
            finally:db.db.close()
        threading.Thread(target=work,daemon=True).start()
    def register_folders(self,paths,master):
        paths=list(dict.fromkeys(str(p.resolve() if p.is_dir() else p.resolve().parent) for p in paths))
        for path in paths:
            self.store.do("insert or replace into sources values(?,?)",path,int(master))
            self.store.do('update courses set hidden=0 where path=?',path)
        self.go('Library');self.scan(True,paths)
    def scan(self,show=False,explicit=()):
        if self.closing:return False
        if not show and not self.store.get('rescan',True):return True
        if self.scanning:
            if show:self.rescan+=list(explicit) or ['']
            return True
        if not self.store.one("select 1 from sources"):
            if show:self.import_menu()
            return True
        self.scanning=True;cache=self.probes;self.probes={}
        if show:self.busy.set_visible(True);self.busy.start()
        def background():
            try:
                db=DB(self.store.path)
                try:count,errors=db.scan(explicit,show,lambda:self.closing,cache=cache)
                finally:db.db.close()
            except Exception as e:count,errors=0,[str(e)]
            def finished():
                self.scanning=False;self.busy.stop();self.busy.set_visible(False)
                if self.closing:return
                if show:
                    if errors:self.toast('Check folder or video availability — '+', '.join(errors[:3]))
                    else:self.toast('Library updated' if self.store.courses() else 'No videos found. Try importing a single course folder.')
                if (show or count) and self.page in ('Overview','Library','Course','Planner','Insights'):self.redraw()
                if self.rescan:
                    pending=self.rescan;self.rescan=[];self.scan(True,pending)
            later(finished)
        threading.Thread(target=background,daemon=True).start()
        return True
    def thumbnail(self,c):
        if c['cover'] and Path(c['cover']).is_file():
            img=Gtk.Picture.new_for_filename(c['cover']);img.set_content_fit(Gtk.ContentFit.COVER);img.set_can_shrink(True)
            holder=Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.EXTERNAL,vscrollbar_policy=Gtk.PolicyType.EXTERNAL)
            holder.set_child(img);holder.set_size_request(100,64);return holder
        def render(w,cr,x,y):
            from dashboard import paint,rect,rgb
            color=self.colors[c['id']%5];paint(cr,'#1d2e50');rect(cr,0,0,x,y,10)
            cr.save();cr.rectangle(1,1,x-2,y-2);cr.clip()
            for j in range(6):
                paint(cr,color,.08+j*.022);cr.arc(x*.87,y*1.17,93-j*11,0,math.tau);cr.fill()
            cr.restore()
            paint(cr,'#ffffff',.98);cr.move_to(x/2-6,y/2-10);cr.line_to(x/2+11,y/2);cr.line_to(x/2-6,y/2+10);cr.close_path();cr.fill()
        from dashboard import draw
        return draw(63,render,99)
    def library(self,base):
        db=self.store
        def switch(i):self.filter=i;self.redraw()
        top=row(lab('Course library','hero',True),choice(['All courses','Favourites','In progress','Completed','Not started'],self.filter,switch),
            ib('view-refresh','Check for changes',lambda:self.scan(True),'soft'),ib('folder-open','Manage watched folders',self.sources,'soft'))
        base.append(top)
        data=db.courses()
        if not data:
            base.append(col(lab('Your courses, in one place','title'),lab('Drop folders into this window or import from your computer.','dim',True,True),
                       btn('Import folders',self.import_menu,'folder-new','primary'),css='card'))
            return
        base.append(lab(f'{len(data)} courses    ·    {sum(c["n"] for c in data)} lectures    ·    {span(sum(c["duration"] for c in data))} of video','dim'))
        count=0
        for c in db.library_entries(data) if self.filter==0 else data:
            if c['id'] is None:
                folder=Path(c['path']);n=c['resources']
                desc=f"{n} resource"+('s' if n!=1 else '') if n else 'No lectures or resources'
                center=col(lab(c['title'],'title',True),lab(desc,'dim'),gap=6)
                base.append(row(style(ic('folder-open',24),'chip','tone0'),grow(center),
                                btn('Open folder',lambda p=folder:self.launch(p),'folder-open','soft'),gap=18,css='card'))
                continue
            if not [True,c['fav'],c['complete']<c['n'] and (c['seen'] or c['complete']),c['n']==c['complete'],not c['complete'] and not c['seen']][self.filter]:continue
            count+=1;k=c['id'];ratio=c['complete']/c['n']
            def fav(k=k):
                db.do('update courses set fav=1-fav where id=?',k);self.redraw()
            desc=lab(f"{c['complete']} of {c['n']} lectures     ·     {span(c['duration'])}"+('     ·     '+c['tags'] if c['tags'] else ''),'dim',True)
            name=course_label(c);label=lab(name,'title',True);label.set_tooltip_text(name)
            center=col(label,desc,bar(ratio),gap=7)
            info=tile(row(self.thumbnail(c),grow(center),lab(f'{round(ratio*100)}%','pill'),gap=18),lambda k=k:self.course_page(k),'flatrow')
            base.append(row(grow(info),ib('starred' if c['fav'] else 'non-starred','Toggle favourite',fav,'selected' if c['fav'] else 'quiet'),
                         ib('document-edit','Edit title, tags or cover',lambda k=k:self.metadata(k)),
                         ib('media-playback-start','Resume course',lambda k=k:self.play(db.resume(k)['id']),'primary'),css='card'))
        if not count:base.append(lab('No courses match this filter.','dim'))
    def sources(self):
        w,b=self.dialog('Watched folders',580,390)
        body=col();b.append(scrolled(body))
        for r in self.store.all('select * from sources'):
            path=r['path']
            def remove(p=path):
                self.store.do('delete from sources where path=?',p);w.close();self.sources()
            body.append(row(grow(col(lab('Master folder' if r['master'] else 'Course','tag'),lab(path,'dim',True,True))),btn('Stop watching',remove),css='card'))
        b.append(lab('Stopping scans keeps the current library entries. Removing a course from its details page never deletes your videos.','dim',True,True))
        def restore():
            self.store.do('update courses set hidden=0');w.close();self.redraw();self.scan(True)
        if self.store.one('select id from courses where hidden'):b.append(btn('Restore hidden courses',restore))
        w.present()
    def metadata(self,k):
        c=self.store.course(k);w,b=self.dialog('Course details',520)
        name=Gtk.Entry(text=c['title']);tags=Gtk.Entry(text=c['tags'],placeholder_text='Psychology, Semester 1')
        cover=lab(Path(c['cover']).name if c['cover'] else 'Default artwork','dim',True)
        chosen=[c['cover']]
        def change(p):
            if p and ext(p) not in IMAGE:self.toast('Choose a JPG, PNG or WebP image.');return
            chosen[0]=str(p) if p else '';cover.set_text(p.name if p else 'Default artwork')
        b.append(lab('Course title','bold'));b.append(name)
        b.append(lab('Tags  ·  The first tag groups time by subject.','dim'));b.append(tags)
        b.append(row(cover,btn('Choose cover',lambda:self.choose('Course thumbnail',change)),ib('edit-clear','Default cover',lambda:change(None))))
        b.append(lab(c['path'],'dim',True,True))
        def save():
            if not name.get_text().strip():return
            self.store.do("update courses set title=?,tags=?,cover=? where id=?",name.get_text().strip(),tags.get_text().strip(),chosen[0],k);w.close();self.redraw()
        def hide():self.store.do('update courses set hidden=1 where id=?',k);w.close();self.go('Library')
        def confirm():self.confirm('Hide this course?','Files and progress stay intact. Restore the course in Watched folders.','Hide',hide)
        b.append(row(btn('Hide course',confirm,None,'danger'),spacer(),btn('Cancel',w.close),btn('Save',save,None,'primary')))
        w.present()
    def course_page(self,k):
        self.current=k;self.go('Course')
    def check(self,r):
        w=Gtk.CheckButton(active=bool(r['done']),valign=CENTER)
        w.set_tooltip_text('Mark complete or incomplete without changing study time')
        def changed(*_):
            if getattr(w,'_sync',False):return
            self.store.mark(r['id'],w.get_active())
            if self.page in ('Course','Planner'):self.redraw()
            elif self.page=='Player' and self.player:self.player.refresh_checks()
        w.connect('toggled',changed);return w
    def course(self,base):
        k=self.current;c=self.store.course(k);rows=self.store.lessons(k)
        def order():self.ordering=not self.ordering;self.redraw()
        base.append(row(ib('go-previous','Back to library',lambda:self.go('Library'),'soft'),lab(course_label(c),'hero',True),
                    ib('folder-open','Open course folder',lambda:self.launch(Path(c['path']))),
                    ib('document-edit','Edit course',lambda:self.metadata(k)),
                    btn('Done' if self.ordering else 'Reorder',order,'view-list-ordered','selected' if self.ordering else 'soft')))
        if not rows:return
        n=sum(r['done'] for r in rows);ratio=n/len(rows)
        left=sum(max(r['duration']-r['seen'],0) for r in rows if not r['done'])
        base.append(row(grow(col(lab(f'{n} of {len(rows)} complete    ·    {ratio:.0%}    ·    {span(left)} remaining','bold'),bar(ratio))),
                        btn('Plan',lambda:self.plan_course(k),'x-office-calendar'),
                        btn('Continue' if any(r['last'] for r in rows) else 'Start course',lambda:self.play(self.store.resume(k)['id']),'media-playback-start','primary'),css='card'))
        if self.ordering:
            def reset():self.store.do('update lessons set custom=null where course=?',k);self.redraw()
            base.append(row(lab('Move lectures within each section.','dim',True),btn('Restore numerical order',reset)))
        planned=dict(self.store.all('select lesson,day from plan'))
        last=None
        resources={}
        for f in self.store.all("select * from files where course=? and lesson is not null and kind='asset'",k):
            resources.setdefault(f['lesson'],[]).append(f)
        for i,r in enumerate(rows):
            if r['section']!=last:
                last=r['section'];base.append(lab(last.replace('_',' ') or 'Lectures','title',True))
                panel=col(css='card',gap=3);base.append(panel)
            fraction=min(1,r['seen']/max(.001,r['duration']));lid=r['id']
            label=lab(r['name'],'bold',True);label.set_tooltip_text(r['name'])
            data=row(lab(f'{i+1:02}','dim'),label,lab('Manual' if r['manual']==1 else f'{fraction:.0%} watched' if r['seen'] else '','small'),
                     lab(clock(r['duration']) if r['duration'] else '—','dim'),ic('media-playback-start',15))
            line=row(self.check(r),grow(tile(data,lambda lid=lid:self.play(lid),'flatrow')))
            if self.ordering:
                def move(d,lid=lid):self.store.reorder(k,lid,d);self.redraw()
                for step,sym in [(-1,'go-up'),(1,'go-down')]:
                    bt=ib(sym,'Move lecture',lambda step=step,move=move:move(step))
                    bt.set_sensitive(0<=i+step<len(rows) and rows[i+step]['section']==last);line.append(bt)
            else:
                date=planned.get(lid)
                line.append(btn(dt.date.fromisoformat(date).strftime('%d %b') if date else '',lambda i=lid:self.pick_day(i),
                    'x-office-calendar','soft' if date else 'quiet','Move or remove' if date else 'Schedule lecture'))
            panel.append(line)
            for resource in resources.get(lid,[]):
                def open_resource(li=lid):
                    self.play(li)
                    if self.player:
                        self.player.pause();self.player.show_panel('Resources')
                panel.append(margins(row(self.resource_check(resource),grow(tile(lab(Path(resource['path']).name,'dim',True),open_resource,'flatrow'))),37,0))
    def resource_check(self,f):
        w=Gtk.CheckButton(active=bool(f['done']),valign=CENTER)
        w.set_tooltip_text('Mark resource as reviewed')
        w.connect('toggled',lambda *_:self.store.do("update files set done=? where id=?",int(w.get_active()),f['id']))
        return w
    def search(self,base):
        entry=Gtk.SearchEntry(placeholder_text='Search courses, tags, sections, lectures, notes and subtitles…',hexpand=True)
        entry.set_text(self.query);entry.set_search_delay(230)
        base.append(lab('Search','hero'));base.append(entry)
        result=col(gap=9);base.append(result)
        def find(*_):
            clear(result);self.query=entry.get_text();text=self.query.casefold().strip()
            if not text:
                result.append(lab('Search a phrase in a subtitle file to jump to that moment in a lecture.','dim',True,True));return
            db=self.store;count=0
            def hit(kind,body,subtitle,fn):
                nonlocal count
                count+=1;v=lab(body,'bold',True);v.set_tooltip_text(body[:600])
                result.append(tile(row(lab(kind,'pill'),grow(col(v,lab(subtitle,'dim',True),gap=4)),ic('go-next',16)),fn))
            for c in db.courses():
                name=course_label(c)
                if text in (name+' '+c['tags']).casefold():hit('Course',name,c['tags'] or c['path'],lambda k=c['id']:self.course_page(k))
            for kind,sql in [
                ('Lecture',"select l.id,l.name body,0 at,c.title||' / '||l.section context from lessons l join courses c on l.course=c.id where not c.hidden and l.present and contains_text(l.name||' '||l.section) limit 80"),
                ('Note',"select l.id,m.body,m.at,c.title||' / '||l.name from marks m join lessons l on m.lesson=l.id join courses c on l.course=c.id where not c.hidden and l.present and contains_text(m.body) limit 50"),
                ('Subtitle',"select l.id,s.body,s.at,c.title||' / '||l.name from captions s join files f on s.file=f.id join lessons l on f.lesson=l.id join courses c on l.course=c.id where not c.hidden and l.present and contains_text(s.body) limit 80")]:
                db.db.create_function('contains_text',1,lambda v:int(text in (v or '').casefold()))
                if kind=='Subtitle' and db.fts and len(text)>=3:
                    sql=sql.replace('contains_text(s.body)','s.id in (select rowid from phrase_index where phrase_index match ?)')
                    result_rows=db.all(sql,'"'+text.replace('"','""')+'"')
                else:result_rows=db.all(sql)
                for li,body,at,sub in result_rows:hit(kind,body,sub+('  ·  '+clock(at) if kind!='Lecture' else ''),lambda li=li,t=at if kind!='Lecture' else None:self.play(li,t))
            if not count:result.append(lab('No matches. Try a shorter phrase.','dim'))
        entry.connect('search-changed',find);find();later(entry.grab_focus)
    def edit_mark(self,m):
        from cards import textarea
        w,b=self.dialog('Edit '+m['kind'].lower(),490)
        field,get=textarea(m['body'],160);b.append(field)
        def save():
            s=get()
            if not s:return
            self.store.do('update marks set body=? where id=?',s,m['id']);w.close()
            if self.page=='Player':self.player.show_panel('Notes')
            else:self.redraw()
        b.append(row(spacer(),btn('Cancel',w.close),btn('Save',save,None,'primary')));w.present()
    def history(self,base):
        def erase():self.store.do('delete from history');self.redraw()
        base.append(row(lab('Watch history','hero',True),btn('Clear history',lambda:self.confirm('Clear watch history?','Study time, progress and notes will be kept.','Clear',erase))))
        rows=self.store.all('''select l.id,l.name,c.title,h.at,h.pos from history h join lessons l on h.lesson=l.id join courses c on c.id=l.course
                     where not c.hidden and l.present order by h.at desc limit 500''')
        if not rows:base.append(lab('Lectures you play will appear here.','dim'))
        for i,name,course,tm,pos in rows:
            base.append(tile(row(grow(col(lab(name,'bold',True),lab(course,'small',True),gap=4)),lab(dt.datetime.fromtimestamp(tm).strftime('%d %b  ·  %H:%M'),'dim'),
                 lab(clock(pos),'pill'),ic('media-playback-start')),lambda i=i,t=pos:self.play(i,t)))
    def tracks(self,base):
        db=self.store;courses={r['id']:r for r in db.courses()}
        def new(s):
            key=db.do('insert into tracks(title) values(?)',s)
            self.redraw();self.track_editor(key)
        base.append(row(lab('Career tracks','hero',True),btn('New track',lambda:self.edit('New track',[('Track name','')],new,'Create'),'list-add','primary')))
        base.append(lab('Group courses in study order. Each lecture counts once towards its track.','dim',True,True))
        rows=db.all('select * from tracks order by id desc')
        for track in rows:
            k=track['id']
            members=[courses[r[0]] for r in db.all('select course from members where track=? order by seq',k) if r[0] in courses]
            n=sum(c['n'] for c in members);count=sum(c['complete'] for c in members)
            panel=col(row(lab(track['title'],'title',True),lab(f'{count} / {n}   ·   {count/max(1,n):.0%}','tag'),ib('document-edit','Edit track',lambda k=k:self.track_editor(k))),
                       bar(count/max(n,1)),css='card')
            if not members:panel.append(btn('Choose courses',lambda k=k:self.track_editor(k)))
            for i,c in enumerate(members):
                panel.append(tile(row(lab(f'{i+1:02}','tag'),lab(course_label(c),'bold',True),lab(f"{c['complete']}/{c['n']}",'dim'),ic('go-next',16)),lambda li=c['id']:self.course_page(li),'flatrow'))
            base.append(panel)
    def track_editor(self,k):
        db=self.store;w,body=self.dialog('Edit track',570,470)
        title=Gtk.Entry(text=db.one('select title from tracks where id=?',k)[0]);body.append(title)
        courses={c['id']:course_label(c) for c in db.courses()}
        chosen=[r[0] for r in db.all('select course from members where track=? order by seq',k)]
        items=col();body.append(scrolled(items))
        def change(i,inc=0):
            if inc:
                a=chosen.index(i);b=a+inc
                if 0<=b<len(chosen):chosen[a],chosen[b]=chosen[b],chosen[a]
            elif i in chosen:chosen.remove(i)
            else:chosen.append(i)
            rebuild()
        def rebuild():
            clear(items)
            for i in chosen:
                items.append(row(lab(courses.get(i,'Unavailable course'),'bold',True),ib('go-up','Earlier',lambda i=i:change(i,-1)),ib('go-down','Later',lambda i=i:change(i,1)),
                          ib('list-remove','Remove from track',lambda i=i:change(i)),css='callout'))
            items.append(lab('Available courses','dim'))
            for i,t in courses.items():
                if i not in chosen:items.append(row(lab(t,'bold',True),ib('list-add','Add to track',lambda i=i:change(i),'soft')))
        def save():
            if not title.get_text().strip():return
            with db.db:
                db.db.execute('update tracks set title=? where id=?',(title.get_text().strip(),k))
                db.db.execute('delete from members where track=?',(k,))
                db.db.executemany('insert into members values(?,?,?)',[(k,c,n) for n,c in enumerate(chosen)])
            w.close();self.redraw()
        def erase():db.do('delete from tracks where id=?',k);w.close();self.redraw()
        rebuild()
        body.append(row(btn('Delete track',lambda:self.confirm('Delete track?','Courses and progress will be kept.','Delete',erase),None,'danger'),spacer(),btn('Cancel',w.close),btn('Save',save,None,'primary')))
        w.present()
    def storage(self):
        w,b=self.dialog('Local storage',520)
        db=self.store
        size=sum(f.stat().st_size for f in db.path.parent.glob('library.sqlite*') if f.exists())
        b.append(lab(f'{size/1024**2:.2f} MB   ·   CourseFlow data','title'))
        b.append(lab('Your videos stay in their original folders. Each subtitle file can have a searchable index in the local database.','dim',True,True))
        count=db.one('select count(*) from captions')[0]
        def setting(v):
            def write():
                db.set('index',v)
                if v:
                    db.do("update files set stamp='' where kind='sub' and not attached")
                    for r in db.all("select * from files where attached and kind='sub'"):
                        p=Path(r['path'])
                        if p.is_file():
                            db.do("update files set stamp='' where id=?",r['id']);db.attach(r['course'],r['lesson'],r['section'],p)
                    self.scan(True)
                else:db.do('delete from captions')
                w.close()
            if self.scanning:self.toast('Wait for the folder scan to finish.');w.close();return
            write()
        b.append(row(lab(f'Subtitle search   ·   {count:,} lines',None,True),toggle(db.get('index',True),setting)))
        b.append(lab('Turning subtitle search off removes its index, including the transcript view. Turn it back on to rebuild.','dim',True,True))
        def compact():
            if self.scanning:self.toast('Wait for the folder scan to finish.');w.close();return
            try:
                db.db.execute('vacuum');db.db.execute('pragma wal_checkpoint(truncate)');self.toast('Database compacted')
            except Exception as ex:self.toast(str(ex))
            w.close()
        b.append(btn('Compact database',compact))
        b.append(btn('Show data folder',lambda:self.launch(db.path.parent)));w.present()
