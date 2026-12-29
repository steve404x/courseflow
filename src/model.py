# SPDX-License-Identifier: MIT OR GPL-3.0-only
"""Local course index and non-overlapping video coverage."""
from pathlib import Path
import os, sqlite3, json, re, time, subprocess, html, math, hashlib, datetime as dt
from collections import defaultdict
VIDEO=set('mp4 m4v avi mkv mov webm ts m2ts flv wmv mpg mpeg ogv 3gp mts vob asf f4v mpeg4 mk3d'.split())
SUB=set('srt vtt ass ssa'.split())
IMAGE=set('jpg png jpeg webp'.split())
def ext(p):return Path(p).suffix.lower()[1:]
def natural(s):return [int(v) if v.isdigit() else v.casefold() for v in re.split(r'(\d+)',str(s))]
def title(s):
    stripped=re.sub(r'^\s*(?:(?:lesson|lecture|section|chapter)\s*)?\d+(?:[.-]\d+)*[ \t_\-.)]+','',s,flags=re.I)
    return (stripped.strip() or s).replace('_',' ')
# Keep the on-disk sequence independent of editable titles and watch history.
NUMBER=re.compile(r'^\s*(?:(?:lesson|lecture|section|chapter|module)\s*)?(\d+(?:[.-]\d+)*)',re.I)
def folder_key(name):
    match=NUMBER.match(name)
    seq=tuple(map(int,re.split('[.-]',match[1]))) if match else ()
    return (not seq,seq,natural(name.strip()),name)
def course_key(course):
    path=Path(course['path'])
    if NUMBER.match(path.name):
        # Never interleave chapter 1 of two unrelated master folders.
        return (0,natural(path.parent),str(path.parent),folder_key(path.name))
    return (1,-course['recent'],natural(course['title']),str(path))
def course_label(course):
    name=Path(course['path']).name
    saved=course['title']
    prefix=NUMBER.match(name)
    if not prefix:return saved
    if saved==title(name):return name.replace('_',' ')
    custom=NUMBER.match(saved)
    if custom and custom[1]==prefix[1]:return saved
    return f'{prefix[1]}. {saved}'
def section_key(section):
    return tuple(folder_key(part) for part in section.split(' / ')) if section else ()
def clock(t):
    m,s=divmod(max(0,int(t)),60)
    return f'{m//60}:{m%60:02}:{s:02}' if m>=60 else f'{m}:{s:02}'
