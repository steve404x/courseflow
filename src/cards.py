# SPDX-License-Identifier: MIT OR GPL-3.0-only
"""Local flashcards, spaced review, and timestamped study notes."""
from ui import *
from model import dt,clock
from learning import interval,DAY
import csv

def matches(search,*parts):
    text=' '.join(str(f or '') for f in parts).casefold()
    return all(q in text for q in search.casefold().split())

def textarea(body,height):
    t=style(Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR),'note')
    t.get_buffer().set_text(body)
    pane=scrolled(t,height);pane.set_vexpand(False)
    def get():
        buf=t.get_buffer()
        return buf.get_text(*buf.get_bounds(),False).strip()
    return pane,get

def csv_sheet(path,records):
    with path.open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.writer(out)
        for record in records:
            writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v for v in record])

class Flashcards:
    def card_editor(self,lesson=None,at=None,answer='',existing=None):
        player=self.player
        if player:player.pause()
        win,b=self.dialog('Edit flashcard' if existing else 'New flashcard',515)
        question,getq=textarea(existing['front'] if existing else '',78)
        back,geta=textarea(existing['back'] if existing else answer,115)
        if lesson:
            item=self.store.lesson(lesson)
            if item:b.append(lab(item['name']+'   ·   '+clock(at),'tag',True))
        b.append(lab('Question','bold'));b.append(question);b.append(lab('Answer','bold'));b.append(back)
        error=lab('','dim',True)
        def save():
            try:self.store.save_card(getq(),geta(),lesson,at,existing['id'] if existing else None)
            except ValueError as exc:error.set_text(str(exc));return
            win.close();self.toast('Flashcard saved')
            if self.page not in ('Player','Notebook'):self.redraw()
        b.append(row(error,btn('Cancel',win.close),btn('Save card',save,None,'primary')));win.present()
        question.get_child().grab_focus()
    def review_cards(self,deck):
        if not deck:return
        db=self.store
        queue=list(deck);total=len(queue);history=[]
        win,b=self.dialog('Review flashcards',660,475)
        def render(reveal=False):
            clear(b)
            def undo():
                record,old,repeated=history.pop()
                if db.undo_grade(record):
                    if repeated:queue.pop()
                    queue.insert(0,old)
                render()
            b.append(row(lab(f'{total-len(queue)} of {total} reviewed','tag',True),
                         btn('Undo',undo,'edit-undo') if history else None,btn('Close',win.close)))
            b.append(bar((total-len(queue))/total))
            if not queue:
                b.append(col(lab('Review complete','hero'),lab('Your next review dates are saved.','dim'),css='card'))
                b.append(btn('Done',win.close,None,'primary'));return
            card=queue[0]
            def jump():
                win.close();self.play(card['lesson'],card['at'])
            b.append(row(lab(card['title'] or 'Personal cards','tag',True),
                         btn(clock(card['at']),jump,'media-playback-start') if card['present'] else None))
            body=col(lab('QUESTION','eyebrow'),lab(card['front'],'flash',True,True),css='card',gap=15)
            if reveal:
                body.append(Gtk.Separator());body.append(lab('ANSWER','eyebrow'));body.append(lab(card['back'],'answer',True,True))
            b.append(scrolled(body,190))
            if not reveal:
                b.append(btn('Show answer',lambda:render(True),'view-reveal','primary'));return
            def grade(n):
                r=db.rate_card(card['id'],n,dt.date.today());queue.pop(0)
                if r is not None:
                    if not n:queue.append(card)
                    history.append((r,card,not n))
                render()
            grades=row(gap=8);grades.set_homogeneous(True)
            for i,key in enumerate(('Again','Hard','Good','Easy')):
                days=interval(card['interval'],i)
                label='Now' if i==0 else str(days)+(' day' if days==1 else ' days')
                grades.append(btn(key+'  ·  '+label,lambda g=i:grade(g),None,'primary' if i==2 else 'soft'))
            b.append(grades)
        win.connect('close-request',lambda *_: self.redraw() if not self.closing and self.page=='Flashcards' else False)
        render();win.present()
    def flashcards(self,b):
        db=self.store;cards=db.deck();today=dt.date.today().isoformat()
        due=[c for c in cards if c['due']<=today]
        reviewed=db.one('select count(distinct card) from reviews where day=?',today)[0]
        def export(p):
            if p.resolve()==db.path.resolve():raise ValueError('Choose another file.')
            csv_sheet(p,[('Question','Answer','Course','Lecture','Time','Next review')]+[(c['front'],c['back'],c['title'],c['name'],clock(c['at']) if c['lesson'] else '',c['due']) for c in cards]);self.toast('Flashcards exported')
        b.append(row(lab('Flashcards','hero',True),btn('Export CSV',lambda:self.choose('Export cards',export,save='CourseFlow-cards.csv'),'document-save') if cards else None,
                     btn('New card',self.card_editor,'list-add','primary')))
        action=btn('Review now',lambda:self.review_cards(due),'media-playback-start','primary');action.set_sensitive(bool(due))
        b.append(row(grow(col(lab(str(len(due))+' due for review','big'),lab(str(len(cards))+(' card' if len(cards)==1 else ' cards')+f'    ·    {reviewed} reviewed today','dim'),gap=5)),action,css='card'))
        if not cards:
            b.append(lab('Create a card here, use a saved note or press Q during a lecture. Each rating sets the next review date.','dim',True,True));return
        search=Gtk.SearchEntry(placeholder_text='Search questions, answers or courses',hexpand=True)
        results=col();limit=[40];mode=[0]
        def refresh(*_):
            clear(results)
            chosen=[c for c in cards if (mode[0]==0 or (c['due']<=today)==(mode[0]==1))
                  and matches(search.get_text(),c['front'],c['back'],c['title'],c['name'])]
            def remove(i):
                db.do('delete from cards where id=?',i);self.redraw()
            for c in chosen[:limit[0]]:
                meta=(c['title'] or 'Personal cards')+'    ·    '+('Due now' if c['due']<=today else 'Due '+dt.date.fromisoformat(c['due']).strftime('%d %b %Y'))
                answer=lab(c['back'],'dim',True,True);answer.set_visible(False)
                def show(a=answer):a.set_visible(not a.get_visible())
                detail=col(lab(meta,'tag',True),lab(c['front'],'bold',True,True),answer,gap=7)
                controls=row(grow(tile(detail,show,'flatrow','Show or hide answer')),
                    btn(clock(c['at']),lambda x=c:self.play(x['lesson'],x['at']),'media-playback-start') if c['present'] else None,
                    ib('document-edit','Edit flashcard',lambda x=c:self.card_editor(x['lesson'],x['at'],existing=x)),
                    ib('edit-delete','Delete card',lambda i=c['id']:self.confirm('Delete flashcard?','This also removes the card’s review history.','Delete',lambda:remove(i))),css='card')
                controls.add_css_class('compact');results.append(controls)
            def more():limit[0]+=40;refresh()
            if not chosen:results.append(lab('No matching flashcards.','dim'))
            elif len(chosen)>limit[0]:results.append(btn('Show more',more))
        def choose(n):mode[0]=n;refresh()
        b.append(row(search,choice(['All cards','Due','Upcoming'],0,choose)));b.append(results)
        search.connect('search-changed',refresh);refresh()
    def marks(self,base):
        db=self.store;items=db.notebook()
        drafts=db.all("""select d.*,l.name,c.title from drafts d join lessons l on l.id=d.lesson join courses c on c.id=l.course
                  where l.present and not c.hidden order by l.last desc""")
        def export(path):
            if path.resolve()==db.path.resolve():raise ValueError('Choose another file.')
            def note(r):return f"## {r['title']} / {r['name']}\n\n{clock(r['at'])} · {r['kind']}\n\n{r['body']}\n\n"
            path.write_text(''.join(note(r) for r in visible()),encoding='utf-8');self.toast('Selected notes exported')
        base.append(row(lab('Notebook','hero',True),btn('Export Markdown',lambda:self.choose('Export current selection',export,save='CourseFlow.md'),'document-save') if items else None))
        if drafts:
            fold=Gtk.Expander(label=f'Unfinished notes  ·  {len(drafts)}')
            entries=col()
            def resume(m):
                self.play(m['lesson'],m['at'])
                if self.player:self.player.show_panel('Notes')
            for m in drafts:
                entries.append(tile(row(lab(m['name']+'   ·   '+m['body'].splitlines()[0],'bold',True),lab('Resume draft','tag')),lambda m=m:resume(m)))
            fold.set_child(entries);base.append(fold)
        if not items:
            base.append(lab('Press B during a lecture to add a bookmark, or save a timestamped note from the player.','dim',True,True));return
        search=Gtk.SearchEntry(placeholder_text='Search notes, bookmarks and lectures',hexpand=True)
        search.set_text(getattr(self,'mark_query',''))
        mode=getattr(self,'mark_mode',0);selected=getattr(self,'mark_course',None)
        courses={i['course']:i['title'] for i in items};keys=[None]+sorted(courses,key=courses.get)
        if selected not in keys:selected=None
        results=col();limit=[50]
        def visible():
            words=search.get_text()
            return [i for i in items if (selected is None or i['course']==selected) and
                    (mode==0 or (mode==1 and i['starred']) or (mode==2 and i['kind']=='Note') or (mode==3 and i['kind']=='Bookmark'))
                    and matches(words,i['name'],i['body'],i['title'])]
        def refresh(*_):
            self.mark_query=search.get_text();clear(results);found=visible()
            def remove(i):db.do('delete from marks where id=?',i);self.redraw()
            def star(i):db.star(i);self.redraw()
            for m in found[:limit[0]]:
                info=col(lab(f"{m['kind']}    ·    {m['title']}   /   {m['name']}",'tag',True),lab(m['body'],'bold',True,True))
                results.append(row(ib('starred' if m['starred'] else 'non-starred','Toggle star',lambda i=m['id']:star(i)),
                    grow(info),btn(clock(m['at']),lambda m=m:self.play(m['lesson'],m['at']),'media-playback-start'),
                    ib('view-paged','Make flashcard',lambda m=m:self.card_editor(m['lesson'],m['at'],m['body'])),
                    ib('document-edit','Edit',lambda m=m:self.edit_mark(m)),ib('edit-delete','Delete',lambda i=m['id']:self.confirm('Delete entry?','This removes the entry from your notebook.','Delete',lambda:remove(i))),css='card'))
            def more():limit[0]+=50;refresh()
            if not found:results.append(lab('No entries match these filters.','dim'))
            elif len(found)>limit[0]:results.append(btn('Show more',more))
        def filter_by(i):
            nonlocal mode
            mode=self.mark_mode=i;refresh()
        def course(i):
            nonlocal selected
            selected=self.mark_course=keys[i];refresh()
        courses_menu=choice(['All courses']+[(courses[k][:30]+'…' if len(courses[k])>32 else courses[k]) for k in keys[1:]],keys.index(selected),course);courses_menu.set_enable_search(True)
        base.append(row(search,choice(['All entries','Starred','Notes','Bookmarks'],mode,filter_by),courses_menu))
        base.append(results);search.connect('search-changed',refresh);refresh()
