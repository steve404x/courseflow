"""Actual GTK4/WebKit6 UI bridge integration, backed by a private SQLite DB."""
import os,sys,tempfile,time,traceback,json
from pathlib import Path
tmp=tempfile.TemporaryDirectory()
os.environ['XDG_DATA_HOME']=tmp.name
os.environ['XDG_CONFIG_HOME']=tmp.name
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from courseflow import CourseFlow,NAV
from ui import *
from appearance import DEFAULTS,NAMES,values,encode
from model import DB
import uds_panel
app=CourseFlow()
passed=False
def wait(predicate,seconds=20):
    end=time.monotonic()+seconds
    while not predicate():
        assert time.monotonic()<end,'Timed out waiting for UDS host'
        yield
def js(p,code):
    p.view.evaluate_javascript(code,-1,None,None,None,None,None)
def shot(name):
    if os.getenv('SHOTS'):
        import subprocess
        # The display is private and only contains the test application.
        subprocess.run(['import','-window','root',str(Path(os.environ['SHOTS'])/(name+'.png'))],check=True,timeout=12)
def run():
    global passed
    yield from wait(lambda:app.win and app.win.get_visible())
    for weight in ('Normal','Bold'):
        assert renderable_face(app.win.get_pango_context(),Pango.FontDescription.from_string('Sans '+weight+' 14'))
    yield from wait(lambda:app.uds_nav and app.uds_nav.ready)
    nav=app.uds_nav
    print('Native rail ready',nav.view.get_width(),flush=True)
    yield from wait(lambda:nav.view.get_width()>0)
    assert 65<=nav.view.get_width()<=100
    # Check every actual route through the production bridge.
    for name,_ in NAV[1:]:
        js(nav,'document.querySelector('+json.dumps('.sideNav[aria-label="'+name+'"]')+').click()')
        yield from wait(lambda:app.page==name)
        for _ in range(2):yield
        assert app.main.get_visible_child()
        shot('route-'+name)
    yield from wait(lambda:app.uds_settings and app.uds_settings.ready)
    panel=app.uds_settings
    for _ in range(4):yield
    js(panel,'document.querySelector("[data-theme-select=lavender]").click();document.querySelector("[data-mode-select=dark]").click()')
    yield from wait(lambda:app.store.get('glassTheme')=='Lavender' and app.store.get('mode')==1)
    js(panel,'let r=document.querySelectorAll("input[type=range]"); [24,57,89,31].forEach((v,i)=>{r[i].value=v;r[i].dispatchEvent(new Event("input"))})')
    yield from wait(lambda:app.store.get('colorIntensity')==24 and app.store.get('glassIntensity')==57 and app.store.get('reflectionIntensity')==89 and app.store.get('shadowIntensity')==31)
    js(panel,'document.querySelector("input[role=switch]").click()')
    yield from wait(lambda:app.store.get('auto') is False)
    assert app.uds_settings is panel
    for _ in range(5):yield
    shot('settings-dark')
    js(nav,'document.querySelector(".rail-toggle").click()')
    yield from wait(lambda:app.store.get('expanded') is True)
    for _ in range(3):yield
    assert nav.view.get_width()>=190
    shot('expanded')
    app.go('Overview')
    for _ in range(4):yield
    shot('overview-dark')
    app.go('Settings');yield from wait(lambda:app.uds_settings and app.uds_settings.ready)
    panel=app.uds_settings
    js(panel,'document.querySelector("[data-mode-select=light]").click()')
    yield from wait(lambda:app.store.get('mode')==0)
    for _ in range(4):yield
    shot('settings-light')
    # Theme file compatibility and persistence remain in original handlers.
    theme=Path(tmp.name)/'test-theme.json';theme.write_bytes(encode(**dict(DEFAULTS,glassTheme='Snow White',mode=0,colorIntensity=60)))
    app.choose=lambda title,callback,**kwargs:callback(theme)
    js(panel,'[...document.querySelectorAll("button")].find(b=>b.textContent==="Import").click()')
    yield from wait(lambda:app.store.get('glassTheme')=='Snow White')
    assert app.store.get('colorIntensity')==60
    app.choose=lambda title,callback,**kwargs:callback(Path(tmp.name)/'exported.json')
    js(panel,'[...document.querySelectorAll("button")].find(b=>b.textContent==="Export").click()')
    yield from wait(lambda:(Path(tmp.name)/'exported.json').exists())
    from appearance import decode
    assert decode((Path(tmp.name)/'exported.json').read_bytes())==values(app.store)
    js(panel,'[...document.querySelectorAll("button")].find(b=>b.textContent==="Reset").click()')
    yield from wait(lambda:values(app.store)==DEFAULTS)
    db=DB(app.store.path);assert values(db)==DEFAULTS and db.get('auto') is False and db.get('expanded') is True;db.db.close()
    assert not app.uds_nav_failed and not app.uds_settings_failed
    print('Native GTK/WebKit: all 10 routes, SDK theme file import/export, palettes, mode, all sliders, settings, sidebar and font rendering passed',flush=True)
    passed=True
gen=run()
def step():
    try:next(gen);return True
    except StopIteration:pass
    except BaseException:traceback.print_exc()
    app.close_app();return False
GLib.timeout_add(180,step)
GLib.timeout_add_seconds(90,lambda:app.quit() or False)
app.run(['courseflow'])
if not passed:raise SystemExit(1)
