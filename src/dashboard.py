from collections import defaultdict
from ui import *
import ui as native_ui
from model import periods,span,dt,course_label
def paint(cr,clr,alpha=1):cr.set_source_rgba(*rgb(clr),alpha)
def text(cr,x,y,s,clr,size=12,bold=False,align=0):
    paint(cr,clr)
    layout=PangoCairo.create_layout(cr)
    desc=Pango.FontDescription()
    desc.set_family('Inter' if native_ui.FONT_FAMILY.startswith('"Inter"') else 'Sans')
    desc.set_absolute_size(size*Pango.SCALE)
    desc.set_weight(Pango.Weight.BOLD if bold else Pango.Weight.NORMAL)
    layout.set_font_description(desc);layout.set_text(str(s),-1)
    width=layout.get_pixel_size()[0]
    cr.move_to(x-align*width,y-layout.get_baseline()/Pango.SCALE);PangoCairo.show_layout(cr,layout)
def rect(cr,x,y,w,h,r=4):
    r=max(0,min(4,r,w/2,h/2))
    cr.new_sub_path()
    for a,b,k in ((x+w-r,y+r,-1),(x+w-r,y+h-r,0),(x+r,y+h-r,1),(x+r,y+r,2)):cr.arc(a,b,r,k*math.pi/2,(k+1)*math.pi/2)
    cr.close_path();cr.fill()
def dot(cr,x,y,r):
    cr.arc(x,y,r,0,math.tau);cr.fill()
def draw(h,fn,w=0):
    area=Gtk.DrawingArea(content_height=h,content_width=w,hexpand=not w);area.set_draw_func(fn);return area
def line(cr,xy):
    cr.move_to(*xy[0])
    for (x,y),(a,b) in zip(xy,xy[1:]):cr.curve_to(x+.41*(a-x),y,a-.41*(a-x),b,a,b)
def hover(w,motion,leave,click):
    m=Gtk.EventControllerMotion();m.connect('motion',lambda g,x,y:motion(x,y));m.connect('leave',lambda *_:leave());w.add_controller(m)
    g=Gtk.GestureClick();g.connect('released',lambda g,n,x,y:click(x,y));w.add_controller(g);w.set_cursor_from_name('pointer')

