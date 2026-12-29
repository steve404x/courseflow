# SPDX-License-Identifier: MIT OR GPL-3.0-only
from ui import *
from model import dt,span,course_label
from learning import DAY,summary,streaks
from cards import csv_sheet

class Insights:
    def insights(self,base):
        db=self.store;today=dt.date.today();goal=db.get('goal',60)
        daily,_=db.stats();completions=db.completions()
        current,best=streaks(daily,today)
        sizes=(7,30,90);index=db.get('range',1);n=sizes[index];start=today-(n-1)*DAY
        result=summary(daily,today,n,goal)
        def select(i):db.set('range',i);self.redraw(True)
        reviews={dt.date.fromisoformat(day):v for day,v in db.all('select day,count(*) from reviews group by day')}
        days=[start+DAY*i for i in range(n)]
        def export(path):
            if path.resolve()==db.path.resolve():raise ValueError('Choose another file.')
            csv_sheet(path,[('Date','Playback minutes','Goal minutes','Goal met','Lectures completed','Card ratings')]+[
                (d.isoformat(),round(daily.get(d,0)/60,2),goal,int(daily.get(d,0)>=goal*60),completions.get(d,0),reviews.get(d,0)) for d in days])
            self.toast('Daily activity exported')
        base.append(row(lab('Study insights','hero',True),choice(['Last 7 days','Last 30 days','Last 90 days'],index,select),
            btn('Export CSV',lambda:self.choose('Export daily activity',export,save='CourseFlow-activity.csv'),'document-save','primary')))
        total=result['total'];delta=total-result['previous']
        comparison=('+' if delta>0 else '−' if delta<0 else '')+span(abs(delta))+' vs prior '+str(n)+' days'
        def days_label(count):return str(count)+(' day' if count==1 else ' days')
        stats=row(gap=12);stats.set_homogeneous(True)
        for label,value,detail in [('Study time',span(total),comparison),('Active days',f"{result['active']} / {n}",'Average '+span(result['mean'])+' when active'),
                ('Goal reached',days_label(result['hit']),str(goal)+' min daily target'),('Best streak',days_label(best),days_label(current)+' currently')]:
            stats.append(col(lab(label,'dim',True),lab(value,'big',True),lab(detail,'tag',True),gap=6,css='card'))
        base.append(stats)
        metric=getattr(self,'insights_count',0)
        def choose(i):self.insights_count=i;self.redraw()
        src=completions if metric else daily
        size={7:1,30:3,90:9}[n];points=[]
        for i in range(0,n,size):
            d=days[i];points.append((d.strftime('%d %b'),sum(src.get(j,0) for j in days[i:i+size]),d,d+size*DAY))
        rated=sum(reviews.get(d,0) for d in days)
        completed=sum(completions.get(d,0) for d in days)
        sub=f"{completed} lecture"+('' if completed==1 else 's')+f" complete   ·   {rated} card rating"+('' if rated==1 else 's')
        graph=row(lab('Daily activity' if size==1 else f'Activity by {size}-day period','title',True),
            lab(sub,'dim'),
            choice(['Playback','Lectures done'],metric,choose))
        base.append(col(graph,self.graph(points,metric),css='card'))
        data=db.all("""select l.course,sum(a.secs) as total from activity a join lessons l on a.lesson=l.id
                    where a.day>=? and a.day<=? group by l.course""",start.isoformat(),today.isoformat())
        times=dict(data)
        courses=sorted(db.courses(),key=lambda r:-times.get(r['id'],0))
        panel=col(row(lab('Time by course','title',True),lab('Progress across all lectures','dim')),css='card')
        for i,c in enumerate(courses):
            ratio=c['complete']/c['n']
            seconds=times.get(c['id'],0)
            mins=c['remaining']/(c['speed'] or db.get('rate',1.))
            progress=style(bar(ratio),'tone'+str(i%5))
            panel.append(tile(col(row(lab(course_label(c),'bold',True),lab(span(seconds)+' studied','tag'),lab(f"{ratio:.0%} done    ·    ~{span(mins)} left at saved speed",'dim'),ic('go-next',16)),progress,gap=7),lambda k=c['id']:self.course_page(k),'flatrow'))
        if not courses:panel.append(lab('Add your first course to see its progress.','dim'))
        base.append(panel)
