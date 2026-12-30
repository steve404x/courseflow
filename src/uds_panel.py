"""GTK4 host for the unmodified, local UDS 2.4.2 SDK.

No document/course data or file paths are passed to the WebView. Only the
existing appearance and settings fields and strictly allowlisted UI commands.
All persistence and media playback remain in the native application.
"""
import json
import os
from pathlib import Path
from ui import Gtk,Gdk,GLib,set_theme
import appearance
try:
    import gi
    gi.require_version('WebKit','6.0')
    from gi.repository import WebKit
except (ImportError,ValueError):
    WebKit=None

ROUTES=('Overview','Library','Planner','Tracks','Search','Notebook','Flashcards','Insights','History','Settings')
BOOL_SETTINGS={'auto':True,'exercises':True,'restore':True,'showcc':True,'hardware':True,'rescan':True}
SPEEDS=(.5,.75,1.,1.25,1.5,1.75,2.)
BASE=Path(__file__).resolve().parent/'uds'

def enabled():
    return os.name!='nt' and WebKit is not None and not os.environ.get('COURSEFLOW_NATIVE_UI')

def is_webview(widget):
    return WebKit is not None and isinstance(widget,WebKit.WebView)

def valid_appearance(key,value):
    if key=='glassTheme':return value in appearance.NAMES
    if key=='mode':return type(value) is int and 0<=value<=2
    return key in appearance.DEFAULTS and type(value) is int and 0<=value<=100

def valid_setting(key,value):
    if key in BOOL_SETTINGS:return type(value) is bool
    if key=='rate':return type(value) in (int,float) and value in SPEEDS
    if key=='name':return isinstance(value,str) and 0<len(value.strip())<=512
    return False

