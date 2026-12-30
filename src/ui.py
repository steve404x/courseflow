import gi
for module,version in [('Gtk','4.0'),('Gdk','4.0'),('Adw','1'),('Gst','1.0'),('Poppler','0.18'),('Rsvg','2.0')]:gi.require_version(module,version)
gi.require_foreign('cairo')
gi.require_version("PangoCairo","1.0")
from gi.repository import Gtk,Gdk,GLib,Gio,Pango,PangoCairo,GObject,Adw,Gst,Poppler,Rsvg
from pathlib import Path
import cairo,math,time,ctypes as ct,os
from functools import lru_cache
import palette as aui
from palette import PALETTES
APP='avanish.courseflow.Desktop'
BASE=Path(__file__).resolve().parent
CENTER=Gtk.Align.CENTER
def style(w,*names):
    for name in names:
        if name:w.add_css_class(name)
    return w
def margins(w,x=0,y=0):
    w.set_margin_top(y);w.set_margin_bottom(y);w.set_margin_start(x);w.set_margin_end(x);return w
def clear(w):
    while w.get_first_child():w.remove(w.get_first_child())
def box(items,vertical,gap,css):
    w=Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=gap)
    for item in items:
        if item is not None:w.append(item)
    return style(w,css)
def row(*items,gap=10,css=None):return box(items,False,gap,css)
def col(*items,gap=10,css=None):return box(items,True,gap,css)
def grow(w):w.set_hexpand(True);return w
def stretch(w):w.set_vexpand(True);return w
def spacer():return Gtk.Box(hexpand=True)
def lab(text,css=None,expand=False,wrap=False):
    l=Gtk.Label(label=str(text),xalign=0,hexpand=expand,wrap=wrap)
    if not wrap:l.set_ellipsize(Pango.EllipsizeMode.END)
    l.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
    return style(l,css)
@lru_cache(maxsize=200)
def icon_svg(name,tint):
    path=BASE/'icons'/(name+'.svg')
    return Rsvg.Handle.new_from_data(path.read_text().replace('currentColor',tint).encode())
def ic(name,n=18):
    if not (BASE/'icons'/(name+'.svg')).is_file():
        w=Gtk.Image.new_from_icon_name(name+'-symbolic');w.set_pixel_size(n);return w
    def render(w,c,width,height):
        color=w.get_color()
        tint='#%02x%02x%02x'%tuple(round(255*v) for v in (color.red,color.green,color.blue))
        rect=Rsvg.Rectangle();rect.x=(width-n)/2;rect.y=(height-n)/2;rect.width=n;rect.height=n
        icon_svg(name,tint).render_document(c,rect)
    w=Gtk.DrawingArea(content_width=n,content_height=n,valign=CENTER)
    w.set_draw_func(render);return w
FONT_FAMILY='"Inter",sans-serif'
import sys
def renderable_face(context,desc):
    layout=Pango.Layout.new(context)
    layout.set_font_description(desc)
    images=[]
    for char in ('I','W','1','8'):
        surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,64,64)
        cr=cairo.Context(surface);cr.set_source_rgb(1,1,1)
        layout.set_text(char,-1)
        if layout.get_unknown_glyphs_count():return False
        PangoCairo.show_layout(cr,layout);surface.flush()
        pixels=bytes(surface.get_data())
        if not any(pixels):return False
        images.append(pixels)
    return len(set(images))==len(images)

