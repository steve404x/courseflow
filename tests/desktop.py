"""Native GTK integration test, on a private virtual display only."""
import tempfile,sys,os,subprocess,time,traceback,datetime as dt,random
from pathlib import Path
temp=tempfile.TemporaryDirectory()
os.environ['XDG_DATA_HOME']=temp.name
sys.path.insert(0,os.environ.get('CF_TEST_SRC',str(Path(__file__).resolve().parents[1]/'src')))
from courseflow import CourseFlow,GLib
from engine import Engine
from model import covered
Engine.test_audio=True
app=CourseFlow()
failed=True
if os.getenv('CF_BUILD'):sys.argv[1:]=[os.environ['CF_BUILD']+'/sample',os.environ['CF_BUILD']+'/screens']
dest=Path(sys.argv[2]).resolve()
def shot(name):
    if os.getenv('CF_BUILD'):
        (Path.home()/'screen').write_text('Test-'+name)
        return
    surface=app.win.get_surface()
    xid=str(surface.get_xid()) if hasattr(surface,'get_xid') and name not in ('mini','preview') else 'root'
    subprocess.run(['import','-window',xid,str(dest/(name+'.png'))],check=True)
def check():
    global failed
    db=app.store
    db.set('auto',False)
    app.preview_import([Path(sys.argv[1]).resolve()],True)
    from ui import Gtk
    yield
    w=next(w for w in Gtk.Window.get_toplevels() if w.get_title()=='Review import')
    button=w.get_child().get_last_child().get_last_child()
    while not button.get_sensitive():yield
    yield
    shot('preview')
    button.emit('clicked')
    yield
    while app.scanning:yield
    courses=db.courses();print([dict(x) for x in courses][:1],flush=True)
    assert len(courses)==3
    c=next(x for x in courses if x['title']=='Educational Psychology')
    rows=db.lessons(c['id']);print([(x['name'],x['duration']) for x in rows],flush=True)
    assert len(rows)==3 and rows[1]['name']=='Understanding development'
    assert db.one("select count(*) from captions")[0]==2
    assert len(db.all("select * from files where kind='asset'"))==1
    assert db.reorder(c['id'],rows[2]['id'],-1)
    assert db.lessons(c['id'])[1]['id']==rows[2]['id']
    db.reorder(c['id'],rows[2]['id'],1)
    lid=rows[0]['id']
    yield;yield
    app.toast_label.set_visible(False);yield;shot('library')
    app.course_page(c['id']);yield;yield;shot('course')
    app.play(lid);p=app.player
    for _ in range(25):
        if p.ready and p.position>1 or p.error:break
        yield
    print('player',p.position,p.ready,p.error,p.duration,flush=True)
    shot('player')
    assert p.ready and p.position>0 and not p.error
    p.pause();p.switch_cc(False);assert not p.cc_on;p.switch_cc(True)
    p.layout('Study');p.show_panel('Transcript');yield;yield;shot('transcript')
    p.show_panel('Resources');p.pdf(Path(p.files('asset')[0]['path']))
    yield;yield;shot('pdf')
    p.toggle_mini();yield;yield;shot('mini');p.toggle_mini()
    p.layout('Cinema');p.seek(p.duration-1.35);yield;yield
    p.toggle_play()
    for _ in range(15):
        if p.ended:break
        yield
    p.pause()
    print('skip',p.track.spans,db.lesson(lid)['done'],flush=True)
    assert not db.lesson(lid)['done'] and covered(p.track.spans)<5
    p.maincheck.set_active(True);assert db.lesson(lid)['done']
    p.maincheck.set_active(False);assert not db.lesson(lid)['done']
    p.layout('Standard');p.seek(0);yield;yield;p.speed(2);yield;yield;p.toggle_play()
    for _ in range(35):
        if p.ended:break
        yield
    print('completion',p.position,p.duration,p.track.spans,p.error,db.lesson(lid)['done'],flush=True)
    assert db.lesson(lid)['done'] and db.lesson(lid)['manual'] is None and p.maincheck.get_active()
    app.play(rows[1]['id'])
    for _ in range(25):
        if p.ready and p.position>1 or p.error:break
        yield
    print('MP4',p.position,p.duration,p.error,flush=True);shot('mp4')
    assert p.ready and p.position>0 and not p.error
    p.pause();pos=p.position
    if app.uds_nav and app.uds_nav.ready:
        app.uds_nav.view.evaluate_javascript("document.querySelector('.sideNav[aria-label=Library]').click()",-1,None,None,None,None,None)
        for _ in range(15):
            if app.page=='Library':break
            yield
        assert app.page=='Library' and app.player is None
    else:app.go('Library')
    yield;yield
    app.play(rows[1]['id'])
    for _ in range(18):
        if p!=app.player and app.player.ready and not app.player.seeking:break
        yield
    p=app.player;p.pause();print('Resume',pos,p.position,flush=True);assert p.position>=pos-.2
    p.fullscreen();yield;yield;assert not app.sidebar.get_visible() and not app.top.get_visible() and not p.foot.get_visible();shot('full');p.fullscreen();assert app.sidebar.get_visible() and app.top.get_visible() and p.foot.get_visible()
    app.go('Search');app.query='active recall';app.redraw();yield;yield;shot('search')
    app.go('Settings');yield;yield;shot('settings')
    app.go('History');yield;yield;shot('history')
    db.do("insert into marks(lesson,at,body,kind,created) values(?,?,?,?,?)",lid,3,"Check notes","Note",time.time());app.go('Notebook');yield;yield
    rng=random.Random(65)
    for i in range(365):
        if i<14 or rng.random()>.32:
            val=[42,72,49,32,70,86,12,54,26,62,83,96,60,35][i] if i<14 else rng.randrange(8,105)
            d=(dt.date.today()-dt.timedelta(days=i)).isoformat()
            rid=db.lessons(courses[i%3]['id'])[0]['id']
            db.do('insert or replace into activity values(?,?,?)',d,rid,60*val)
    for i in range(134):
        course=courses[i%3]['id'];done=int(i<97)
        db.do('insert into lessons(course,name,path,ord,section,duration,done,completed_on) values(?,?,?,?,?,?,?,?)',course,'Demo '+str(i),'/sample/'+str(i),i+5,'Sample',rng.randrange(850,1340),done,(dt.date.today()-dt.timedelta(days=rng.randrange(0,22))).isoformat() if done else None)
    app.toast_label.set_visible(False);app.go('Overview');yield;yield;shot('overview')
    db.set('metric',1);app.redraw();yield;yield;shot('metric')
    db.set('metric',0);db.set('mode',0)
    from ui import set_theme
    set_theme(app);app.redraw();yield;yield;shot('light')
    from appearance import NAMES
    for theme in NAMES:
        db.set('glassTheme',theme)
        set_theme(app)
        app.redraw()
    yield;yield
    print('All desktop checks passed',flush=True);failed=False
steps=check()
def tick():
    try:next(steps);return True
    except StopIteration:pass
    except BaseException:traceback.print_exc()
    app.close_app();return False
GLib.timeout_add(280,tick)
app.run(['courseflow'])
if failed:raise SystemExit(1)
