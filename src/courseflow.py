#!/usr/bin/python3
import os,sys,sqlite3,shutil
from pathlib import Path
VERSION='2.2.1'
RELEASE_DATE='30 December 2026'
if __name__=='__main__' and '--version' in sys.argv:
    print('CourseFlow by Avanish '+VERSION);raise SystemExit
os.umask(0o077)
from ui import *
from dashboard import Dashboard
from model import DB
from library import Library
from look import Look
from plan import Planner
from cards import Flashcards
from insights import Insights
import uds_panel
NAV=[('Overview','user-home'),('Library','folder-videos'),('Planner','x-office-calendar'),('Tracks','view-list-ordered'),('Search','system-search'),('Notebook','user-bookmarks'),('Flashcards','view-paged'),('Insights','view-sort-ascending'),('History','preferences-system-time'),('Settings','preferences-system')]
ROOT=(Path(os.environ.get('LOCALAPPDATA', GLib.get_user_data_dir())) if os.name=='nt' else Path(GLib.get_user_data_dir()))/'avanish.courseflow'
class CourseFlow(Gtk.Application,Dialogs,Library,Dashboard,Look,Planner,Flashcards,Insights):
    def __init__(self):
        super().__init__(application_id=APP,flags=Gio.ApplicationFlags.HANDLES_OPEN)
        self.win=None;self.closing=False;self.page='Overview';self.player=None
        self.release_version=VERSION;self.release_date=RELEASE_DATE
        self.uds_nav=None;self.uds_settings=None;self.uds_nav_failed=False;self.uds_settings_failed=False
        self.rail_target=None;self.rail_tick=0;self.settings_waiting=None
        self.probes={};self.scanning=False;self.rescan=[];self.query='';self.filter=0;self.ordering=False;self.toast_no=0
    def do_activate(self):
        if self.win:self.win.present();return
        load_fonts()
        Gst.init(None)
        ROOT.mkdir(parents=True,exist_ok=True)
        self.store=DB(ROOT/'library.sqlite')
        self.win=style(Gtk.ApplicationWindow(application=self,title='CourseFlow by Avanish',default_width=1200,default_height=852),'cf','shell')
        if os.name=='nt':Gtk.IconTheme.get_for_display(self.win.get_display()).add_search_path(str(Path(__file__).resolve().parent))
        self.win.set_icon_name(APP)
        self.win.connect('close-request',self.close_app)
        self.css=Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(self.win.get_display(),self.css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION+1)
        set_theme(self)
        Adw.StyleManager.get_default().connect('notify::dark',self.system_changed)
        self.top=top=style(Gtk.HeaderBar(),'app-header');top.set_title_widget(Gtk.Box())
        self.win.set_titlebar(top)
        mark=Gtk.Image.new_from_file(str(Path(__file__).with_name(APP+'.svg')));mark.set_pixel_size(33)
        self.brand=row(mark,lab('CourseFlow','brand'),lab('by Avanish','small'),gap=7);top.pack_start(self.brand)
        self.busy=Gtk.Spinner(visible=False)
        top.pack_end(row(self.busy,ib('system-search','Search   Ctrl+K',lambda:self.go('Search')),
                          btn('Import',self.import_menu,'list-add','primary')))
        frame=row(gap=0);self.overlay=Gtk.Overlay();self.overlay.set_child(frame);self.win.set_child(self.overlay)
        self.sidebar=nav=col(gap=0)
        self.sidebar.set_vexpand(True)
        self.rail=col(css='rail',gap=2)
        self.native_sidebar=Gtk.ScrolledWindow(vexpand=True,hscrollbar_policy=Gtk.PolicyType.NEVER,propagate_natural_width=True)
        self.native_sidebar.set_child(self.rail)
        if uds_panel.enabled():
            try:
                self.uds_nav=uds_panel.Panel(self,'nav',self.nav_failed)
                nav.append(self.uds_nav.view)
            except (RuntimeError,GLib.Error,TypeError,AttributeError):self.uds_nav_failed=True
        if not self.uds_nav:nav.append(self.native_sidebar)
        frame.append(margins(nav,8,10))
        self.main=Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE,transition_duration=215,
                            hhomogeneous=False,vhomogeneous=False,hexpand=True,vexpand=True)
        frame.append(self.main)
        self.toast_label=style(Gtk.Label(visible=False,halign=CENTER,valign=Gtk.Align.END,wrap=True,max_width_chars=80),'toast')
        self.overlay.add_overlay(margins(self.toast_label,20,22))
        key=Gtk.EventControllerKey();key.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        key.connect('key-pressed',self.key);self.win.add_controller(key)
        drop=Gtk.DropTarget.new(Gdk.FileList,Gdk.DragAction.COPY)
        drop.connect('drop',lambda w,value,x,y:self.drop(value.get_files()))
        self.win.add_controller(drop)
        self.go('Overview');self.win.present()
        if uds_panel.enabled():GLib.idle_add(self.prewarm_settings)
        self.scan();GLib.timeout_add_seconds(45,self.scan)
    def do_open(self,files,n,hint):self.do_activate();self.drop(files)
    def drop(self,files):
        paths=[Path(f.get_path()) for f in files if f.get_path()]
        if paths:self.import_menu(paths);return True
        return False
    def key(self,w,key,code,state):
        ctrl=state&Gdk.ModifierType.CONTROL_MASK
        if ctrl and key in (Gdk.KEY_k,Gdk.KEY_K):self.go('Search');return True
        if ctrl and key==Gdk.KEY_o:self.import_menu();return True
        if isinstance(self.win.get_focus(),(Gtk.TextView,Gtk.Text,Gtk.Entry)):
            if key==Gdk.KEY_Escape:self.main.grab_focus();self.win.set_focus(None);return True
            return False
        # Let WebKit handle its own native input, menus and the SDK selector.
        focus=self.win.get_focus()
        for panel in (self.uds_settings,self.uds_nav):
            if panel and focus and (focus==panel.view or focus.is_ancestor(panel.view)):
                if key==Gdk.KEY_Escape or not self.player or key in (Gdk.KEY_Up,Gdk.KEY_Down,Gdk.KEY_Home,Gdk.KEY_End):return False
        if self.player:return self.player.key(key,state)
        if key==Gdk.KEY_Escape and self.page!='Overview':self.go('Library' if self.page=='Course' else 'Overview');return True
        return False
    def close_app(self,*_):
        self.closing=True
        if self.player:self.player.close();self.player=None
        self.store.db.close();self.quit();return False
    def nav_failed(self,panel):
        if self.closing or self.uds_nav is not panel:return False
        self.uds_nav=None;self.uds_nav_failed=True
        if panel.view.get_parent()==self.sidebar:self.sidebar.remove(panel.view)
        self.sidebar.append(self.native_sidebar);self.rail_update()
        return False
    def prewarm_settings(self):
        # Keep one Settings document for the session, including when the
        # Gtk.Stack displays a native page. Never present it mid-load.
        if self.closing or self.uds_settings or self.uds_settings_failed or not uds_panel.enabled():return False
        try:
            self.uds_settings=uds_panel.Panel(self,'settings',self.settings_failed)
            self.main.add_child(self.uds_settings.view)
        except (RuntimeError,GLib.Error,TypeError,AttributeError):
            self.uds_settings=None;self.uds_settings_failed=True
        return False
    def settings_failed(self,panel):
        if self.closing or self.uds_settings is not panel:return False
        self.uds_settings=None;self.uds_settings_failed=True;self.settings_waiting=None
        if self.page=='Settings':self.redraw(True)
        if panel.view.get_parent()==self.main and self.main.get_visible_child()!=panel.view:self.main.remove(panel.view)
        return False
    def settings_configured(self,panel):
        if self.closing or self.page!='Settings' or self.uds_settings is not panel:return
        if self.main.get_visible_child()!=panel.view:self.swap(panel.view)
        self.settings_waiting=None
        panel.sync_geometry()
    def set_rail_width(self,target):
        # Native host width follows the same 190ms selector cadence as UDS.
        # Fixed SDK button heights keep the marker stable during the resize.
        if target==self.rail_target:return
        self.rail_target=target
        if self.rail_tick:
            self.sidebar.remove_tick_callback(self.rail_tick);self.rail_tick=0
        start=self.sidebar.get_width()
        motion=Gtk.Settings.get_default().get_property('gtk-enable-animations')
        if not self.uds_nav or not self.sidebar.get_mapped() or start<=0 or not motion:
            self.sidebar.set_size_request(target,-1);return
        began=None
        def tick(widget,clock):
            nonlocal began
            now=clock.get_frame_time()
            if began is None:began=now
            t=min(1.,(now-began)/190000.)
            # Cubic-bezier(.2,.75,.25,1), the SDK's --ease token, evaluated
            # as a function of elapsed time rather than Bezier parameter.
            lo,hi=0.,1.
            for _ in range(12):
                u=(lo+hi)/2
                x=3*(1-u)**2*u*.2+3*(1-u)*u*u*.25+u**3
                if x<t:lo=u
                else:hi=u
            u=(lo+hi)/2;ease=3*(1-u)**2*u*.75+3*(1-u)*u*u+u**3
            widget.set_size_request(target if t>=1 else round(start+(target-start)*ease),-1)
            if t>=1:self.rail_tick=0;return False
            return True
        self.rail_tick=self.sidebar.add_tick_callback(tick)
    def rail_update(self):
        small=not self.store.get('expanded',False)
        self.set_rail_width((76 if self.uds_nav else 94) if small else 210)
        if self.uds_nav:
            self.uds_nav.configure()
            return
        clear(self.rail)
        def change():self.store.set('expanded',small);self.rail_update()
        self.rail.append(ib('sidebar-show','Expand or collapse sidebar',change,'nav'))
        items=[]
        for name,icon in NAV:
            if name=='Settings':self.rail.append(Gtk.Box(vexpand=True))
            active=name==self.page or self.page in ('Course','Player') and name=='Library'
            b=btn('' if small else name,lambda name=name:self.go(name),icon,'navactive' if active else 'nav',name)
            if not small:b.get_child().set_halign(Gtk.Align.START)
            if small:dock_label(b,icon,name,active,vertical=True)
            items.append((name,b));self.rail.append(b)
        active_name='Library' if self.page in ('Course','Player') else self.page
        drag_select(self.rail,items,active_name,self.go,vertical=True)
    def go(self,name):
        if self.player:
            old=self.player;self.player=None;old.close()
        order=[k for k,_ in NAV]
        old=self.page
        self.main.set_transition_type(slide_type('Library' if old in ('Course','Player') else old,'Library' if name in ('Course','Player') else name,order,vertical=True))
        if name!='Settings':self.settings_waiting=None
        self.page=name;self.rail_update();self.redraw(True)
    def redraw(self,reset=False):
        if self.page=='Player' or self.closing:return
        if not reset:self.main.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        if self.page=='Settings' and uds_panel.enabled() and not self.uds_settings_failed:
            self.prewarm_settings()
            panel=self.uds_settings
            if panel:
                panel.configure()
                if panel.configured:
                    self.settings_configured(panel);return
                # The cold-load case still has the native theme, never an
                # unpainted WebKit surface. Normally the prewarmed panel is
                # configured before the first click.
                if self.settings_waiting is not self.main.get_visible_child():
                    spinner=Gtk.Spinner(spinning=True)
                    placeholder=col(lab('Settings','hero'),row(spinner,lab('Loading settings…','dim')),css='page')
                    self.settings_waiting=scrolled(clamp(placeholder,1190))
                    self.swap(self.settings_waiting)
                return
        current=self.main.get_visible_child();offset=0
        if not reset and isinstance(current,Gtk.ScrolledWindow):offset=current.get_vadjustment().get_value()
        base=col(css='page',gap=16)
        {'Overview':self.dashboard,'Library':self.library,'Course':self.course,'Settings':self.settings,
        'History':self.history,'Tracks':self.tracks,'Search':self.search,'Planner':self.planner,'Flashcards':self.flashcards,'Insights':self.insights,'Notebook':self.marks}[self.page](base)
        scroll=scrolled(clamp(base,1190));self.swap(scroll)
        if offset:GLib.timeout_add(60,lambda:scroll.get_vadjustment().set_value(offset) or False)
    def swap(self,new):
        old=self.main.get_visible_child()
        if new==old:return
        panel=self.uds_settings
        # Gtk.Stack animates by snapshotting pages. A WebKit DMA-BUF surface
        # may be black in that snapshot on Fedora/Wayland. Only the native
        # pages use GTK transitions; the persistent SDK document has a live
        # viewport and is never captured by an animated page transition.
        if uds_panel.is_webview(old) or uds_panel.is_webview(new):
            self.main.set_transition_type(Gtk.StackTransitionType.NONE)
            if new.get_parent()!=self.main:self.main.add_child(new)
            self.main.set_visible_child(new)
            if old and (not panel or old!=panel.view) and old.get_parent()==self.main:self.main.remove(old)
            if panel and new==panel.view:GLib.idle_add(panel.sync_geometry)
            return
        swap_stack(self.main,new)
    def play(self,i,at=None):
        from player import Player
        rec=self.store.lesson(i)
        if not rec or not Path(rec['path']).is_file():self.toast('Video unavailable. Reconnect the drive and rescan the folder.');return
        if self.player:self.player.load(i,at);return
        self.main.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.settings_waiting=None;self.current=rec['course'];self.page='Player';self.rail_update()
        self.player=Player(self);self.swap(self.player.root);self.player.load(i,at)
    def settings(self,base):
        db=self.store
        def name(s):db.set('name',s);self.redraw()
        base.append(lab('Settings','hero'))
        base.append(row(lab('Display name','bold',True),btn(db.get('name','Avanish'),lambda:self.edit('Display name',[('Name',db.get('name','Avanish'))],name),'document-edit'),css='card'))
        self.appearance(base)
        base.append(row(lab('Study dashboard','title',True),btn(str(db.get('goal',60))+' min daily',self.edit_goal),btn('Customise',self.customize),css='card'))
        opts=col(lab('Playback','title'),css='card')
        for k,v,d in [('auto','Play next lecture automatically',True),('exercises','Pause for unreviewed lecture resources',True),('restore','Resume where I left off',True),('showcc','Enable captions on new courses',True),('hardware','Allow hardware decoding',True)]:
            opts.append(row(lab(v,None,True),toggle(db.get(k,d),lambda v,k=k:db.set(k,v))))
        speeds=[.5,.75,1.,1.25,1.5,1.75,2.]
        opts.append(row(lab('Default playback speed',None,True),choice([f'{x:g}×' for x in speeds],speeds.index(db.get('rate',1.)),lambda i:db.set('rate',speeds[i]))))
        opts.append(row(lab('Rescan watched folders every 45 seconds',None,True),toggle(db.get('rescan',True),lambda x:db.set('rescan',x))))
        opts.append(lab('Completion requires 90% unique coverage. A manual tick leaves viewing time unchanged.','dim',True,True));base.append(opts)
        base.append(row(lab('Local data','title',True),btn('Storage',self.storage),btn('Watched folders',self.sources),
                    btn('Back up database',self.backup_database,'document-save'),css='card'))
        base.append(col(lab('About','title'),row(lab('CourseFlow by Avanish','bold',True),lab('Version '+VERSION,'tag')),
                        row(lab('Release date','dim',True),lab(RELEASE_DATE)),
                        row(lab('Platform','dim',True),lab('Windows' if os.name=='nt' else 'Fedora / Linux')),
                        lab('Organise local video courses, track progress, plan study sessions, and practise with timestamped notes and flashcards. Your course files and study records remain on this device.',None,True,True),css='card',gap=10))
    def backup_database(self):
        db=self.store
        def backup(path):
            if path.resolve()==db.path.resolve():return
            dest=sqlite3.connect(path)
            try:db.db.backup(dest)
            finally:dest.close()
            self.toast('Local database backup saved')
        self.choose('Save backup',backup,save='CourseFlow-backup.sqlite')
if __name__=='__main__':raise SystemExit(CourseFlow().run(sys.argv))
