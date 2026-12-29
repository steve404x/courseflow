# SPDX-License-Identifier: MIT OR GPL-3.0-only
"""Original scalable artwork on the course resume card."""
from ui import *
def illustration(app):
    area=Gtk.DrawingArea(content_width=285,content_height=110,valign=CENTER,halign=CENTER)
    def draw(w,c,width,height):
        c.scale(width/285,height/110)

        pale,blue,base,mid,deep,light=app.palette
        white='#ffffff'
        def color(h,a=1):
            if isinstance(h,cairo.Pattern):c.set_source(h)
            else:c.set_source_rgba(*rgb(h),a)
        def gradient(g,*stops):
            for t,h,a in stops:g.add_color_stop_rgba(t,*rgb(h),a)
            return g
        def shine(x1,y1,x2,y2,start,centre,end):
            return gradient(cairo.LinearGradient(x1,y1,x2,y2),(0,start,1),(.48,centre,1),(1,end,1))
        def bead(x,y,r):
            g=cairo.RadialGradient(x-r*.4,y-r*.4,0,x,y,r)
            color(gradient(g,(0,white,1),(.23,pale,.89),(.74,deep,.56),(1,white,.94)))
            c.arc(x,y,r,0,math.tau);c.fill_preserve();color(white,.72);c.set_line_width(.8);c.stroke()
        def line(x,y,u,v,h,r=1,a=1):
            color(h,a);c.set_line_width(r);c.move_to(x,y);c.line_to(u,v);c.stroke()
        def circle(x,y,r,h,a=1):
            color(h,a);c.arc(x,y,r,0,math.tau);c.fill()
        def poly(points,h):
            color(h);c.move_to(*points[0])
            for p in points[1:]:c.line_to(*p)
            c.close_path();c.fill()
        def curve(h,a,*segments):
            color(h,a);c.move_to(*segments[0])
            for p in segments[1:]:c.curve_to(*p)
            c.close_path();c.fill()
        for k in (0,1):
            c.save();c.translate(145,56);c.rotate(-.23+k*.09);c.scale(126,31+10*k)
            c.arc(0,0,1,0,math.tau);c.restore()
            color(gradient(cairo.LinearGradient(18,0,278,0),(0,white,.34),(.21,white,.94),(.6,white,.08),(.87,white,.77),(1,white,.22)))
            c.set_line_width(1.05);c.stroke()
        for x,y,r in [(46,90,4.5),(91,16,2.5),(260,49,5),(151,12,1.5),(37,53,3.7),(245,18,2.4)]:bead(x,y,r)
        for x,y,r in [(62,26,5),(236,64,5),(163,34,4),(125,22,3),(191,91,4),(16,53,4)]:
            poly([(x-r,y),(x-r*.22,y-r*.22),(x,y-r*1.3),(x+r*.22,y-r*.22),(x+r,y),(x+r*.22,y+r*.22),(x,y+r*1.3),(x-r*.22,y+r*.22)],white)
        c.save();c.translate(114,99);c.scale(1,.12)
        shadow=gradient(cairo.RadialGradient(0,0,2,0,0,93),(0,base,.48),(.46,base,.20),(1,base,0))
        circle(0,0,93,shadow);c.restore()
        def book(x,y,tone,shade,top):
            c.save();c.translate(x,y)
            poly([(0,0),(36,-15),(105,-8),(71,8)],top)
            poly([(0,0),(71,8),(71,19),(0,11)],shine(0,0,3,14,tone,shade,tone))
            poly([(71,8),(105,-8),(105,4),(71,19)],tone)
            poly([(71,10),(104,-6),(104,2),(71,17)],pale)
            line(76,13,103,0,blue,.7)
            for xx in (6,10,60,64):line(xx,xx*.11+.6,xx,xx*.11+10.3,top,1.5)
            line(23,8.1,46,10.6,'#ffffff',2.1,.75);c.restore()
        book(63,84,mix(deep,mid,.55),deep,light)
        book(55,72,mix(light,deep,.48),light,pale)
        book(61,61,deep,mix(blue,deep,.40),pale)
        # Open pages and bookmark.
        curve('#dbeaff',1,(55,53),(73,42,105,47,125,57),(143,43,167,46,189,53),(177,58,160,66,145,70),(124,64,107,66,95,71),(79,67,67,58,55,53))
        curve(shine(56,52,113,61,white,white,blue),1,(56,48),(78,40,107,44,125,57),(115,60,103,65,95,70),(87,60,70,51,56,48))
        curve(shine(110,48,184,47,blue,white,pale),1,(125,57),(142,41,166,41,187,49),(166,54,154,64,145,68),(130,62,109,64,95,70))
        for j in range(3):
            line(76+j*4,49+j*4,111-j*3,55+j*3,'#aec2da',1.1)
            line(134-j*5,55+j*3,165-j*5,48+j*3,mix(deep,white,.51),1.1)
        poly([(138,59),(145,58),(134,66),(134,80),(130,76),(126,79),(126,65)],deep)
        c.save();c.translate(202,38);c.rotate(.72)
        for x,sc,h in ((0,1,light),(0,.79,white),(0,.65,pale)):
            c.save();c.scale(sc,sc)
            curve(h,1,(0,65),(-3,51,-16,37,0,21),(16,37,3,51,0,65));c.restore()
        poly([(-9,4),(-22,20),(-22,34),(-10,25)],shine(-22,15,-10,18,light,deep,mid))
        poly([(9,4),(22,20),(22,34),(10,25)],shine(10,15,23,18,mid,deep,light))
        curve(shine(-14,0,14,0,blue,white,light),1,(0,-43),(-17,-23,-18,0,-10,25),(-4,28,4,28,10,25),(18,0,17,-23,0,-43))
        curve(shine(0,0,15,0,pale,blue,mix(blue,deep,.42)),1,(0,-43),(8,-22,9,5,1,27),(4,27,7,26,10,25),(18,0,17,-23,0,-43))
        curve(shine(-11,-22,11,-24,light,deep,mid),1,(-11,-22),(-8,-31,-4,-38,0,-43),(5,-37,9,-30,11,-22),(6,-19,-6,-19,-11,-22))
        circle(0,-7,10,shine(-10,-18,8,2,white,deep,white))
        circle(0,-7,7.6,shine(-4,-14,1,1,mid,deep,light));circle(-2,-10,2.6,white,.84)
        line(-12,4,-10,17,white,1.7,.65)
        line(-8,26,8,26,mid,3)
        poly([(-3,18),(0,10),(3,18),(0,34)],shine(-3,21,3,21,light,deep,mid))
        c.restore()
    area.set_draw_func(draw);return area