class Panel:
    def __init__(self,app,kind,failed):
        if not enabled():raise RuntimeError('WebKit unavailable')
        self.app,self.kind,self.failed=app,kind,failed
        self.ready=False;self.configured=False;self.dead=False;self.previous=None
        self.geometry=None;self.background=None;self.pending_route=None;self.route_timer=0
        self.uri=(BASE/'host.html').as_uri()+'?panel='+kind
        self.view=WebKit.WebView()
        self.view.set_hexpand(kind=='settings');self.view.set_vexpand(True)
        # Transparent WebKit surfaces can composite to solid white or black
        # on Wayland. Paint a guaranteed opaque SDK-coloured fallback before
        # the document loads; CSS paints the matching full-window gradient.
        self.sync_background()
        settings=self.view.get_settings()
        settings.set_enable_javascript(True)
        settings.set_allow_file_access_from_file_urls(True)
        settings.set_allow_universal_access_from_file_urls(False)
        settings.set_enable_html5_local_storage(False)
        settings.set_enable_page_cache(False)
        manager=self.view.get_user_content_manager()
        manager.register_script_message_handler('courseflow',None)
        manager.connect('script-message-received::courseflow',self.on_message)
        self.view.connect('decide-policy',self.policy)
        self.view.connect('load-failed',self.load_failed)
        self.view.connect('web-process-terminated',lambda *_:self.fail())
        self.view.connect('context-menu',lambda *_:True)
        self.view.connect('map',lambda *_:GLib.idle_add(self.sync_geometry))
        self.view.load_uri(self.uri)
        GLib.timeout_add_seconds(12,self.watchdog)
    def load_failed(self,*_):
        self.fail();return True
    def watchdog(self):
        if not self.ready or (self.kind=='settings' and not self.configured):self.fail()
        return False
    def fail(self):
        if not self.dead:
            self.dead=True
            if not self.app.closing:GLib.idle_add(self.failed,self)
    def policy(self,web,decision,kind):
        if kind==WebKit.PolicyDecisionType.NEW_WINDOW_ACTION:
            decision.ignore();return True
        if kind==WebKit.PolicyDecisionType.NAVIGATION_ACTION:
            if decision.get_navigation_action().get_request().get_uri()!=self.uri:
                decision.ignore();return True
        return False
    def sync_background(self):
        color=self.app.theme_material['mid']
        if color!=self.background:
            rgba=Gdk.RGBA();rgba.parse(color);self.view.set_background_color(rgba)
            self.background=color
    def sync_geometry(self):
        # CSS pixels are GTK logical pixels; place the same window-sized
        # gradient behind this pane at its actual position in the window.
        if not self.ready or self.dead or self.app.closing:return False
        target=self.view if self.view.get_mapped() else self.app.main if self.kind=='settings' else None
        if target is None or not target.get_mapped():return False
        ok,bounds=target.compute_bounds(self.app.win)
        if not ok:return False
        w,h=self.app.win.get_width(),self.app.win.get_height()
        if w<=0 or h<=0:return False
        geometry=(w,h,round(bounds.get_x(),2),round(bounds.get_y(),2))
        if geometry!=self.geometry:
            self.geometry=geometry
            self.view.evaluate_javascript('window.CourseFlowUI&&CourseFlowUI.setCanvas('+','.join(map(str,geometry))+')',-1,None,None,None,None,None)
        return False
    def queue_route(self,route):
        # Give the SDK indicator's first animation frame a chance to paint
        # before expensive native page construction; fast input coalesces.
        self.pending_route=route
        if self.route_timer:return
        def flush():
            self.route_timer=0;dest=self.pending_route;self.pending_route=None
            if not self.dead and not self.app.closing and self.app.uds_nav is self:self.app.go(dest)
            return False
        self.route_timer=GLib.timeout_add(18,flush)
    def configure(self,force=False):
        app=self.app
        if not self.dead and not app.closing:self.sync_background()
        if not self.ready or self.dead or app.closing:return
        db=app.store;look=appearance.values(db)
        data=dict(appearance=look,dark=app.dark,reduce=not Gtk.Settings.get_default().get_property('gtk-enable-animations'),
                  expanded=bool(db.get('expanded',False)),route='Library' if app.page in ('Course','Player') else app.page)
        if self.kind=='settings':
            data.update(settings={**{k:bool(db.get(k,v)) for k,v in BOOL_SETTINGS.items()},
                                  'name':db.get('name','Avanish'),'goal':db.get('goal',60),
                                  'rate':db.get('rate',1.)},version=app.release_version,release=app.release_date)
        script='window.CourseFlowUI&&CourseFlowUI.configure('+json.dumps(data)+')'
        self.sync_geometry()
        if not force and script==self.previous:return
        self.previous=script
        self.view.evaluate_javascript(script,-1,None,None,None,None,None)
    def on_message(self,manager,value):
        if self.dead or self.app.closing or self.view.get_uri()!=self.uri:return
        try:
            raw=value.to_string()
            if not raw or len(raw)>8192:return
            m=json.loads(raw)
            if type(m) is not dict:return
            op=m.get('action')
            if op=='ready':
                self.ready=True;self.configure(True);self.sync_geometry();return
            if not self.ready:return
            a=self.app
            if op=='geometry':self.sync_geometry();return
            if op=='configured' and self.kind=='settings':
                self.configured=True;a.settings_configured(self);return
            if self.kind=='nav' and getattr(a,'uds_nav',None) is self:
                if op=='navigate' and m.get('route') in ROUTES:self.queue_route(m['route'])
                elif op=='toggleRail':
                    a.store.set('expanded',not a.store.get('expanded',False));a.rail_update()
                elif op=='back' and not a.player and a.page!='Overview':a.go('Library' if a.page=='Course' else 'Overview')
                return
            if self.kind!='settings' or a.page!='Settings' or getattr(a,'uds_settings',None) is not self:return
            if op=='appearance':
                key,val=m.get('key'),m.get('value')
                if not isinstance(key,str) or not valid_appearance(key,val):return
                a.store.set(key,val)
                # Range drags remain in the same WebView. Coalesce the native
                # CSS repaint; don't send an older slider value back mid-drag.
                if key in ('mode','glassTheme'):
                    set_theme(a)
                    if key=='mode':self.configure(True)
                elif not getattr(a,'paint_pending',False):
                    a.paint_pending=True
                    def repaint():
                        a.paint_pending=False
                        if not a.closing:set_theme(a)
                        return False
                    GLib.timeout_add(36,repaint)
            elif op=='setting':
                key,val=m.get('key'),m.get('value')
                if isinstance(key,str) and valid_setting(key,val):a.store.set(key,val.strip() if key=='name' else val)
            elif op=='importTheme':a.uds_theme_file(False)
            elif op=='exportTheme':a.uds_theme_file(True)
            elif op=='resetTheme':
                a.store.set_many(appearance.DEFAULTS);set_theme(a);self.configure(True);a.toast('Appearance reset')
            elif op=='goal':a.edit_goal()
            elif op=='customize':a.customize()
            elif op=='storage':a.storage()
            elif op=='sources':a.sources()
            elif op=='backup':a.backup_database()
            elif op=='back':a.go('Overview')
        except (ValueError,KeyError,TypeError,AttributeError,RecursionError):
            return
