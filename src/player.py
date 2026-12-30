from ui import *
from model import course_label,clock,span,ext,covered,SUB
from engine import Engine
from study import Study
import json
class Player(Engine,Study):
    def __init__(self,app):
        self.app=app;self.db=app.store;self.closed=False;self.mini=None;self.immersive=False;self.full=False
        self.deadline=None;self.sleep_after=False;self.motion_at=time.monotonic();self.volume=self.db.get('volume',.8)
        self.checks={};self.drafts={};self.pending_drafts={};self.draft_at={};self.dragging=False;self.ignore=False;self.current_panel=None
        self.root=col(gap=10,css='page')
        self.caption=lab('','title',True);self.course_label=lab('','small',True)
        self.mode_buttons={}
        modes=row(gap=2,css='tools')
        for mode in ['Standard','Cinema','Study']:
            b=btn(mode,lambda mode=mode:self.layout(mode),None,'quiet')
            self.mode_buttons[mode]=b;modes.append(b)
        drag_select(modes,self.mode_buttons.items(),lambda:getattr(self,'mode',None),self.layout)
        self.head=row(ib('go-previous','Back to course',self.back,'soft'),grow(col(self.course_label,self.caption,gap=2)),
                      modes,ib('window-new','Mini player   T',self.toggle_mini),ib('view-more','Playback settings',self.options))
        self.root.append(self.head)
        self.panes=Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL,vexpand=True,wide_handle=True)
        self.root.append(self.panes)
        self.panes.set_shrink_start_child(False);self.panes.set_shrink_end_child(False)
        self.panes.set_resize_end_child(False)
        self.left=Gtk.Paned(orientation=Gtk.Orientation.VERTICAL,wide_handle=True)
        self.left.set_resize_end_child(False);self.left.set_shrink_start_child(False)
        self.panes.set_start_child(self.left)
        self.stage=style(Gtk.Overlay(vexpand=True,hexpand=True),'stage');self.stage.set_overflow(Gtk.Overflow.HIDDEN)
        self.stage.set_size_request(345,205)
        self.picture=Gtk.Picture(can_shrink=True,content_fit=Gtk.ContentFit.CONTAIN)
        self.stage.set_child(self.picture);self.left.set_start_child(self.stage)
        self.hud=col(gap=0,css='hud');self.hud.set_valign(Gtk.Align.END)
        self.stage.add_overlay(margins(self.hud,12,12))
        self.seekbar=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,.1)
        self.seekbar.set_draw_value(False);self.seekbar.set_hexpand(True)
        self.seekbar.connect('change-value',self.scrub)
        self.time=lab('0:00 / 0:00')
        self.hud.append(row(self.seekbar,self.time,gap=4))
        self.play_button=ib('media-playback-start','Play / pause   Space',self.toggle_play,'media')
        self.speaker=ib('audio-volume-high','Mute   M',self.mute,'media')
        self.vol=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0.,1.,.01)
        self.vol.set_draw_value(False);self.vol.set_size_request(85,-1);self.vol.set_value(self.volume)
        self.vol.connect('value-changed',lambda v:self.volume_to(v.get_value()))
        self.speed_button=btn('1×',self.speeds,None,'media')
        self.cc=ib('media-view-subtitles','Subtitles   C',self.subtitle_options,'media')
        self.controls=row(ib('media-skip-backward','Previous lecture   Shift+N',lambda:self.next(-1),'media'),self.play_button,
            ib('media-skip-forward','Next lecture   N',lambda:self.next(1),'media'),self.speaker,self.vol,spacer(),
            self.speed_button,self.cc,ib('bookmark-new','Bookmark   B',self.bookmark,'media'),ib('view-fullscreen','Fullscreen   F',self.fullscreen,'media'),gap=0)
        self.hud.append(self.controls)
        self.stage.connect('notify::width',lambda *_:self.fit_controls())
        self.error_box=margins(lab('','bold',True,True),24,24);self.error_box.set_valign(CENTER);self.error_box.set_visible(False);self.stage.add_overlay(self.error_box)
        mc=Gtk.EventControllerMotion();mc.connect('motion',lambda *_:self.moved());self.stage.add_controller(mc)
        click=Gtk.GestureClick();click.connect('released',lambda g,n,x,y:self.fullscreen() if n==2 else self.toggle_play());self.picture.add_controller(click)
        self.extra=col(gap=8,css='drawer');self.left.set_end_child(self.extra)
        self.side=col(css='drawer',gap=8);self.panes.set_end_child(self.side);self.side.set_size_request(284,-1)
        self.tabs=row(gap=2,css='tools');self.tabs.set_homogeneous(True)
        self.tab_icons={}
        self.pan_buttons={}
        for key,icon,tip in [('Lectures','view-list-ordered','Course contents   P'),('Notes','document-edit','Timestamped notes'),('Resources','folder-open','Resources   R'),('Transcript','media-view-subtitles','Transcript'),('Chapters','view-list','Chapters')]:
            b=ib(icon,tip,lambda key=key:self.show_panel(key));self.tabs.append(b);self.pan_buttons[key]=b
            self.tab_icons[key]=icon
        drag_select(self.tabs,self.pan_buttons.items(),lambda:self.current_panel,self.show_panel)
        self.side.append(self.tabs);self.panelstack=Gtk.Stack(transition_duration=215,hexpand=True,vexpand=True,hhomogeneous=False,vhomogeneous=False)
        self.panelbody=col(gap=9);self.panelstack.add_child(self.panelbody);self.side.append(self.panelstack)
        self.notecheck=row();self.status=lab('','dim',True)
        self.loop_button=ib('media-playlist-repeat','Set loop start   [',self.loop_action)
        self.foot=row(self.notecheck,self.status,self.loop_button,ib('view-paged','Create flashcard here   Q',self.make_card),ib('view-list-ordered','Course contents',lambda:self.show_panel('Lectures')),
                      ib('document-edit','Notes',lambda:self.show_panel('Notes')),ib('folder-open','Resources',lambda:self.show_panel('Resources')),
                      ib('alarm','Sleep timer',self.timer),ib('dialog-information','Playback information',self.info))
        self.root.append(self.foot)
        GLib.timeout_add(160,self.tick)
    def fit_controls(self):
        w=self.stage.get_width();self.vol.set_visible(w>=525);self.speaker.set_visible(w>=395)
    def make_card(self):
        self.app.card_editor(self.item['id'],self.position)
    def next_gap(self):
        from learning import first_gap
        self.clear_loop()
        t=first_gap(self.track.spans,self.duration)
        if t is None:self.app.toast('No unwatched section longer than a second.')
        else:self.seek(t);self.app.toast('First unwatched section · '+clock(t))
    def clear_loop(self):
        self.loop_a=self.loop_b=None
        self.loop_button.remove_css_class('selected')
        self.loop_button.set_tooltip_text('Set loop start   [')
    def loop_action(self):
        if self.loop_a is None:self.loop_start()
        elif self.loop_b is None:self.loop_end()
        else:self.clear_loop();self.app.toast('Repeat off')
    def loop_start(self):
        if not self.ready:return
        self.loop_a=self.position;self.loop_b=None
        self.loop_button.add_css_class('selected')
        self.loop_button.set_tooltip_text('Set loop end   ]')
        self.app.toast('Start at '+clock(self.position)+' · Press ] at the end of the section')
    def loop_end(self):
        if self.loop_a is None or self.position-self.loop_a<1:
            self.app.toast('Set the start at least one second before the end.');return
        self.loop_b=self.position;self.loop_button.set_tooltip_text('Stop repeating this section')
        self.seek(self.loop_a)
        self.app.toast('Repeating '+clock(self.loop_a)+' – '+clock(self.loop_b))
    def moved(self):
        self.motion_at=time.monotonic();self.hud.set_opacity(1.)
    def back(self):self.app.course_page(self.item['course'])
    def pos_save(self):
        if not self.full and getattr(self,'mode',None) and self.side.get_visible() and self.panes.get_position()>100 and self.panes.get_width()>100:
            self.db.do('update courses set pane=? where id=?',self.panes.get_position(),self.course['id'])
    def close(self):
        self.flush_drafts();self.closed=True;self.stop_media();self.pos_save()
        if self.mini:self.mini.close()
        if self.full:self.fullscreen()
    def load(self,lid,at=None):
        r=self.db.lesson(lid)
        if not r or not Path(r['path']).is_file():self.app.toast('This lecture is unavailable. Check the drive.');return
        self.flush_drafts();self.pos_save();self.stop_media()
        self.clear_loop()
        self.item=r;self.course=self.db.course(r['course']);self.lessons=self.db.lessons(r['course'])
        self.index=next(j for j,l in enumerate(self.lessons) if l['id']==lid)
        self.caption.set_text(r['name']);self.caption.set_tooltip_text(r['name'])
        self.course_label.set_text(course_label(self.course)+f"    /    {self.index+1} of {len(self.lessons)}")
        self.checks={};clear(self.notecheck);self.maincheck=self.app.check(r);self.notecheck.append(self.maincheck);self.notecheck.append(lab('Completed','bold'))
        self.start_media(at)
        self.loading=True;self.layout(self.course['mode'],True);self.loading=False
        if self.full:self.side.set_visible(False);self.extra.set_visible(False)
        if self.mini:self.mini.set_title(r['name'])
        self.update_time()
    def next(self,d):
        x=self.index+d
        if 0<=x<len(self.lessons):self.load(self.lessons[x]['id'])
        else:self.app.toast('End of course' if d>0 else 'First lecture')
    def layout(self,mode,initial=False):
        if not initial:self.pos_save()
        self.mode=mode;self.immersive=mode=='Cinema' or self.full
        self.db.do("update courses set mode=? where id=?",mode,self.course['id'])
        for m,b in self.mode_buttons.items():
            b.remove_css_class('selected');b.remove_css_class('quiet');b.add_css_class('selected' if m==mode else 'quiet')
        self.side.set_visible(mode!='Cinema' and not self.full)
        self.extra.set_visible(mode=='Standard' and not self.full)
        clear(self.extra)
        if mode=='Standard':
            self.show_panel('Lectures');self.notes(self.extra,compact=True)
        elif mode=='Study':self.show_panel('Notes')
        def position():
            if self.closed:return False
            if self.panes.get_width()<100:return True
            w=self.panes.get_width()
            pos=self.course['pane'] or int(w*(.64 if mode=='Standard' else .56))
            self.panes.set_position(max(350,min(pos,w-300)))
            self.left.set_position(max(230,self.panes.get_height()-164))
            self.fit_controls()
            return False
        GLib.timeout_add(90,position)
    def fullscreen(self):
        self.full=not self.full;self.immersive=self.mode=='Cinema' or self.full
        self.app.sidebar.set_visible(not self.full);self.app.top.set_visible(not self.full);self.head.set_visible(not self.full);self.foot.set_visible(not self.full)
        self.side.set_visible(not self.full and self.mode!='Cinema');self.extra.set_visible(not self.full and self.mode=='Standard')
        if self.full:self.app.win.set_focus(None);self.root.remove_css_class('page');self.app.win.fullscreen()
        else:self.root.add_css_class('page');self.app.win.unfullscreen()
        self.moved()
    def fail(self,msg):
        self.error=msg;self.want_play=False;self.playing=False
        self.error_box.set_text(msg);self.error_box.set_visible(True);self.paint_state()
    def paint_state(self):
        which='media-playback-pause' if self.want_play and not self.ended else 'media-playback-start'
        self.play_button.set_icon_name(which+'-symbolic');self.speed_button.set_label(f'{self.rate:g}×')
        if self.mini:self.mini_play.set_icon_name(which+'-symbolic')
        self.cc.set_opacity(1 if getattr(self,'cc_on',False) else .58)
    def refresh_checks(self):
        if self.closed:return
        r=self.db.lesson(self.item['id'])
        for w in (self.maincheck,self.checks.get(r['id'])):
            if w and w.get_active()!=bool(r['done']):
                w._sync=True;w.set_active(bool(r['done']));w._sync=False
        if getattr(self,'count_label',None):
            n=self.db.one('select count(*) from lessons where course=? and present and done',r['course'])[0]
            self.count_label.set_text(f'{n} / {len(self.lessons)}')
    def scrub(self,slider,kind,value):
        if self.ready:self.seek(value)
        return True
    def update_time(self):
        if self.closed:return
        self.time.set_text(clock(self.position)+' / '+clock(self.duration))
        self.seekbar.set_range(0.,max(self.duration,1.));self.seekbar.set_value(self.position)
        self.status.set_text(f"{int(100*covered(self.track.spans)/max(.01,self.duration))}% watched"+('    ·    Timer '+clock(max(0,self.deadline-time.monotonic())) if self.deadline else '    ·    Stop after lecture' if self.sleep_after else ''))
        if self.loop_a is not None:
            self.status.set_text('Repeat   '+clock(self.loop_a)+' – '+(clock(self.loop_b) if self.loop_b is not None else 'choose end'))
        if self.mini:self.mini_time.set_text(clock(self.position))
    def key(self,key,state):
        if key==Gdk.KEY_Escape:
            if self.full:self.fullscreen()
            elif self.mode=='Cinema' and self.side.get_visible():self.side.set_visible(False)
            else:self.back()
            return True
        ch=Gdk.keyval_name(key) or ''
        action={'q':self.make_card,'bracketleft':self.loop_start,'bracketright':self.loop_end,'backslash':self.clear_loop,'u':self.next_gap,
            'space':self.toggle_play,'k':self.toggle_play,'j':lambda:self.seek(self.position-10),
            'l':lambda:self.seek(self.position+10),'right':lambda:self.seek(self.position+5),'left':lambda:self.seek(self.position-5),
            'up':lambda:self.volume_to(self.volume+.05),'down':lambda:self.volume_to(self.volume-.05),
            'm':self.mute,'f':self.fullscreen,'i':self.info,'t':self.toggle_mini,'b':self.bookmark,
            'n':lambda:self.next(-1 if state&Gdk.ModifierType.SHIFT_MASK else 1),'p':lambda:self.show_panel('Lectures'),
            'r':lambda:self.show_panel('Resources'),'c':lambda:self.switch_cc(not self.cc_on),'question':self.shortcuts,
            'comma':lambda:self.speed(self.rate-.25),'period':lambda:self.speed(self.rate+.25)}.get(ch.lower())
        if action:action();self.moved();return True
        return False