def load_fonts(widget=None):
    """Register Inter on the actual GTK font map, not an assumed FcConfig.
    Validate normal and bold text. If a backend cannot load the bundled family,
    keep the platform's working generic sans face rather than showing tofu.
    """
    global FONT_FAMILY
    widget=widget or Gtk.Label()
    context=widget.get_pango_context()
    fontmap=context.get_font_map()
    files=[BASE/'uds'/'Inter-Regular.ttf',BASE/'uds'/'Inter-Bold.ttf']
    registered=False
    if os.name=='nt':
        try:
            registered=all(ct.windll.gdi32.AddFontResourceExW(str(path),0x10,None) for path in files)
            if fontmap:fontmap.changed()
        except (OSError,AttributeError):pass
    if fontmap is not None and hasattr(fontmap,'add_font_file'):
        try:
            registered=all(fontmap.add_font_file(str(path)) for path in files)
            fontmap.changed();context.changed()
        except (GLib.Error,TypeError,RuntimeError) as exc:
            print(f'CourseFlow: Pango font registration failed: {exc}',file=sys.stderr)
    elif fontmap is not None and os.name!='nt':
        # Fedora versions older than Pango 1.56 still support Fontconfig.
        try:
            fc=ct.CDLL('libfontconfig.so.1')
            add=fc.FcConfigAppFontAddFile
            add.argtypes=[ct.c_void_p,ct.c_char_p]
            add.restype=ct.c_int
            registered=all(add(None,bytes(path)) for path in files)
            fontmap.changed()
        except (OSError,AttributeError,TypeError,RuntimeError):
            pass

    def covers(family):
        try:
            for weight in ('Normal','Bold'):
                desc=Pango.FontDescription.from_string(f'{family} {weight} 14')
                font=context.load_font(desc)
                if font is None or not all(font.has_char(c) for c in 'CourseFlow Settings 0123456789%'):
                    return False
                # Character coverage alone does not catch deleted font files:
                # rasterize four distinct glyphs on identical Cairo surfaces.
                if not renderable_face(context,desc):return False
                if family=='Inter' and font.describe().get_family()!='Inter':
                    return False
                layout=Pango.Layout.new(context);layout.set_font_description(desc)
                layout.set_text('CourseFlow by Avanish • Settings 0123456789%',-1)
                if layout.get_unknown_glyphs_count():return False
            return True
        except (GLib.Error,cairo.Error,AttributeError,RuntimeError,TypeError,ValueError):
            return False

    FONT_FAMILY='"Inter",sans-serif' if registered and covers('Inter') else 'sans-serif'
    if FONT_FAMILY=='sans-serif':
        print('CourseFlow: using the system sans-serif font (bundled Inter was unavailable).',file=sys.stderr)
    return FONT_FAMILY

def btn(text,fn,icon=None,css='soft',tip=None):
    w=Gtk.Button(valign=CENTER)
    if icon:
        line=row(ic(icon),lab(text) if text else None,gap=7);line.set_halign(CENTER);w.set_child(line)
    elif text:w.set_label(text)
    if tip:w.set_tooltip_text(tip)
    w.set_cursor_from_name('pointer')
    if fn:w.connect('clicked',lambda *_:fn())
    return style(w,css)
def ib(icon,tip,fn,css='quiet'):
    w=btn('',fn,icon,css,tip)
    if icon=='document-edit':w.add_css_class('pencil')
    return w
def tile(child,fn,css='tile',tip=None):
    w=btn('',fn,None,css,tip);w.set_child(child);return w
def scrolled(w,minimum=0):
    s=Gtk.ScrolledWindow(hexpand=True,vexpand=True,hscrollbar_policy=Gtk.PolicyType.NEVER,min_content_height=minimum)
    s.set_child(w);return s
def toggle(value,fn):
    w=Gtk.Switch(active=bool(value),valign=CENTER)
    w.connect('notify::active',lambda *_:fn(w.get_active()))
    return w
def choice(options,index,fn):
    w=Gtk.DropDown.new_from_strings(options);w.set_selected(index);w.set_valign(CENTER)
    w.connect('notify::selected',lambda *_:fn(w.get_selected()) if w.get_selected()<len(options) else None)
    return w
def bar(value):
    w=Gtk.ProgressBar(hexpand=True);w.set_fraction(min(1.,max(0.,value)));return w
def clamp(child,width=1160):
    c=Adw.Clamp(maximum_size=width,tightening_threshold=int(width*.78));c.set_child(child);return c
def later(fn,*a):
    def run():fn(*a);return False
    return GLib.idle_add(run)
