# SPDX-License-Identifier: MIT OR GPL-3.0-only
from ui import *
from model import clock,ext,covered,SUB
import json
class Study:
    def show_panel(self,tab):
        if self.full and not getattr(self,'loading',False):self.fullscreen()
        if self.mode=='Cinema' and self.current_panel==tab and self.side.get_visible() and tab=='Lectures':
            self.side.set_visible(False);return
        previous=self.current_panel
        self.side.set_visible(True);self.current_panel=tab
        for k,b in self.pan_buttons.items():
            b.remove_css_class('quiet');b.remove_css_class('selected');b.add_css_class('selected' if k==tab else 'quiet')
            dock_label(b,self.tab_icons[k],k,k==tab,vertical=True)
        # Keep the existing panel's contents until the directional transition ends.
        self.panelstack.set_transition_type(slide_type(previous,tab,list(self.pan_buttons)))
        box=self.panelbody=col(gap=9);self.count_label=None;self.checks={}
        if tab=='Lectures':
            self.count_label=lab('','tag')
            box.append(row(lab('Lectures','title',True),self.count_label))
            items=col(gap=3);scroll=scrolled(items);box.append(scroll)
            last=None
            files={}
            for f in self.db.all("select * from files where course=? and kind='asset' and lesson is not null",self.course['id']):files.setdefault(f['lesson'],[]).append(f)
            for i,l in enumerate(self.lessons):
                if l['section']!=last:
                    last=l['section']
                    if last:items.append(margins(lab(last.replace('_',' '),'tag',True,True),3,8))
                li=l['id'];check=self.app.check(l);self.checks[li]=check
                name=lab(l['name'],'bold',True);name.set_tooltip_text(l['name'])
                active=li==self.item['id']
                contents=grow(col(name,lab('Lecture '+str(i+1)+'   ·   '+(clock(l['duration']) if l['duration'] else '—'),'small'),gap=2))
                line=row(check,grow(tile(contents,lambda li=li:self.app.play(li),'selected' if active else 'flatrow')),gap=3)
                items.append(line)
                if active:target=line
                for f in files.get(li,[]):
                    def resource(li=li):
                        if li!=self.item['id']:
                            self.pause_on_ready=True;self.load(li)
                        self.show_panel('Resources')
                    items.append(margins(row(self.app.resource_check(f),grow(tile(lab(Path(f['path']).name,'small',True),resource,'flatrow'))),18,0))
            self.refresh_checks()
            def center():
                a=scroll.get_vadjustment();a.set_value(max(0,target.get_allocation().y-a.get_page_size()/3));return False
            GLib.timeout_add(130,center)
        elif tab=='Notes':
            if self.mode=='Standard':self.extra.set_visible(False)
            self.notes(box)
        elif tab=='Transcript':self.transcript(box)
        elif tab=='Chapters':
            box.append(lab('Chapters','title'))
            chapters=json.loads(self.item['chapters']);items=col();box.append(scrolled(items))
            for sec,name in chapters:
                items.append(tile(row(lab(clock(sec),'tag'),lab(name,None,True,True)),lambda sec=sec:self.seek(sec),'flatrow'))
            if not chapters:items.append(lab('No chapter markers in this video. Press B to create your own bookmarks.','dim',True,True))
        else:self.resources(box)
        if self.mode=='Standard' and tab!='Notes':self.extra.set_visible(True)
        swap_stack(self.panelstack,box)
    def flush_drafts(self):
        for lid,handle in list(self.pending_drafts.items()):
            GLib.source_remove(handle);self.persist_draft(lid)
    def persist_draft(self,lid):
        self.pending_drafts.pop(lid,None)
        if self.closed:return False
        buffer=self.drafts[lid];value=buffer.get_text(*buffer.get_bounds(),False)
        self.db.draft(lid,self.draft_at.get(lid,0),value)
        return False
    def draft_buffer(self,lid):
        if lid in self.drafts:return self.drafts[lid]
        buffer=self.drafts[lid]=Gtk.TextBuffer()
        draft=self.db.one('select * from drafts where lesson=?',lid)
        if draft:buffer.set_text(draft['body']);self.draft_at[lid]=draft['at']
        def change(*_):
            if self.closed:return
            if buffer.get_char_count():self.draft_at.setdefault(lid,self.position)
            else:self.draft_at.pop(lid,None)
            if lid in self.pending_drafts:GLib.source_remove(self.pending_drafts.pop(lid))
            self.pending_drafts[lid]=GLib.timeout_add(420,self.persist_draft,lid)
        buffer.connect('changed',change)
        return buffer
    def notes(self,box,compact=False):
        lid=self.item['id']
        buffer=self.draft_buffer(lid)
        editor=style(Gtk.TextView(buffer=buffer,wrap_mode=Gtk.WrapMode.WORD_CHAR,top_margin=3,bottom_margin=3),'note')
        def store():
            value=buffer.get_text(*buffer.get_bounds(),False).strip()
            if not value:editor.grab_focus();return
            at=self.draft_at.get(lid,self.position)
            with self.db.db:
                self.db.db.execute('insert into marks(lesson,at,body,kind,created) values(?,?,?,?,?)',(lid,at,value,'Note',time.time()))
                self.db.db.execute('delete from drafts where lesson=?',(lid,))
            buffer.set_text('');self.app.toast('Note saved at '+clock(at))
            if self.current_panel=='Notes':self.show_panel('Notes')
        box.append(row(lab('Quick note' if compact else 'Notes','title',True),btn('Save at time',store,'list-add','soft')))
        field=scrolled(editor,48 if compact else 83)
        if not compact:field.set_vexpand(False)
        box.append(field)
        if compact:return
        records=self.db.all("select * from marks where lesson=? order by at",lid)
        content=col()
        if not records:content.append(lab('Notes and bookmarks for this lecture will appear here.','dim',True,True))
        for m in records:
            def delete(k=m['id']):self.db.do('delete from marks where id=?',k);self.show_panel('Notes')
            content.append(col(row(btn(clock(m['at']),lambda t=m['at']:self.seek(t),'media-playback-start'),
                  lab(m['kind'],'dim',True),ib('view-paged','Make flashcard',lambda m=m:self.app.card_editor(m['lesson'],m['at'],m['body'])),ib('document-edit','Edit',lambda m=m:self.app.edit_mark(m)),
                  ib('edit-delete','Remove',lambda delete=delete:self.app.confirm('Remove this entry?','This also removes it from your notebook.','Remove',delete))),
                  lab(m['body'],None,True,True),css='callout'))
        box.append(scrolled(content))
    def bookmark(self):
        lid=self.item['id'];at=self.position
        def done(text):
            self.db.do("insert into marks(lesson,at,body,kind,created) values(?,?,?,?,?)",lid,at,text,'Bookmark',time.time())
            self.app.toast('Bookmark saved at '+clock(at))
            if self.item['id']==lid and self.current_panel=='Notes':self.show_panel('Notes')
        self.app.edit('Bookmark '+clock(at),[('Label',self.item['name']+' · '+clock(at))],done,'Bookmark')
    def files(self,kind):
        r=self.item
        return self.db.all('''select * from files where course=? and (lesson=? or (lesson is null and (section=? or section='')))
            and kind=? order by lesson is null,path collate nocase''',r['course'],r['id'],r['section'],kind)
    def captions(self):return [f for f in self.files('sub') if f['lesson']==self.item['id']]
    def attach(self):
        r=self.item
        def add(p):
            if self.closed or self.item['id']!=r['id']:return
            self.db.attach(r['course'],r['id'],r['section'],p)
            if ext(p) in SUB:self.set_sub(str(p))
            else:self.show_panel('Resources')
        self.app.choose('Attach a subtitle, PDF or resource',add)
    def resources(self,box):
        box.append(row(lab('Resources','title',True),ib('list-add','Attach resource or subtitles',self.attach,'soft')))
        items=col(gap=5);box.append(scrolled(items));files=self.files('asset')
        if not files:items.append(lab('No resources found. Attach a PDF, source file or archive with +.','dim',True,True))
        for f in files:
            path=Path(f['path'])
            def show(p=path):
                if ext(p)=='pdf':self.pdf(p)
                elif ext(p) in ('txt','md','py','js','html','css','json','cpp','java','xml','c','sh','sql'):
                    try:
                        with p.open('rb') as stream:body=stream.read(524288).decode('utf-8','replace')
                        clear(box);box.append(row(ib('go-previous','Resources',lambda:self.show_panel('Resources')),lab(p.name,'bold',True)))
                        code=style(Gtk.TextView(editable=False,monospace=True,wrap_mode=Gtk.WrapMode.WORD_CHAR),'note');code.get_buffer().set_text(body.replace('\0',''))
                        box.append(scrolled(code))
                    except OSError:self.app.toast('File unavailable')
                else:self.app.launch(p if p.is_dir() else p.parent)
            info=col(lab(path.name,'bold',True,True),lab(('Lecture' if f['lesson'] else 'Section' if f['section'] else 'Course')+'   ·   '+ext(path).upper(),'small'),gap=3)
            items.append(row(self.app.resource_check(f),grow(tile(info,show,'flatrow')),ib('folder-open','Open containing folder',lambda p=path:self.app.launch(p.parent))))
    def pdf(self,path):
        try:doc=Poppler.Document.new_from_file(path.as_uri(),None)
        except GLib.Error:self.app.toast('Unable to open this PDF. Check for password protection.');return
        n=doc.get_n_pages()
        if not n:return
        box=self.panelbody;clear(box)
        key='pdf:'+str(path)
        view=[min(n-1,self.db.get(key,0)),1.]
        status=lab('','bold',True)
        pic=Gtk.DrawingArea();viewport=Gtk.ScrolledWindow(vexpand=True,hexpand=True);viewport.set_child(pic)
        box.append(row(ib('go-previous','Back to resources',lambda:self.show_panel('Resources')),lab(path.name,'bold',True)))
        def render(widget,cr,w,h):
            page=doc.get_page(view[0]);pw,ph=page.get_size()
            cr.set_source_rgb(1,1,1);cr.paint();cr.scale(w/pw,w/pw);page.render(cr)
        def page(delta=0,scale=0):
            view[0]=min(n-1,max(0,view[0]+delta));view[1]=max(1,min(3,view[1]+scale))
            self.db.set(key,view[0]);status.set_text(str(view[0]+1)+' / '+str(n))
            pw,ph=doc.get_page(view[0]).get_size()
            width=max(240,int((max(255,viewport.get_width())-7)*view[1]))
            pic.set_content_width(width);pic.set_content_height(int(width*ph/pw))
            viewport.get_vadjustment().set_value(0);pic.queue_draw()
        box.append(row(ib('go-previous','Previous page',lambda:page(-1)),status,
                  ib('go-next','Next page',lambda:page(1)),ib('zoom-out','Zoom out',lambda:page(0,-.25)),ib('zoom-in','Zoom in',lambda:page(0,.25)),gap=3))
        pic.set_draw_func(render);box.append(viewport);page();GLib.timeout_add(125,lambda:page() or False)
        last=[0]
        def sizing(*_):
            if not viewport.get_mapped():return not self.closed and viewport.get_parent() is not None
            if viewport.get_width()!=last[0]:last[0]=viewport.get_width();page()
            return not self.closed and viewport.get_parent() is not None
        GLib.timeout_add(500,sizing)
    def transcript(self,box):
        box.append(row(lab('Transcript','title',True),ib('list-add','Attach subtitle file',self.attach)))
        files=self.captions()
        if not files:box.append(lab('Attach an SRT, VTT, ASS or SSA file to search captions here.','dim',True,True));return
        current=next((i for i,f in enumerate(files) if f['path']==self.sidecar),0)
        search=Gtk.SearchEntry(placeholder_text='Find in transcript')
        items=col(gap=4);data={'i':current}
        def populate(*_):
            clear(items);text=search.get_text().casefold()
            for t,s in self.db.all('select at,body from captions where file=? order by at',files[data['i']]['id']):
                if text in s.casefold():
                    cue=tile(row(lab(clock(t),'tag'),lab(s,None,True,True)),lambda t=t:self.seek(t),'flatrow')
                    items.append(row(grow(cue),ib('view-paged','Make flashcard',lambda t=t,s=s:self.app.card_editor(self.item['id'],t,s)),gap=2))
        def switch(i):data['i']=i;populate()
        if len(files)>1:box.append(choice([Path(f['path']).name for f in files],current,switch))
        box.append(search);box.append(scrolled(items));search.connect('search-changed',populate);populate()
    def set_sub(self,path):
        stem=Path(self.item['path']).stem
        pref=path if path.startswith('embedded:') else Path(path).name[len(stem):] if Path(path).name.startswith(stem+'.') else ''
        self.db.do('update courses set subpref=? where id=?',pref,self.item['course'])
        self.db.do('update lessons set sub=? where id=?',path,self.item['id'])
        self.switch_cc(True);self.pause_on_ready=not self.want_play
        self.load(self.item['id'],self.position)
    def actions(self,title,pairs):
        w,b=self.app.dialog(title,385,390)
        items=col(gap=6);b.append(scrolled(items))
        for text,fn in pairs:
            def run(fn=fn):w.close();fn()
            items.append(tile(lab(text,'bold',True,True),run,'flatrow'))
        w.present()
    def subtitle_options(self):
        pairs=[('Disable subtitles' if self.cc_on else 'Enable subtitles',lambda:self.switch_cc(not self.cc_on))]
        for r in self.captions():pairs.append((('✓   ' if r['path']==self.sidecar and self.cc_on else '')+Path(r['path']).name,lambda f=r['path']:self.set_sub(f)))
        embedded=[x for x in json.loads(self.item['streams']) if x['codec_type']=='subtitle']
        for i in range(len(embedded)):pairs.append((f'Embedded subtitles {i+1}',lambda i=i:self.set_sub('embedded:'+str(i))))
        pairs.extend([('Attach subtitle file…',self.attach),('Search transcript',lambda:self.show_panel('Transcript'))])
        self.actions('Subtitles',pairs)
    def audio_options(self):
        def choose(i):
            self.pipe.props.current_audio=i
            self.db.do('update lessons set audio=? where id=?',i,self.item['id'])
            self.db.do('update courses set audio=? where id=?',i,self.item['course'])
        pairs=[]
        for i in range(self.pipe.props.n_audio):
            tags=self.pipe.emit('get-audio-tags',i)
            lang=tags.get_string('language-code')[1] if tags else ''
            pairs.append((('✓   ' if self.pipe.props.current_audio==i else '')+f'Audio {i+1}  '+(lang or ''),lambda i=i:choose(i)))
        if pairs:self.actions('Audio track',pairs)
        else:self.app.toast('No audio tracks available')
    def options(self):
        self.actions('Playback',[('Make a flashcard here',self.make_card),('Jump to first unwatched section',self.next_gap),
            ('Set loop start',self.loop_start),('Set loop end',self.loop_end),('Stop repeating',self.clear_loop),('Speed',self.speeds),('Subtitles',self.subtitle_options),('Audio tracks',self.audio_options),
            ('Video chapters',lambda:self.show_panel('Chapters')),('Sleep timer',self.timer),
            ('Open lecture folder',lambda:self.app.launch(Path(self.item['path']).parent)),('Media details',self.info),('Keyboard shortcuts',self.shortcuts)])
    def speeds(self):
        def default():
            self.speed(self.db.get('rate',1.));self.db.do('update courses set speed=0 where id=?',self.item['course'])
        self.actions('Playback speed',[('Use default speed',default)]+[(('✓   ' if self.rate==s else '')+f'{s:g}×',lambda s=s:self.speed(s)) for s in [.25,.5,.75,1,1.125,1.25,1.5,1.75,2,2.5,3,4]])
    def timer(self):
        def start(m):
            self.sleep_after=m==-1;self.deadline=time.monotonic()+m*60 if m>0 else None
            self.app.toast('Pause after lecture' if self.sleep_after else f'Pause in {m} minutes' if m else 'Sleep timer cancelled')
        self.actions('Sleep timer',[('Off',lambda:start(0)),('End of this lecture',lambda:start(-1))]+[(f'{m} minutes',lambda m=m:start(m)) for m in (5,10,15,20,30,45,60,90)])
    def info(self):
        w,b=self.app.dialog('Playback information')
        b.append(lab(self.item['path'],'dim',True,True))
        b.append(lab(f"Watched {clock(covered(self.track.spans))} of {clock(self.duration)}    ·    {self.rate:g}×",'bold'))
        for stream in json.loads(self.item['streams']):
            dims=f"   ·   {stream['width']} × {stream['height']}" if stream.get('width') else ''
            b.append(lab(stream['codec_type'].title()+'    ·    '+stream.get('codec_name','')+dims))
        b.append(btn('Close',w.close));w.present()
    def shortcuts(self):
        w,b=self.app.dialog('Keyboard shortcuts',530)
        for keys,action in [('Q','Make flashcard'),('U','First unwatched section'),('[  /  ]','Set loop start or end'),('Backslash','Clear loop'),('Space  /  K','Play or pause'),('J  /  L','Back or forward 10 seconds'),('←  /  →','Back or forward 5 seconds'),('↑  /  ↓  /  M','Volume up, down, mute'),('N  /  Shift + N','Next or previous lecture'),(',  /  .','Slower or faster'),('C  /  B','Captions or bookmark'),('P  /  R','Lectures or resources'),('F  /  T','Fullscreen or mini player'),('I  /  ?','Playback info or shortcuts'),('Ctrl + K  /  Ctrl + O','Search or import a folder')]:
            b.append(row(lab(action,None,True),lab(keys,'tag')))
        w.present()
    def toggle_mini(self):
        if self.mini:self.mini.close();return
        if self.full:self.fullscreen()
        win=style(Gtk.Window(title=self.item['name'],transient_for=self.app.win,default_width=self.db.get('mini_w',470),default_height=self.db.get('mini_h',321)),'cf')
        self.mini=win
        self.mini_pic=Gtk.Picture(can_shrink=True,content_fit=Gtk.ContentFit.CONTAIN,vexpand=True)
        self.mini_pic.set_paintable(self.sink.props.paintable)
        self.picture.set_paintable(None)
        self.mini_play=ib('media-playback-start','Play / pause',self.toggle_play);self.mini_time=lab(clock(self.position),'dim',True)
        win.set_child(col(self.mini_pic,margins(row(self.mini_play,ib('media-skip-forward','Next lecture',lambda:self.next(1)),
              self.mini_time,btn('Return',win.close,'view-restore')),8,5),gap=0))
        def done(*_):
            if win.get_width()>0 and not self.app.closing:
                self.db.set('mini_w',win.get_width());self.db.set('mini_h',win.get_height())
            self.mini=None;self.mini_pic.set_paintable(None)
            if not self.closed:self.picture.set_paintable(self.sink.props.paintable)
            return False
        win.connect('close-request',done)
        key=Gtk.EventControllerKey();key.connect('key-pressed',lambda c,k,code,state:self.key(k,state))
        win.add_controller(key);self.paint_state();win.present()
        if 'X11' in type(win.get_surface()).__name__:
            GLib.timeout_add(120,self.pin_window)
        else:self.app.toast('For other apps, right-click the mini title bar and choose Always on Top if available.')
    def pin_window(self):
        if not self.mini:return False
        try:
            import ctypes as ct
            from gi.repository import GdkX11
            x=ct.CDLL('libX11.so.6');ptr=ct.c_void_p;lng=ct.c_long
            x.XOpenDisplay.restype=ptr;d=ptr(x.XOpenDisplay(None))
            if not d:return False
            try:
                x.XDefaultRootWindow.restype=lng;x.XInternAtom.restype=lng
                class Message(ct.Structure):
                    _fields_=[('kind',ct.c_int),('serial',lng),('send',ct.c_int),('display',ptr),('window',lng),('message_type',lng),('format',ct.c_int),('data',lng*5),('extra',lng*10)]
                evt=Message();evt.kind=33;evt.display=d;evt.window=GdkX11.X11Surface.get_xid(self.mini.get_surface())
                evt.message_type=x.XInternAtom(d,b'_NET_WM_STATE',0);evt.format=32
                evt.data[0]=1;evt.data[1]=x.XInternAtom(d,b'_NET_WM_STATE_ABOVE',0);evt.data[3]=1
                x.XSendEvent(d,lng(x.XDefaultRootWindow(d)),0,lng((1<<20)|(1<<19)),ct.byref(evt));x.XFlush(d)
            finally:x.XCloseDisplay(d)
        except Exception:self.app.toast('Choose Always on Top from the mini window menu.')
        return False