def span(s):
    m=int(s//60)
    return f'{m//60}h {m%60:02}m' if m>=60 else f'{m}m' if m or not s else f'{int(s)}s'
def merge(spans,start,end,duration):
    start=max(0,start);end=min(duration,end)
    if end<=start:return spans
    out=[]
    for a,b in sorted([*spans,[start,end]]):
        if out and a<=out[-1][1]:out[-1][1]=max(out[-1][1],b)
        else:out.append([a,b])
    return out
def covered(spans):return sum(b-a for a,b in spans)

class Tracker:
    """Record media intervals only between contiguous, playing samples."""
    def __init__(self,spans=None):
        self.spans=spans or []
        self.prev=None
        self.elapsed=0.
    def gap(self):self.prev=None
    def sample(self,now,pos,duration,rate):
        if self.prev:
            then,before=self.prev
            dt=now-then;step=pos-before
            if 0<dt<=2.5 and 0<step<=dt*rate+.23 and duration>0:
                self.spans=merge(self.spans,before,pos,duration)
                self.elapsed+=min(dt,step/rate)
        self.prev=(now,pos)

def timecode(s):
    val=0.
    for i in s.replace(',','.').split(':'):val=val*60+float(i)
    return val

def subtitles(data):
    try:text=data.decode('utf-8-sig')
    except UnicodeError:text=data.decode('utf-16' if data[:2] in (b'\xff\xfe',b'\xfe\xff') else 'cp1252','replace')
    def clean(s):return html.unescape(re.sub(r'<[^>]*>|\{\\[^}]*\}','',s.replace(r'\N',' '))).strip()
    for chunk in re.split(r'\n[ \t]*\n',text.replace('\r','')):
        m=re.search(r'([0-9:.]+[,.]\d+)\s*-->\s*([0-9:.]+[,.]\d+).*\n([\s\S]+)',chunk)
        if m:
            try:
                body=clean(' '.join(m[3].splitlines()))
                if body:yield (timecode(m[1]),timecode(m[2]),body)
            except ValueError:pass
    for m in re.finditer(r'^Dialogue:[^,]*,([^,]+),([^,]+),(?:[^,]*,){6}(.+)$',text,re.M):
        try:yield(timecode(m[1]),timecode(m[2]),clean(m[3]))
        except ValueError:pass

def is_video(p):
    if ext(p)!='ts':return ext(p) in VIDEO
    # Distinguish MPEG transport streams from TypeScript.
    try:
        with p.open('rb') as f:head=f.read(1024)
        return any(head[offset:offset+188*4:188]==b'G'*4 for offset in range(188))
    except OSError:return False
def fingerprint(p):
    try:
        size=p.stat().st_size
        h=hashlib.sha256(str(size).encode())
        with p.open('rb') as f:
            for offset in (0,size//2,max(0,size-65536)):
                f.seek(offset);h.update(f.read(65536))
        return h.hexdigest()
    except OSError:return None

def probe(p):
    try:
        raw=subprocess.run(['ffprobe','-protocol_whitelist','file','-v','error','-show_entries','format=duration:chapter=start_time:chapter_tags=title:stream=codec_type,codec_name,width,height','-of','json',str(p)],capture_output=True,timeout=18,check=True,**({'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {}))
        media=json.loads(raw.stdout)
        dur=float(media.get('format',{}).get('duration',0))
        chapters=[[float(c['start_time']),c.get('tags',{}).get('title',f'Chapter {i+1}')] for i,c in enumerate(media.get('chapters',[]))]
        return dur if math.isfinite(dur) and dur>0 else 0,chapters,media.get('streams',[])
    except (OSError,ValueError,KeyError,subprocess.SubprocessError):return 0,[],[]

SCHEMA="""
pragma foreign_keys=on;
pragma journal_mode=wal;
create table if not exists prefs(k text primary key,v text);
create table if not exists sources(path text primary key, master integer);
create table if not exists courses(
 id integer primary key autoincrement, path text unique, title text, fav integer default 0,
 tags text default '', cover text default '', mode text default 'Standard', pane integer default 0,
 hidden integer default 0, last integer default 0, speed real default 0,
 audio integer default 0, cc integer default 1, subpref text default '');
create table if not exists lessons(
 id integer primary key autoincrement, course integer references courses on delete cascade, path text unique,
 section text, name text, ord integer, custom integer, present integer default 1,
 signature text, stamp text, duration real default 0, pos real default 0, spans text default '[]', seen real default 0,
 done integer default 0, completed_on text, manual integer, last real default 0, chapters text default '[]',
 streams text default '[]', sub text default '', audio integer default -1);
create trigger if not exists completed_change after update of done on lessons
when OLD.done!=NEW.done begin
 update lessons set completed_on=case when NEW.done=1 then date('now','localtime') else null end where id=NEW.id;
end;
create index if not exists bycourse on lessons(course,present,ord);
create table if not exists files(
 id integer primary key, course integer references courses on delete cascade,
 lesson integer references lessons on delete cascade, section text, path text, kind text,
 done integer default 0, stamp text, attached integer default 0, unique(course,path,lesson));
create index if not exists content_id on lessons(signature);
create table if not exists tracks(id integer primary key,title text);
create table if not exists members(track integer references tracks on delete cascade, course integer references courses on delete cascade,seq integer,primary key(track,course));
create table if not exists captions(
 id integer primary key, file integer references files on delete cascade, at real, finish real, body text);
create index if not exists byfile on captions(file,at);
create table if not exists marks(id integer primary key,lesson integer references lessons on delete cascade,
 at real,body text,kind text,created real);
create table if not exists activity(day text,lesson integer references lessons on delete cascade,secs real,primary key(day,lesson));
create table if not exists history(id integer primary key,lesson integer references lessons on delete cascade,at real,pos real);
"""
from learning import Learning,EXTRA
class DB(Learning):
    def __init__(self,path):
        self.path=path
        self.db=sqlite3.connect(path,timeout=8)
        self.db.row_factory=sqlite3.Row
        self.db.executescript(SCHEMA+EXTRA)
        try:
            self.db.executescript("""
            create virtual table if not exists phrase_index using fts5(body,content='captions',content_rowid='rowid',tokenize='trigram');
            create trigger if not exists caption_insert after insert on captions begin
              insert into phrase_index(rowid,body) values(new.rowid,new.body);
            end;
            create trigger if not exists caption_delete after delete on captions begin
              insert into phrase_index(phrase_index,rowid,body) values('delete',old.rowid,old.body);
            end;
            """)
            self.fts=True
        except sqlite3.OperationalError:self.fts=False
    def all(self,q,*args):return self.db.execute(q,args).fetchall()
    def one(self,q,*args):return self.db.execute(q,args).fetchone()
    def do(self,q,*args):
        with self.db:return self.db.execute(q,args).lastrowid
    def get(self,k,d=None):
        r=self.one('select v from prefs where k=?',k)
        return json.loads(r[0]) if r else d
    def set(self,k,v):self.do('insert or replace into prefs values(?,?)',k,json.dumps(v))
    def courses(self):
        rows=self.all("""select c.*,count(l.id) n,coalesce(sum(l.done),0) complete,coalesce(sum(l.duration),0) duration,
            coalesce(sum(l.seen),0) seen,coalesce(sum(case when not l.done then max(l.duration-l.seen,0) else 0 end),0) remaining,
            coalesce(max(l.last),0) recent from courses c join lessons l on c.id=l.course where not c.hidden and l.present group by c.id""")
        return sorted(rows,key=course_key)
    def library_entries(self,courses):
        # Resource-only folders never count as courses or affect progress.
        parents={str(Path(c['path']).parent) for c in courses}
        parents.intersection_update(r[0] for r in self.all('select path from sources where master'))
        extras=[dict(id=None,path=p,title=Path(p).name.replace('_',' '),resources=n)
                for p,n in self.get('resource_folders',{}).items() if str(Path(p).parent) in parents]
        return sorted([*courses,*extras],key=course_key) if extras else courses
    def course(self,c):return self.one("select * from courses where id=?",c)
    def lesson(self,i):return self.one('select * from lessons where id=?',i)
    def lessons(self,c):
        rows=self.all('select * from lessons where course=? and present order by coalesce(custom,ord),ord',c)
        # A stable sort keeps manual lecture positions within each section.
        return sorted(rows,key=lambda row:section_key(row['section']))
    def resume(self,c):
        rows=self.lessons(c)
        if not rows:return None
        last=max(rows,key=lambda r:r['last'])
        if last['last'] and (not last['done'] or (last['manual'] is None and 0<last['pos']<last['duration']-2)):return last
        start=rows.index(last) if last['last'] else 0
        return next((r for r in rows[start:]+rows[:start] if not r['done']),rows[0])
    def mark(self,i,done):
        # A manual untick remains in force when a completed video is playing.
        self.do('update lessons set done=?,manual=case when ? or (duration>0 and seen>=.9*duration) then ? else null end where id=?',int(done),int(done),int(done),i)
    def progress(self,i,tracker,pos,duration,history=None):
        seen=covered(tracker.spans);today=dt.date.today().isoformat()
        with self.db:
            self.db.execute('''update lessons set pos=?,duration=?,spans=?,seen=?,done=coalesce(manual,?),last=? where id=?''',
                 (pos,duration,json.dumps(tracker.spans),seen,int(duration>0 and seen>=duration*.9),time.time(),i))
            if tracker.elapsed>0:
                self.db.execute('insert into activity values(?,?,?) on conflict(day,lesson) do update set secs=secs+excluded.secs',(today,i,tracker.elapsed))
            if history:self.db.execute('update history set pos=? where id=?',(pos,history))
        tracker.elapsed=0
    def reorder(self,c,i,move):
        items=self.lessons(c)
        a=next(j for j,r in enumerate(items) if r['id']==i);b=a+move
        if not 0<=b<len(items) or items[a]['section']!=items[b]['section']:return False
        items[a],items[b]=items[b],items[a]
        with self.db:self.db.executemany('update lessons set custom=? where id=?',[(n,r['id']) for n,r in enumerate(items)])
        return True
    def attach(self,c,l,section,p,automatic=False,stamp=None):
        k='sub' if ext(p) in SUB else 'asset'
        f=self.one("select * from files where course=? and lesson is ? and path=?",c,l,str(p))
        if not stamp:
            st=p.stat();stamp=f'{st.st_size}:{st.st_mtime_ns}'
        if f and f['stamp']==stamp:return f['id']
        rows=[]
        if k=='sub' and self.get('index',True):
            try:
                with p.open('rb') as stream:rows=list(subtitles(stream.read(12*1024*1024)))
            except OSError:pass
        with self.db:
            if f:
                key=f['id'];self.db.execute('update files set stamp=? where id=?',(stamp,key))
                self.db.execute('delete from captions where file=?',(key,))
            else:key=self.db.execute('insert into files(course,lesson,section,path,kind,stamp,attached) values(?,?,?,?,?,?,?)',
                 (c,l,section,str(p),k,stamp,int(not automatic))).lastrowid
            self.db.executemany("insert into captions(file,at,finish,body) values(?,?,?,?)",[(key,*v) for v in rows])
        return key
    def scan(self,explicit=(),refresh=False,stop=lambda:False,report=None,cache=None):
        changed=0;errors=[];roots={};extras={}
        for row in self.all('select * from sources order by master'):
            base=Path(row['path'])
            try:
                if row['master']:
                    for sub in sorted(base.iterdir(),key=lambda p:folder_key(p.name)):
                        if sub.is_dir() and not sub.is_symlink() and not sub.name.startswith('.'):roots[sub]=base
                else:roots[base]=base
            except OSError:errors.append(base.name)
        for root,base in roots.items():
            if stop():break
            c=self.one('select * from courses where path=?',str(root))
            if c and c['hidden'] and str(root) not in explicit:continue
            if not root.is_dir():errors.append(root.name);continue
            media=[];others=[];bydir=defaultdict(list);incomplete=[]
            for folder,dirs,files in os.walk(root,onerror=incomplete.append):
                if stop():return changed,errors
                dirs[:]=sorted([d for d in dirs if not d.startswith('.') and not (Path(folder)/d).is_symlink()],key=folder_key)
                part=Path(folder).relative_to(root)
                section=' / '.join(part.parts)
                if part.parts and (set(files)&{'package.json','pyproject.toml','Cargo.toml','pom.xml','go.mod','CMakeLists.txt'} or 'node_modules' in dirs) and not any(ext(f) in VIDEO-{'ts'} for f in files):
                    dirs[:]=[]
                    others.append((Path(folder),' / '.join(part.parts[:-1]),'project'));continue
                dirs[:]=[v for v in dirs if v not in {'node_modules','__pycache__','venv'}]
                for f in sorted(files,key=natural):
                    p=Path(folder)/f
                    if f.startswith('.') or p.is_symlink() or not p.is_file():continue
                    try:
                        st=p.stat();stamp=f'{st.st_size}:{st.st_mtime_ns}'
                    except OSError:continue
                    if is_video(p):media.append((p,section,stamp))
                    else:others.append((p,section,stamp))
            if not media:
                if c or str(root) in explicit:errors.append(root.name)
                elif root!=base and NUMBER.match(root.name) and not incomplete:
                    extras[str(root)]=len(others)
                continue
            if not c:
                cover=next((str(p) for p,sec,_ in others if not sec and ext(p) in IMAGE and p.stem.casefold() in ('thumbnail','cover','folder','poster')),'')
                key=self.do('insert into courses(path,title,cover,cc) values(?,?,?,?)',str(root),title(root.name),cover,int(self.get('showcc',True)))
            else:
                key=c['id']
                if c['hidden']:self.do('update courses set hidden=0 where id=?',key)
            old={r['path']:r for r in self.all('select * from lessons where course=?',key)}
            used=set();discovered=[]
            for index,(p,section,stamp) in enumerate(media):
                if stop():return changed,errors
                prev=old.get(str(p));name=title(p.stem)
                if not prev:
                    sig=fingerprint(p)
                    # Only reuse a unique missing file. Identical files still present stay separate.
                    missing=[r for r in self.all("select * from lessons where signature=?",sig) if not Path(r['path']).exists()] if sig else []
                    if len(missing)==1:
                        prev=missing[0]
                        self.do("update lessons set course=?,path=?,name=?,section=?,ord=?,present=1 where id=?",key,str(p),name,section,index,prev['id'])
                        self.do("update files set course=?,section=? where lesson=? and attached",key,section,prev['id'])
                        changed+=1
                if prev:
                    lid=prev['id']
                    if not prev['present'] or prev['ord']!=index:
                        self.do("update lessons set present=1,ord=? where id=?",index,lid);changed+=1
                else:
                    lid=self.do("""insert or ignore into lessons(course,path,section,name,ord) values(?,?,?,?,?)""",key,str(p),section,name,index)
                    rec=self.one('select course,id from lessons where path=?',str(p))
                    if rec['course']!=key:continue
                    lid=rec['id'];changed+=1
                used.add(lid);bydir[p.parent].append((p,lid))
                if not prev or prev['stamp']!=stamp or refresh and not prev['duration']:
                    discovered.append((p,lid,stamp))
                    self.do('update lessons set signature=? where id=?',fingerprint(p) if prev else sig,lid)
            if not incomplete:
                for prev in old.values():
                    if prev['present'] and prev['id'] not in used:
                        self.do('update lessons set present=0 where id=?',prev['id']);changed+=1
            if c and any(r['custom'] is not None for r in old.values()) and changed:
                groups=defaultdict(list)
                for r in self.all('select * from lessons where course=? and present order by ord',key):groups[r['section']].append(r)
                order=[r['id'] for group in groups.values() for r in sorted(group,key=lambda z:z['custom'] if z['custom'] is not None else 1e9)]
                with self.db:self.db.executemany('update lessons set custom=? where id=?',[(n,i) for n,i in enumerate(order)])
            assets=set()
            manual={x[0] for x in self.all("select path from files where course=? and attached",key)}
            for p,section,stamp in others:
                if stop():return changed,errors
                options=bydir[p.parent]
                stem=p.stem.casefold()
                matches=[(len(q.stem),i) for q,i in options if stem==q.stem.casefold() or stem.startswith(q.stem.casefold()+'.')]
                target=max(matches)[1] if matches else None
                if target is None:
                    n=re.match(r'\d+',p.name)
                    same=[i for q,i in options if n and re.match(r'\d+',q.name) and int(n[0])==int(re.match(r'\d+',q.name)[0])]
                    if len(same)==1:target=same[0]
                    elif ext(p) in SUB and len(options)==1:target=options[0][1]
                if not options and section:
                    section=next((s for s in (section.rpartition(' / ')[0],'') if s),'')
                if str(p) in manual:continue
                assets.add(self.attach(key,target,section,p,True,stamp))
            if not incomplete:
                for f in self.all('select id from files where course=? and not attached',key):
                    if f[0] not in assets:self.do('delete from files where id=?',f[0])
            for idx,(p,lid,stamp) in enumerate(discovered):
                if stop():return changed,errors
                if report:report(root.name,idx,len(discovered),p.name)
                if cache is not None:
                    if (str(p),stamp) not in cache:cache[(str(p),stamp)]=probe(p)
                    duration,chapters,streams=cache[(str(p),stamp)]
                else:duration,chapters,streams=probe(p)
                self.do('update lessons set duration=case when ?>0 then ? else duration end,stamp=?,chapters=?,streams=? where id=?',
                            duration,duration,stamp,json.dumps(chapters),json.dumps(streams),lid)
                changed+=1
        if not stop() and self.get('resource_folders',{})!=extras:
            self.set('resource_folders',extras)
            changed+=1
        return changed,errors
    def completions(self):
        return {dt.date.fromisoformat(day):n for day,n in self.all("""select completed_on,count(*) from lessons l join courses c on c.id=l.course where not c.hidden and l.present and l.done and completed_on is not null group by completed_on""")}
    def stats(self):
        daily=defaultdict(float);subjects=defaultdict(float)
        for row in self.all('''select day,c.id, sum(a.secs) total from activity a join lessons l on a.lesson=l.id
                               join courses c on c.id=l.course where not c.hidden group by day,c.id'''):
            daily[dt.date.fromisoformat(row[0])]+=row[2];subjects[row[1]]+=row[2]
        return daily,subjects

def periods(daily,mode,today=None):
    today=today or dt.date.today()
    def month(d,n):
        y,m=divmod(d.year*12+d.month-1+n,12)
        return dt.date(y,m+1,1)
    if mode==0:
        dates=[today-dt.timedelta(days=i) for i in range(13,-1,-1)]+[today+dt.timedelta(days=1)]
        fmt='%d %b'
    elif mode==1:
        m=today-dt.timedelta(days=today.weekday())
        dates=[m+dt.timedelta(days=7*i) for i in range(-11,2)];fmt='%d %b'
    elif mode==2:
        dates=[month(today,i) for i in range(-11,2)];fmt='%b'
    else:
        dates=[dt.date(y,1,1) for y in range(min(today.year-3,min((d.year for d in daily),default=today.year)),today.year+2)];fmt='%Y'
    return [(d.strftime(fmt),sum(v for day,v in daily.items() if d<=day<dates[i+1]),d,dates[i+1]) for i,d in enumerate(dates[:-1])]