def rgb(x):return tuple(int(x[i:i+2],16)/255 for i in (1,3,5))
def mix(a,b,n):
    return '#'+''.join(f'{round((x*(1-n)+y*n)*255):02x}' for x,y in zip(rgb(a),rgb(b)))


def list_children(widget):
    child=widget.get_first_child()
    while child:
        yield child
        child=child.get_next_sibling()

def dock_label(button,icon,name,active,vertical=False):
    label=lab(name,'dock-label')
    # Keep a fixed label slot so a native selection doesn't move neighbouring
    # buttons. Accessible names remain available for every item.
    label.set_opacity(1. if active else 0.)
    label.set_max_width_chars(8)
    line=(col if vertical else row)(ic(icon,18),label,gap=3 if vertical else 6)
    line.set_halign(CENTER)
    button.set_child(line)
    button.update_state([Gtk.AccessibleState.SELECTED],[int(active)])
    button.update_property([Gtk.AccessibleProperty.LABEL],[name])

def swap_stack(stack,new):
    old=stack.get_visible_child()
    stack.add_child(new);stack.set_visible_child(new)
    if old:
        def clean():
            if old.get_parent()==stack and stack.get_visible_child()!=old:stack.remove(old)
            return False
        GLib.timeout_add(stack.get_transition_duration()+25,clean)

def slide_type(old,new,order,vertical=False):
    if old==new or old not in order or new not in order:
        return Gtk.StackTransitionType.CROSSFADE
    forward=order.index(new)>order.index(old)
    if vertical:return Gtk.StackTransitionType.SLIDE_UP if forward else Gtk.StackTransitionType.SLIDE_DOWN
    return Gtk.StackTransitionType.SLIDE_LEFT if forward else Gtk.StackTransitionType.SLIDE_RIGHT

def drag_select(container,items,active,select,vertical=False):
    """Click or keyboard selection stays intact. Drag previews one target;
    only a completed drag changes page or triggers the associated action."""
    old=getattr(container,'_dock_drag',None)
    if old:container.remove_controller(old)
    items=list(items)
    if not items:return
    gesture=Gtk.GestureDrag()
    gesture.set_button(1)
    gesture.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
    state={'start':None,'candidate':None,'dragging':False}
    def hit(x,y,nearest=False):
        coords=[]
        for key,button in items:
            if not button.get_sensitive() or not button.get_visible():continue
            ok,bounds=button.compute_bounds(container)
            if not ok:continue
            a,b,w,h=bounds.get_x(),bounds.get_y(),bounds.get_width(),bounds.get_height()
            if a<=x<=a+w and b<=y<=b+h:return key
            pos=y if vertical else x
            low=b if vertical else a;high=low+(h if vertical else w)
            coords.append((max(low-pos,pos-high,0),key))
        return min(coords,key=lambda v:v[0])[1] if nearest and coords else None
    def preview(key):
        state['candidate']=key
        for name,button in items:
            if name==key:button.add_css_class('dock-preview')
            else:button.remove_css_class('dock-preview')
    def reset():
        container.remove_css_class('dock-scrubbing')
        for _,button in items:button.remove_css_class('dock-preview')
        state.update(start=None,candidate=None,dragging=False)
    def begin(g,x,y):
        state.update(start=(x,y),candidate=hit(x,y),dragging=False)
        if state['candidate'] is None:g.set_state(Gtk.EventSequenceState.DENIED);reset()
    def update(g,dx,dy):
        if state['start'] is None:return
        if not state['dragging']:
            along=abs(dy if vertical else dx);across=abs(dx if vertical else dy)
            if across>10 and across>along:g.set_state(Gtk.EventSequenceState.DENIED);reset();return
            if along<8:return
            state['dragging']=True
            g.set_state(Gtk.EventSequenceState.CLAIMED)
            container.add_css_class('dock-scrubbing')
        x,y=state['start'];preview(hit(x+dx,y+dy,True))
    def end(g,dx,dy):
        moved=state['dragging'];key=state['candidate']
        reset()
        current=active() if callable(active) else active
        if moved and key is not None and key!=current:
            later(select,key)
    gesture.connect('drag-begin',begin);gesture.connect('drag-update',update);gesture.connect('drag-end',end)
    gesture.connect('cancel',lambda *_:reset())
    container.add_controller(gesture);container._dock_drag=gesture

