"""CourseFlow appearance controls. No library data enters the theme file."""
from ui import *
import appearance as looks

from appearance import values

def load_style(db,path):
    with path.open('rb') as file:v=looks.decode(file.read(8193))
    db.set_many(v)
def save_style(db,path):
    if path.suffix.lower()!='.json' or path.is_symlink():
        raise ValueError('Choose a separate JSON file.')
    if path.exists() and path.samefile(db.path):raise ValueError('Choose a separate theme file.')
    path.write_bytes(looks.encode(**values(db)))

class Look:
    def system_changed(self,*_):
        if self.closing or values(self.store)['mode']!=2:return
        if self.dark!=Adw.StyleManager.get_default().get_dark():
            set_theme(self)
            if self.page!='Player':self.redraw()
    def uds_theme_file(self,export):
        db=self.store
        def load(f):
            try:load_style(db,f)
            except (ValueError,TypeError,KeyError,RecursionError):self.toast('Choose a valid Avanish theme file.');return
            set_theme(self)
            if self.uds_settings:self.uds_settings.configure(True)
            self.toast('Theme imported')
        def save(f):
            save_style(db,f);self.toast('Theme exported')
        if export:self.choose('Export theme',save,save=looks.FILENAME)
        else:self.choose('Import theme',load)
    def appearance(self,base):
        db=self.store;v=values(db)
        def render():
            set_theme(self)
            if self.page=='Settings':self.redraw()
        def select(k,x):db.set(k,x);render()
        def load(f):
            try:load_style(db,f)
            except (ValueError,TypeError,KeyError,RecursionError):self.toast('Choose a valid Avanish theme file.');return
            render();self.toast('Theme imported')
        def save(f):
            save_style(db,f);self.toast('Theme exported')
        def reset():db.set_many(looks.DEFAULTS);render();self.toast('Appearance reset')
        heading=row(lab('Appearance','title',True),
            btn('Import',lambda:self.choose('Import theme',load)),
            btn('Export',lambda:self.choose('Export theme',save,save=looks.FILENAME)),
            btn('Reset',reset))
        modes=row(lab('Mode','bold',True))
        for index,name in [(0,'Light'),(1,'Dark'),(2,'System')]:
            selected=v['mode']==index
            item=btn(name,lambda i=index:select('mode',i),None,'primary' if selected else 'soft')
            item.update_state([Gtk.AccessibleState.SELECTED],[int(selected)])
            modes.append(item)
        drag_select(modes,[(str(i),b) for i,b in enumerate(list(list_children(modes))[1:])],str(v['mode']),lambda k:select('mode',int(k)))
        grid=col(gap=8)
        for i,p in enumerate(PALETTES):
            if i%3==0:
                swatch_row=row(gap=8);swatch_row.set_homogeneous(True);grid.append(swatch_row)
            active=p[0]==v['glassTheme']
            check=style(ic('object-select',15),'checkmark')
            check.set_opacity(1. if active else 0.)
            symbol=style(ic('weather-clear',20),'swicon')
            symbol.set_halign(Gtk.Align.START)
            swatch=tile(col(symbol,row(lab(p[0],'bold',True),check),gap=9),
                        lambda name=p[0]:select('glassTheme',name),'swatch',p[0])
            swatch.add_css_class('sw'+str(i))
            swatch.update_state([Gtk.AccessibleState.SELECTED],[int(active)])
            if active:swatch.add_css_class('chosen')
            swatch_row.append(grow(swatch))
        panel=col(heading,modes,grid,css='card',gap=13)
        def slider(k,title):
            number=lab(str(v[k])+'%','bold');number.set_width_chars(5);number.set_xalign(1)
            label=lab(title);label.set_width_chars(20)
            track=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1)
            track.set_draw_value(False);track.set_value(v[k]);track.set_tooltip_text(title)
            def repaint():
                self.paint_pending=False
                if not self.closing:set_theme(self)
                return False
            def changed(*_):
                level=round(track.get_value());number.set_text(str(level)+'%')
                if self.closing:return
                db.set(k,level)
                if not getattr(self,'paint_pending',False):
                    self.paint_pending=True;GLib.timeout_add(36,repaint)
            track.connect('value-changed',changed)
            panel.append(row(label,grow(track),number))
        slider('colorIntensity','Colour intensity');slider('glassIntensity','Glass intensity')
        slider('reflectionIntensity','Reflection intensity');slider('shadowIntensity','Shadow intensity')
        base.append(panel)