def resume_banner(app,courses):
    from model import course_label,clock
    db=app.store
    if not courses:
        text=col(lab('YOUR LIBRARY','eyebrow'),lab('Bring in your first course','big',True),
                 lab('Drop a course folder here or choose one from your computer.',None,True,True),gap=6)
        action=btn('Choose folder',app.import_menu,'folder-open','primary')
    else:
        c=max(courses,key=lambda r:(r['complete']<r['n'],r['recent']))
        lesson=db.resume(c['id'])
        if not lesson:return Gtk.Box()
        subtitle=course_label(c)+'    ·    '+str(c['complete'])+' of '+str(c['n'])+' complete'
        if 0<lesson['pos']<lesson['duration']-1:subtitle+='    ·    '+clock(lesson['pos'])
        text=col(lab('CONTINUE LEARNING' if c['recent'] else 'UP NEXT','eyebrow'),lab(lesson['name'],'big',True),
                 lab(subtitle,'dim',True),margins(bar(c['complete']/c['n']),0,4),gap=7)
        text.set_tooltip_text(lesson['name']+' — '+course_label(c))
        action=btn('Resume' if c['recent'] else 'Start course',lambda:app.play(lesson['id']),'media-playback-start','primary')
    text.set_valign(CENTER)
    return row(grow(text),action,illustration(app),css='banner',gap=24)