def theme_colors(name,dark,intensity):
    return aui.material(name,dark,intensity)

def set_theme(app):
    import appearance as visuals
    v=visuals.values(app.store)
    manager=Adw.StyleManager.get_default()
    scheme=(Adw.ColorScheme.FORCE_LIGHT,Adw.ColorScheme.FORCE_DARK,Adw.ColorScheme.DEFAULT)[v['mode']]
    if manager.get_color_scheme()!=scheme:manager.set_color_scheme(scheme)
    d=app.dark=manager.get_dark()
    p=aui.material(v['glassTheme'],d,v['colorIntensity'],v['glassIntensity'],v['shadowIntensity'],v['reflectionIntensity'])
    app.theme_material=p
    app.palette=(p['top'],p['end'],p['ink'],p['muted'],p['accent'],p['solid'])
    app.primary=app.accent=p['accent'];app.ink=p['ink'];app.muted=p['muted']
    app.colors=[p['accent'],p['information'],p['good'],p['warn'],p['bad']]
    app.css.load_from_string(native_css(p,d,app.colors))
    if getattr(app,'uds_nav',None):app.uds_nav.configure()
    if getattr(app,'uds_settings',None):
        app.uds_settings.sync_background()
        if app.page!='Settings':app.uds_settings.configure()