class Dashboard:
    def graph(self,series,counts=False):
        hot=[-1];ac=self.colors[1] if counts else self.accent
        phase=[1.]
        def animate(widget):
            if not widget.get_settings().get_property('gtk-enable-animations'):return
            start=time.monotonic();phase[0]=0
            def frame(w,clock):
                fraction=min(1.,(time.monotonic()-start)/.36)
                phase[0]=1.-(1.-fraction)**3
                w.queue_draw()
                return fraction<1
            widget.add_tick_callback(frame)
        def chart(widget,cr,w,h):
            factor=1 if counts else 60
            high=max(v[1] for v in series)/factor
            unit=60 if high>=180 and not counts else 1
            step=max(1,math.ceil(high/unit/4)) if high else (1 if counts else 15)
            if step>10:step=math.ceil(step/5)*5
            top=step*4;dx=(w-76)/(len(series)-1);base=h-30
            for j in range(5):
                v=j*step;y=base-(base-12)*j/4
                text(cr,2,y+4,str(v)+('' if counts else 'h' if unit==60 else 'm'),self.muted)
                paint(cr,self.muted,.16);cr.set_line_width(1);cr.move_to(48,y+.5);cr.line_to(w-21,y+.5);cr.stroke()
            xy=[]
            for j,(key,val,*_) in enumerate(series):
                x=51+dx*j;y=base-(base-12)*val/factor/unit/top*phase[0];xy.append((x,y))
                if dx>=51 or j%2==0 and j!=len(series)-2 or j==len(series)-1:
                    text(cr,x,h-6,key,ac if j==len(series)-1 else self.muted,12,j==len(series)-1,.5)
            line(cr,xy);cr.line_to(xy[-1][0],base);cr.line_to(xy[0][0],base);cr.close_path()
            g=cairo.LinearGradient(0,0,0,base);g.add_color_stop_rgba(0,*rgb(ac),.41);g.add_color_stop_rgba(1,*rgb(ac),.01);cr.set_source(g);cr.fill()
            paint(cr,ac);cr.set_line_width(2.7);line(cr,xy);cr.stroke()
            n=hot[0] if hot[0]>=0 else len(series)-1;x,y=xy[n]
            paint(cr,ac,.18);dot(cr,x,y,10);paint(cr,ac);dot(cr,x,y,4.8)
            if hot[0]>=0:
                paint(cr,ac,.65);cr.set_line_width(1);cr.move_to(x,6);cr.line_to(x,base);cr.stroke()
                s=series[n][0]+'  ·  '+(str(series[n][1])+' done' if counts else span(series[n][1]))
                px=min(w-148,max(0,x-72));py=10 if y>60 else base-44
                paint(cr,self.ink);rect(cr,px,py,146,32,10)
                text(cr,px+73,py+21,s,'#101b31' if self.dark else '#ffffff',13,True,.5)
            elif not high:text(cr,w/2,base/2,'Complete a lecture to start tracking' if counts else 'Play a lecture to start tracking',self.muted,14,False,.5)
        plot=draw(181,chart);plot.connect('map',animate)
        def pick(x,y):return min(len(series)-1,max(0,round((x-51)/max(1,plot.get_width()-76)*(len(series)-1))))
        def sethot(v):hot[0]=v;plot.queue_draw()
        hover(plot,lambda x,y:sethot(pick(x,y)),lambda:sethot(-1),lambda x,y:self.period_detail(*series[pick(x,y)][2:],counts))
        return plot
    def period_detail(self,a,b,counts=False):
        win,content=self.dialog(a.strftime('%d %b %Y')+(' – '+(b-dt.timedelta(days=1)).strftime('%d %b %Y') if (b-a).days>1 else ''),490,350)
        values=self.store.all("""select c.title,sum(a.secs) total from activity a join lessons l on a.lesson=l.id join courses c on l.course=c.id
          where a.day>=? and a.day<? and not c.hidden group by c.id order by total desc""",a.isoformat(),b.isoformat())
        if counts:
            values=self.store.all("""select c.title,count(*) total from lessons l join courses c on c.id=l.course where completed_on>=? and completed_on<? and l.done and l.present and not c.hidden group by c.id""",a.isoformat(),b.isoformat())
        total=sum(r['total'] for r in values)
        content.append(lab(f'{total} lectures completed' if counts else span(total)+' studied','big'))
        items=col()
        for name,secs in values:items.append(row(lab(name,'bold',True,True),lab(str(secs) if counts else span(secs),'tag'),css='card'))
        if not values:items.append(lab('No activity recorded in this period.','dim'))
        content.append(scrolled(items));win.present()
    def goal_widget(self,seconds,goal):
        ratio=seconds/(60*goal)
        def render(w,cr,width,h):
            x=width/2;y=h/2;r=min(x,y)-11
            cr.set_line_cap(cairo.LINE_CAP_ROUND);cr.set_line_width(12);paint(cr,self.muted,.16);cr.arc(x,y,r,0,math.tau);cr.stroke()
            g=cairo.LinearGradient(x-r,0,x+r,h);g.add_color_stop_rgb(0,*rgb(self.accent));g.add_color_stop_rgb(1,*rgb(self.colors[1]));cr.set_source(g)
            if ratio>0:cr.arc(x,y,r,-math.pi/2,math.tau*min(ratio,1)-math.pi/2);cr.stroke()
            text(cr,x,y+3,f'{int(ratio*100)}%',self.ink,29,True,.5);text(cr,x,y+23,'of goal',self.muted,13,False,.5)
        v=lab(f'{int(seconds/60)} of {goal} minutes','bold');v.set_halign(CENTER)
        return col(row(lab('Daily goal','title',True),ib('document-edit','Edit daily goal',self.edit_goal)),draw(143,render),v,gap=10,css='card')
    def edit_goal(self):
        def apply(s):
            if not s.isdigit() or not 1<=int(s)<=1440:return False
            self.store.set('goal',int(s));self.redraw()
        self.edit('Daily study goal',[('Minutes per day (1–1,440)',str(self.store.get('goal',60)))],apply)
    def heatmap(self,daily,today,goal):
        start=today-dt.timedelta(days=today.weekday()+52*7);active=[None];geo=[1,1]
        def render(w,cr,width,height):
            dx=(width-43)/53;dy=(height-24)/7;geo[:]=[dx,dy]
            for j,k in ((0,'Mon'),(2,'Wed'),(4,'Fri'),(6,'Sun')):text(cr,0,24+dy*j+dy*.74,k,self.muted,11)
            prev=None
            for i in range(53):
                d=start+dt.timedelta(days=i*7)
                if prev!=d.month and i<52:
                    text(cr,41+i*dx,13,d.strftime('%b'),self.muted,12);prev=d.month
                for j in range(7):
                    day=d+dt.timedelta(days=j)
                    if day>today:break
                    dur=daily.get(day,0)
                    paint(cr,self.muted,.15) if not dur else paint(cr,self.accent,min(1,.23+.2*int(4*dur/(60*goal))))
                    if active[0]==day:paint(cr,self.colors[1])
                    rect(cr,41+dx*i,24+dy*j,max(2,dx-3),dy-3,2.5)
        plot=draw(132,render)
        label=lab('','dim')
        def pick(x,y):
            i,j=int((x-41)//geo[0]),int((y-24)//geo[1]);d=start+dt.timedelta(days=i*7+j)
            if 0<=i<53 and 0<=j<7 and d<=today:return d
        def activate(d):
            active[0]=d
            label.set_text(d.strftime('%d %b %Y')+'   ·   '+span(daily.get(d,0)) if d else f'{sum(start<=k<=today and v>0 for k,v in daily.items())} active days')
            plot.queue_draw()
        activate(None)
        hover(plot,lambda x,y:activate(pick(x,y)),lambda:activate(None),lambda x,y:self.period_detail(pick(x,y),pick(x,y)+dt.timedelta(days=1)) if pick(x,y) else None)
        def legend(w,cr,x,h):
            for i in range(5):paint(cr,self.accent,.13+i*.215);rect(cr,i*16,(h-12)/2,12,12,2)
        return col(row(lab('Study calendar','title'),label,spacer(),lab('Less','small'),draw(21,legend,78),lab('More','small')),plot,css='card')
    def customize(self):
        w,b=self.dialog('Customise dashboard')
        for k,s in [('summary','Study totals'),('trend','Study time graph'),('goalcard','Daily goal'),('calendar','Study calendar'),('distribution','Time by subject'),('completion','Course progress'),('continue','Continue learning'),('shortcuts','Study shortcuts')]:
            def change(v,k=k):self.store.set(k,v);self.redraw()
            b.append(row(lab(s,None,True),toggle(self.store.get(k,True),change)))
        b.append(btn('Done',w.close,None,'primary'));w.present()
    def dashboard(self,base):
        db=self.store;courses=db.courses();daily,subjects=db.stats()
        today=dt.date.today();goal=db.get('goal',60)
        hour=dt.datetime.now().hour
        name=db.get('name','Avanish')
        hello='Good '+('morning' if hour<12 else 'afternoon' if hour<17 else 'evening')
        greeting=grow(col(lab(hello+', '+name,'hero',True),lab(today.strftime('%A, %d %B %Y'),'dim'),gap=2))
        top=row(greeting,ib('preferences-other','Customise dashboard',self.customize,'soft'))
        base.append(top)
        if not courses or db.get('continue',True):
            from artwork import resume_banner
            base.append(resume_banner(self,courses))
        if db.get('shortcuts',True):
            day=today.isoformat()
            todo=db.one("select count(*) from plan p join lessons l on l.id=p.lesson join courses c on l.course=c.id where l.present and not c.hidden and not l.done and p.day<=?",day)[0]
            due=db.one('select count(*) from cards where due<=?',day)[0]
            week=sum(daily.get(today-dt.timedelta(days=i),0) for i in range(7))
            shortcuts=row(gap=13);shortcuts.set_homogeneous(True)
            def visit(screen):
                if screen=='Planner':self.plan_day=today
                if screen=='Insights':db.set('range',0)
                self.go(screen)
            for icon,label,value,screen in [('x-office-calendar','Due lectures',str(todo),'Planner'),('view-paged','Cards to review',str(due),'Flashcards'),('view-sort-ascending','Last 7 days',span(week),'Insights')]:
                b=tile(row(ic(icon),lab(label,'bold',True),lab(value,'tag'),ic('go-next',15)),lambda name=screen:visit(name))
                b.add_css_class('compact');b.set_hexpand(True);shortcuts.append(b)
            base.append(shortcuts)
        streak=0;day=today if daily.get(today) else today-dt.timedelta(days=1)
        while daily.get(day,0)>0:streak+=1;day-=dt.timedelta(days=1)
        total=sum(r['n'] for r in courses);done=sum(r['complete'] for r in courses)
        remaining=sum(r['remaining'] for r in courses)
        if db.get('summary',True):
            stats=row(gap=13);stats.set_homogeneous(True)
            for i,(name,val,symbol) in enumerate([('Total study time',span(sum(daily.values())),'preferences-system-time'),('Lectures done',f'{done} / {total}','object-select'),('Current streak',str(streak)+(' day' if streak==1 else ' days'),'weather-clear'),('Time remaining',span(remaining),'alarm')]):
                glyph=style(ic(symbol,21),'chip','tone'+str(i));glyph.set_valign(CENTER)
                stats.append(row(glyph,grow(col(lab(name,'dim'),lab(val,'big'),gap=1)),gap=13,css='card'))
            base.append(stats)
        panels=row(gap=16)
        if db.get('trend',True):
            mode=db.get('period',0);counts=db.get('metric',0);data=periods(db.completions() if counts else daily,mode,today)
            def period(i):db.set('period',i);self.redraw()
            def metric(i):db.set('metric',i);self.redraw()
            totalval=sum(d[1] for d in data)
            a=row(choice(['Study time','Lectures done'],counts,metric),lab((str(totalval)+' done') if counts else span(totalval),'pill'),spacer(),choice(['Daily','Weekly','Monthly','Yearly'],mode,period))
            panels.append(grow(col(a,self.graph(data,counts),css='card')))
        if db.get('goalcard',True):
            v=self.goal_widget(daily.get(today,0),goal);v.set_hexpand(False);v.set_size_request(256,-1);panels.append(v)
        if panels.get_first_child():base.append(panels)
        if db.get('calendar',True):base.append(self.heatmap(daily,today,goal))
        bottom=row(gap=16);bottom.set_homogeneous(True)
        for key,t in [('distribution','Time by subject'),('completion','Course progress')]:
            if not db.get(key,True):continue
            box=col(row(lab(t,'title',True),ib('go-next','Open library',lambda:self.go('Library'))),css='card')
            course_time=defaultdict(float)
            for r in courses:course_time[r['tags'].split(',')[0].strip() or course_label(r)]+=subjects.get(r['id'],0)
            if key=='distribution':
                for i,(label,dur) in enumerate(sorted(course_time.items(),key=lambda p:-p[1])[:6]):
                    f=dur/max(1,sum(course_time.values()))
                    box.append(col(row(lab(label,'bold',True),lab(span(dur)+'   ·   '+f'{f:.0%}','dim')),style(bar(f),'tone'+str(i%5)),gap=7))
            else:
                for i,r in enumerate(courses[:6]):
                    f=r['complete']/r['n'];target=math.ceil(r['remaining']/60/goal)
                    desc=('~'+str(target)+'d at goal    ' if target else '')+f"{r['complete']}/{r['n']}   ·   {f:.0%}"
                    box.append(tile(col(row(lab(course_label(r),'bold',True),lab(desc,'dim')),bar(f),gap=6),lambda k=r['id']:self.course_page(k),'flatrow'))
            if not courses:box.append(lab('Add a course to see your breakdown.','dim'))
            bottom.append(box)
        if bottom.get_first_child():base.append(bottom)
