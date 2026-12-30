"""GTK/WebKit rendering regressions for the 2.2.1 host fixes (private DB)."""
import json,os,sys,tempfile,time,traceback
from pathlib import Path
tmp=tempfile.TemporaryDirectory()
os.environ['XDG_DATA_HOME']=tmp.name
os.environ['XDG_CONFIG_HOME']=tmp.name
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from courseflow import CourseFlow
from ui import Gtk,GLib,Gdk,set_theme
app=CourseFlow()
passed=False

def wait(predicate,seconds=15):
    end=time.monotonic()+seconds
    while not predicate():
        assert time.monotonic()<end,'Timed out waiting for rendering'
        yield

def js(panel,script):
    results=[]
    def finish(view,result,*_):
        try:results.append(json.loads(view.evaluate_javascript_finish(result).to_string()))
        except BaseException as exc:results.append(exc)
    panel.view.evaluate_javascript('JSON.stringify('+script+')',-1,None,None,None,finish,None)
    yield from wait(lambda:results)
    if isinstance(results[0],BaseException):raise results[0]
    return results[0]

def paint(panel):
    yield from wait(lambda:panel.geometry)
    report=yield from js(panel,"(()=>{const s=getComputedStyle(document.documentElement);return {gradient:s.backgroundImage,color:s.backgroundColor,tokens:['top','mid','end'].map(k=>s.getPropertyValue('--cf-bg-'+k).trim()),size:s.backgroundSize,position:s.backgroundPosition,configured:document.documentElement.dataset.cfConfigured}})()")
    assert report['configured']=='true' and report['gradient'].startswith('linear-gradient(164deg'),report
    for key,token in zip(('top','mid','end'),report['tokens']):
        a,b=Gdk.RGBA(),Gdk.RGBA()
        assert a.parse(token) and b.parse(app.theme_material[key])
        assert max(abs(getattr(a,c)-getattr(b,c)) for c in ('red','green','blue'))<.015,(key,token,app.theme_material[key])
    color=Gdk.RGBA()
    assert color.parse(report['color']) and color.alpha==1,report
    assert panel.view.get_background_color().alpha==1
    assert report['size']==f'{panel.geometry[0]}px {panel.geometry[1]}px',report
    assert report['position']!='0% 0%',report
    return report

def run():
    global passed
    yield from wait(lambda:app.win and app.win.get_visible())
    # Open cold, even if WebKit has not acknowledged its SDK theme yet.
    app.go('Settings')
    panel=app.uds_settings
    assert panel is not None
    if not panel.configured:
        assert app.main.get_visible_child()!=panel.view
    yield from wait(lambda:panel.configured and app.main.get_visible_child()==panel.view)
    assert app.main.get_transition_type()==Gtk.StackTransitionType.NONE
    yield from wait(lambda:app.uds_nav and app.uds_nav.ready)
    nav=app.uds_nav
    for mode in (1,0):
        app.store.set_many({'mode':mode,'glassTheme':'Ice Blue','colorIntensity':80})
        set_theme(app);panel.configure(True)
        for _ in range(12):yield
        yield from paint(panel)
        for _ in range(3):
            app.go('Overview')
            assert app.main.get_transition_type()==Gtk.StackTransitionType.NONE
            assert panel.view.get_parent()==app.main
            app.go('Settings')
            assert panel is app.uds_settings and panel.view==app.main.get_visible_child()
            assert app.main.get_transition_type()==Gtk.StackTransitionType.NONE
            yield
    # Animate actual allocated GTK widths in both directions, not just targets.
    for expanded,target in ((True,210),(False,76)):
        app.store.set('expanded',expanded)
        app.rail_update()
        widths=[]
        end=time.monotonic()+4
        while app.rail_tick or nav.view.get_width()!=target:
            assert time.monotonic()<end,widths
            widths.append(nav.view.get_width())
            yield
        assert any(76<w<210 for w in widths),widths
        print('Rail width samples:',widths,flush=True)
    # A route-only change must leave the SDK theme alone while advancing the
    # actual selector. No repeated theme refresh or rail rebuild.
    assert (yield from js(nav,"(()=>{window.themeCalls=0;let orig=AvanishTheme.apply;AvanishTheme.apply=function(...args){window.themeCalls++;return orig.apply(this,args)};return true})()"))
    for route in ('Planner','Library','Settings'):
        app.go(route)
        yield from wait(lambda:app.page==route)
        for _ in range(14):yield
        assert (yield from js(nav,"document.querySelector('.sideNav.active')?.getAttribute('aria-label')"))==route
        assert (yield from js(nav,'window.themeCalls'))==0
    assert (yield from js(nav,"getComputedStyle(document.querySelector('.uds-selector')).transitionDuration"))!='0s'
    yield from paint(panel)
    assert not app.uds_nav_failed and not app.uds_settings_failed
    passed=True
    print('Rendering regression: cold Settings, persistent WebView, no snapshot transitions, light/dark opaque SDK gradient and animated rail passed',flush=True)

gen=run()
def step():
    try:next(gen);return True
    except StopIteration:pass
    except BaseException:traceback.print_exc()
    app.close_app();return False
GLib.timeout_add(24,step)
GLib.timeout_add_seconds(90,lambda:app.quit() or False)
app.run(['courseflow'])
if not passed:raise SystemExit(1)