def native_css(p,d,colors):
    # GTK has no CSS backdrop-filter; use one translucent fill plus the
    # baseline reflection gradient, rim and soft external elevation.
    font_family=globals().get("FONT_FAMILY",'"Inter",sans-serif')
    bg,mid,end,ink,mut,ac,on,action=(p[k] for k in ('top','mid','end','ink','muted','accent','on','action'))
    edge,sel,soft,inner=(p[k] for k in ('edge','selection','soft','inner'))
    shadow=p['shadow'];faint=p['shadow_soft']
    card=f'linear-gradient(to bottom,{p["card_top"]},{p["card"]})'
    control=f'linear-gradient(to bottom,{p["control_top"]},{p["control"]})'
    chrome=f'linear-gradient(to bottom,{p["chrome_top"]},{p["chrome"]})'
    popup=f'linear-gradient(155deg,{p["popup_top"]},{p["popup_end"]})'
    depth1=f'0 1px 2px {faint},0 3px 7px {faint}'
    depth2=f'0 2px 5px {shadow},0 6px 15px {faint}'
    depth3=f'0 4px 12px {shadow},0 10px 28px {faint}'
    swatches=''
    for i,(name,*_) in enumerate(PALETTES):
        q=aui.material(name,d,100,100)
        swatches+=f"""
        .cf button.sw{i} {{background:linear-gradient(164deg,{q['top']},{q['mid']},{q['end']});color:{q['ink']};}}
        .cf button.sw{i} .swicon {{color:{q['action']};}}
        .cf button.sw{i}:hover,.cf button.sw{i}.chosen {{border-color:{q['accent']};}}
        .cf button.sw{i} .checkmark {{background:{q['accent']};color:{q['on']};border-radius:4px;padding:4px;}}"""
    return f"""
    window.cf {{background:linear-gradient(164deg,{bg} 0%,{mid} 47%,{end} 100%);color:{ink};font:14px {font_family};}}
    .cf headerbar {{background:linear-gradient(145deg,{p['bar_start']},{p['bar_end']});color:{ink};box-shadow:none;min-height:48px;border-bottom:1px solid {edge};padding:4px 12px;}}
    .cf windowcontrols button,.cf windowcontrols button image {{color:{ink};}}
    .cf .brand {{font-size:19px;font-weight:700;letter-spacing:-.35px;}}
    .cf .rail {{background:{chrome};border:1px solid {edge};border-radius:4px;padding:10px 8px;box-shadow:{depth1};margin-bottom:6px;}}
    .cf .page {{padding:14px 14px 24px;}}
    .cf .rail .nav,.cf .rail .navactive {{padding:7px 8px;min-height:26px;}}
    .cf .hero {{font-size:29px;font-weight:760;letter-spacing:-.9px;}}
    .cf .big {{font-size:25px;font-weight:740;letter-spacing:-.6px;}}
    .cf .title {{font-size:20px;font-weight:720;letter-spacing:-.45px;}}
    .cf .bold {{font-weight:700;}}
    .cf .small {{font-size:12px;color:{mut};}}
    .cf .dim {{color:{mut};font-size:14px;}}
    .cf .tag {{font-size:13px;color:{action};font-weight:650;}}
    .cf .pill {{margin:2px 0;background:{soft};padding:5px 10px;border-radius:4px;color:{action};font-weight:650;font-size:13px;}}
    .cf button,.cf entry,.cf searchentry,.cf spinbutton,.cf dropdown button,.cf popover contents,.cf listview row,.cf listbox row,.cf textview,.cf scrollbar slider,.cf tooltip,.cf frame,.cf scale slider,.cf checkbutton check,.cf switch,.cf switch slider,.cf calendar,.cf menubutton button,.cf separator,.cf .dock-preview {{border-radius:4px;}}
    .cf .card,.cf .tile,.cf .banner {{color:{ink};border-radius:4px;background:{card};padding:12px;border:1px solid {edge};box-shadow:{depth2};}}
    .cf .tile:hover {{border-color:{sel};box-shadow:{depth1};}}
    .cf .tile {{padding:12px;}}
    .cf .quiet,.cf .nav,.cf .soft,.cf .primary,.cf .selected,.cf .navactive,.cf .media,.cf .action,.cf .danger,.cf .flatrow {{
       background:transparent;color:{ink};padding:9px 11px;border:1px solid transparent;box-shadow:none;border-radius:4px;outline-offset:1px;}}
    .cf .quiet,.cf .action {{color:{action};padding:8px;}}
    .cf .nav,.cf .navactive {{min-height:20px;padding:8px 9px;color:{mut};}}
    .cf .rail .dock-label {{font-weight:650;}}
    .cf .navactive,.cf .selected,.cf .dock-preview {{color:{action};background:{soft};border-color:{sel};font-weight:700;}}
    .cf .dock-scrubbing .navactive:not(.dock-preview),.cf .dock-scrubbing .selected:not(.dock-preview),.cf .dock-scrubbing .primary:not(.dock-preview) {{background:transparent;border-color:transparent;color:{mut};box-shadow:none;}}
    .cf .dock-label {{font-size:11px;font-weight:650;}}
    .cf .pencil {{min-width:34px;min-height:34px;padding:6px;margin:2px;}}
    .cf .soft {{background:{control};border-color:{edge};font-weight:600;box-shadow:{depth1};}}
    .cf .danger {{color:{on};background:{p['bad']};border-color:{p['bad']};font-weight:700;}}
    .cf .flatrow {{padding:9px 7px;}}
    .cf .soft:hover,.cf .quiet:hover,.cf .action:hover,.cf .nav:hover,.cf .flatrow:hover {{background:{soft};border-color:{sel};color:{ink};box-shadow:none;}}
    .cf .primary {{background:{ac};border-color:{ac};color:{on};font-weight:700;min-height:22px;padding:10px 15px;}}
    .cf .primary:hover {{background:shade({ac},.92);}}
    .cf button:focus,.cf entry:focus,.cf dropdown > button:focus {{outline:2px solid {ac};outline-offset:1px;}}
    .cf button:disabled {{opacity:.45;box-shadow:none;}}
    .cf .media {{color:white;padding:7px;background:transparent;}}
    .cf .media:hover {{background:rgba(255,255,255,.19);}}
    .cf .tools {{background:{chrome};border:1px solid {edge};border-radius:4px;padding:6px;}}
    .cf .stage {{background:#06080f;border-radius:4px;color:white;}}
    .cf .hud {{background:linear-gradient(155deg,#162C38,#101A26);color:white;border-radius:4px;padding:8px 12px;border:1px solid rgba(255,255,255,.30);box-shadow:{depth2};}}
    .cf .drawer {{background:{card};border-radius:4px;padding:11px;border:1px solid {edge};}}
    .cf .note,.cf .note text {{background:transparent;color:{ink};caret-color:{ac};}}
    .cf .note {{padding:10px;border:1px solid {sel};border-radius:4px;background:{control};}}
    .cf .callout {{background:{soft};border:1px solid {sel};border-radius:4px;padding:14px;}}
    .cf .toast {{padding:12px 17px;background:{popup};color:{ink};border:1px solid {edge};border-radius:4px;font-weight:600;box-shadow:{depth3};}}
    .cf entry,.cf searchentry,.cf dropdown > button,.cf spinbutton {{background:{control};padding:7px 10px;color:{ink};border:1px solid {sel};box-shadow:none;border-radius:4px;caret-color:{ac};}}
    .cf entry placeholder,.cf searchentry placeholder {{color:{mut};}}
    .cf entry:focus,.cf searchentry:focus {{border-color:{ac};}}
    .cf popover contents,.cf dropdown popover contents {{color:{ink};background:{popup};padding:6px;border:1px solid {edge};border-radius:4px;box-shadow:{depth3};}}
    .cf popover arrow {{background:{p['popup_start']};border-color:{edge};}}
    .cf popover row {{color:{ink};border:1px solid transparent;border-radius:4px;padding:5px;}}
    .cf popover row:selected,.cf popover row:hover {{background:{soft};color:{action};border-color:{sel};}}
    .cf progressbar trough,.cf scale trough {{margin:0;min-width:0;border:none;box-shadow:none;background:{inner};border-radius:99px;min-height:6px;}}
    .cf progressbar progress,.cf scale highlight {{margin:0;min-width:0;border:none;box-shadow:none;background:{ac};min-height:6px;border-radius:99px;}}
    .cf scale slider {{background:{ac};min-width:15px;min-height:15px;margin:-5px;box-shadow:none;border-radius:99px;}}
    .cf .hud scale trough {{background:rgba(255,255,255,.36);}}
    .cf .hud scale highlight,.cf .hud scale slider {{background:white;}}
    .cf separator {{background:{inner};}}
    .cf paned > separator {{background:transparent;min-width:9px;min-height:7px;}}
    .cf checkbutton check {{background:{p['checklist']};border:1px solid {sel};border-radius:4px;min-height:18px;min-width:18px;}}
    .cf checkbutton check:checked,.cf switch:checked {{background:{ac};color:{on};border-color:{ac};}}
    .cf switch {{background:{inner};border:1px solid {edge};border-radius:99px;box-shadow:none;}}
    .cf switch slider {{background:white;border-radius:99px;box-shadow:{depth1};}}
    .cf calendar {{background:{p['popup_control']};color:{ink};border:1px solid {edge};border-radius:4px;padding:6px;}}
    .cf calendar label.day-number:selected {{background:{ac};color:{on};border-radius:4px;}}
    .cf .chip {{border-radius:4px;padding:10px;}}
    .cf .section {{font-size:17px;font-weight:700;}}
    .cf .plain {{color:{action};background:{soft};border:1px solid {sel};padding:8px 13px;border-radius:4px;}}
    .cf button.swatch {{border-radius:4px;padding:12px 14px;box-shadow:none;border:1px solid {edge};font-size:14px;}}
    .cf .step {{background:{control};color:{ink};border:1px solid {edge};box-shadow:none;padding:10px 6px;border-radius:4px;}}
    .cf .step:hover {{background:{soft};border-color:{sel};}}
    .cf .today {{border:1px solid {ac};}}
    .cf .focusday {{background:{ac};color:{on};}}
    .cf .focusday label {{color:{on};}}
    .cf .banner {{padding:18px 22px;}}
    .cf .banner .eyebrow {{color:{action};}}
    .cf .banner .big {{font-size:26px;letter-spacing:-.85px;}}
    .cf .eyebrow {{font-size:12px;letter-spacing:1px;font-weight:700;}}
    .cf .flash {{font-size:24px;font-weight:700;}}
    .cf .answer {{font-size:19px;}}
    .cf .compact {{padding:10px 14px;}}
    .cf.dialog {{background:{popup};color:{ink};border:1px solid {edge};border-radius:4px;}}
    .cf.dialog headerbar {{background:transparent;border-bottom:1px solid {p['popup_divider']};box-shadow:none;min-height:42px;}}
    .cf.dialog .dialog-content {{background:transparent;padding:15px 16px 16px;}}
    .cf.dialog .soft,.cf.dialog entry,.cf.dialog searchentry,.cf.dialog dropdown > button,.cf.dialog spinbutton,.cf.dialog .note {{
       background:{p['popup_control']};box-shadow:none;}}
    .cf.dialog .card,.cf.dialog .tile {{background:{p['popup_control']};box-shadow:none;}}
    .cf .dock-scrubbing button.dock-preview {{background:{soft};border-color:{sel};color:{action};box-shadow:none;}}
    tooltip.background {{border-radius:4px;background:{popup};color:{ink};border:1px solid {edge};}}
    """+swatches+''.join(f'.cf .tone{i} {{background:alpha({v},.11);color:{v};}} .cf .tone{i} progress {{background:{v};}}' for i,v in enumerate(colors))

class Dialogs:
    def toast(self,msg):
        self.toast_no+=1;idx=self.toast_no
        self.toast_label.set_text(msg);self.toast_label.set_visible(True)
        def hide():
            if idx==self.toast_no:self.toast_label.set_visible(False)
            return False
        GLib.timeout_add(3200,hide)
    def dialog(self,title,width=470,height=-1):
        w=style(Gtk.Window(transient_for=self.win,modal=True,title=title,default_width=width,default_height=height),'cf','dialog')
        header=Gtk.HeaderBar();header.set_title_widget(lab(title,'title',True));w.set_titlebar(header)
        content=col(gap=12,css='dialog-content');w.set_child(content)
        return w,content
    def edit(self,title,fields,callback,action='Save'):
        win,b=self.dialog(title);entries=[]
        for name,val in fields:
            e=Gtk.Entry(text=val,hexpand=True);b.append(col(lab(name,'dim'),e,gap=6));entries.append(e)
        def done():
            values=[e.get_text().strip() for e in entries]
            if values and not values[0]:entries[0].grab_focus();return
            if callback(*values)!=False:win.close()
        for e in entries:e.connect('activate',lambda *_:done())
        b.append(row(spacer(),btn('Cancel',win.close),btn(action,done,None,'primary')))
        win.present()
    def confirm(self,title,details,action,fn):
        w,b=self.dialog(title);b.append(lab(details,None,True,True))
        def run():w.close();fn()
        b.append(row(spacer(),btn('Cancel',w.close),btn(action,run,None,'danger')));w.present()
    def choose(self,title,fn,folder=False,save=None):
        d=Gtk.FileDialog(title=title)
        if save:d.set_initial_name(save)
        kind='save' if save else 'select_folder' if folder else 'open'
        def reply(obj,result):
            try:
                f=getattr(obj,kind+'_finish')(result)
                if f.get_path():fn(Path(f.get_path()))
                else:self.toast('Select a local path.')
            except GLib.Error:pass
            except Exception as ex:self.toast(str(ex))
        getattr(d,kind)(self.win,None,reply)
    def launch(self,p):
        if not p.exists():self.toast('File is unavailable. Reconnect the drive or rescan.');return
        f=Gio.File.new_for_path(str(p))
        def result(obj,res):
            try:obj.launch_finish(res)
            except GLib.Error:self.toast('Could not open this file.')
        Gtk.FileLauncher.new(f).launch(self.win,None,result)
