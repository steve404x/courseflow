# SPDX-License-Identifier: MIT OR GPL-3.0-only
"""Native GStreamer playback. Only contiguous playing samples add coverage."""
from ui import Gst,GLib
from model import Tracker,clock
from pathlib import Path
import time,json,math

class Engine:
    pipe=None
    pause_on_ready=False
    test_audio=False
    def start_media(self,at=None):
        r=self.item
        self.track=Tracker(json.loads(r['spans']))
        self.position=self.startpos=max(0.,at if at is not None else r['pos'] if self.db.get('restore',True) and r['pos']<r['duration']-1 else 0.)
        self.duration=r['duration']
        self.rate=self.course['speed'] or self.db.get('rate',1.)
        self.playing=False;self.ready=False;self.ended=False;self.error=None
        self.checkpoint=time.monotonic();self.hist=None;self.seeking=False
        self.sink=Gst.ElementFactory.make('gtk4paintablesink')
        self.pipe=p=Gst.ElementFactory.make('playbin')
        if not p or not self.sink:self.fail('Required GStreamer playback components are missing. Repair the CourseFlow installation.');return
        p.props.video_sink=self.sink
        if self.test_audio:
            audio=Gst.ElementFactory.make('fakesink');audio.props.sync=True;p.props.audio_sink=audio
        scaler=Gst.ElementFactory.make('scaletempo')
        if scaler:p.props.audio_filter=scaler
        p.props.volume=self.volume
        if not self.db.get('hardware',True):p.props.flags=int(p.props.flags)|4096
        p.props.uri=Path(r['path']).as_uri()
        self.cc_on=bool(self.course['cc'])
        if not self.cc_on:p.props.flags=int(p.props.flags)&~4
        choices=self.captions()
        preferred=r['sub'] or self.course['subpref']
        if preferred and not preferred.startswith('embedded:') and not r['sub']:
            preferred=next((f['path'] for f in choices if f['path'].lower().endswith(preferred.lower())), '')
        self.sidecar=''
        if choices and not preferred.startswith('embedded:'):
            self.sidecar=next((f['path'] for f in choices if f['path']==preferred),choices[0]['path'])
            if Path(self.sidecar).exists():p.props.suburi=Path(self.sidecar).as_uri()
        if not self.mini:self.picture.set_paintable(self.sink.props.paintable)
        if self.mini:self.mini_pic.set_paintable(self.sink.props.paintable)
        self.bus=p.get_bus();self.bus.add_signal_watch()
        self.bus_id=self.bus.connect('message',self.message)
        self.error_box.set_visible(False)
        self.want_play=not self.pause_on_ready;self.pause_on_ready=False
        self.moved();self.paint_state()
        result=p.set_state(Gst.State.PAUSED)
        if result==Gst.StateChangeReturn.FAILURE:self.fail('Video could not open. Check the file and installed codecs.')
    def failure(self,err):
        self.fail('Playback failed. '+str(err.message)+' Check the installed GStreamer codecs.')
    def message(self,bus,msg):
        if not self.pipe or bus!=self.bus:return
        p=self.pipe;T=Gst.MessageType
        if msg.type==T.ERROR:
            error,diag=msg.parse_error();self.failure(error)
        elif msg.type==T.EOS and not self.ended:
            self.sample(final=True);self.persist()
            if self.loop_b is not None and self.want_play:
                self.seek(self.loop_a)
                if self.seeking:return
                self.clear_loop()
            self.ended=True;self.track.gap();self.want_play=False
            stop_for_work=self.db.get('exercises',True) and any(not f['done'] and f['lesson']==self.item['id'] for f in self.files('asset'))
            if stop_for_work and self.db.get('auto',True) and not self.sleep_after:
                self.show_panel('Resources');self.app.toast('Review the attached resources before continuing.')
            elif self.db.get('auto',True) and self.index<len(self.lessons)-1 and not self.sleep_after:
                self.next(1);return
            self.sleep_after=False;p.set_state(Gst.State.PAUSED);self.paint_state()
        elif msg.type==T.STATE_CHANGED and msg.src==p:
            old,new,pending=msg.parse_state_changed()
            self.playing=new==Gst.State.PLAYING
            if not self.playing:self.track.gap()
            elif self.ready and not self.seeking:self.track.prev=(time.monotonic(),self.position)
            self.paint_state()
        elif msg.type==T.DURATION_CHANGED:self.duration_query()
        elif msg.type==T.ASYNC_DONE and msg.src==p:
            if not self.ready:
                self.duration_query();self.ready=True
                self.hist=self.db.do('insert into history(lesson,at,pos) values(?,?,?)',self.item['id'],time.time(),self.position)
                index=self.item['audio'] if self.item['audio']>=0 else self.course['audio']
                if 0<=index<p.props.n_audio:p.props.current_audio=index
                preferred=self.item['sub'] or self.course['subpref']
                if preferred.startswith('embedded:'):
                    n=int(preferred.split(':')[1])
                    if n<p.props.n_text:p.props.current_text=n
                if self.startpos or self.rate!=1:self.seek(self.startpos)
                if self.want_play:p.set_state(Gst.State.PLAYING)
            else:self.seeking=False
    def duration_query(self):
        ok,ns=self.pipe.query_duration(Gst.Format.TIME)
        if ok and 0<ns<10**18:self.duration=ns/Gst.SECOND
    def sample(self,final=False):
        if not self.pipe or not self.ready or self.seeking or self.error:return
        ok,ns=self.pipe.query_position(Gst.Format.TIME)
        if not ok or ns<0:return
        pos=ns/Gst.SECOND
        if final and self.duration and 0<=self.duration-pos<.4:pos=self.duration
        now=time.monotonic()
        if self.playing and self.want_play and not self.ended:self.track.sample(now,pos,self.duration,self.rate)
        else:self.track.gap()
        self.position=min(pos,self.duration) if self.duration else pos
    def persist(self):
        if not self.ready or not self.duration:return
        self.db.progress(self.item['id'],self.track,self.position,self.duration,self.hist)
        self.checkpoint=time.monotonic();self.refresh_checks()
    def stop_media(self):
        if self.pipe:
            self.sample();self.persist()
            if getattr(self,'bus',None):
                self.bus.disconnect(self.bus_id);self.bus.remove_signal_watch();self.bus=None
            self.pipe.set_state(Gst.State.NULL);self.pipe=None
            self.track.gap();self.picture.set_paintable(None)
    def seek(self,value):
        if not self.ready or not self.pipe:return
        self.track.gap()
        target=max(0,min(self.duration-.05,value)) if self.duration else max(0,value)
        if self.loop_b is not None and (target<self.loop_a-.05 or target>self.loop_b+.05):self.clear_loop()
        ok=self.pipe.seek(self.rate,Gst.Format.TIME,Gst.SeekFlags.FLUSH|Gst.SeekFlags.ACCURATE,Gst.SeekType.SET,int(target*Gst.SECOND),Gst.SeekType.NONE,-1)
        if ok:
            self.position=target;self.seeking=True;self.ended=False;self.seek_time=time.monotonic()
            self.update_time()
        else:self.clear_loop();self.app.toast('Seeking is unavailable for this file.')
    def speed(self,value):
        self.sample();self.rate=round(max(.25,min(4.,value)),2)
        self.db.do('update courses set speed=? where id=?',self.rate,self.course['id'])
        self.seek(self.position);self.paint_state()
    def pause(self):
        if not self.pipe:return
        self.sample();self.want_play=False;self.pipe.set_state(Gst.State.PAUSED)
        self.track.gap();self.persist();self.paint_state()
    def toggle_play(self):
        if self.error:self.load(self.item['id'],self.position);return
        if not self.pipe:return
        if self.ended:self.seek(0)
        if self.want_play:self.pause()
        else:
            self.want_play=True
            if self.ready:self.pipe.set_state(Gst.State.PLAYING)
            self.paint_state()
    def volume_to(self,v):
        self.volume=min(1,max(0,float(v)))
        if self.pipe:self.pipe.props.volume=self.volume
        self.db.set('volume',self.volume)
        self.vol.set_value(self.volume)
        self.speaker.set_icon_name('audio-volume-high-symbolic' if self.volume else 'audio-volume-muted-symbolic')
    def mute(self):
        if self.volume:self.prior_vol=self.volume;self.volume_to(0)
        else:self.volume_to(getattr(self,'prior_vol',.8))
    def switch_cc(self,enabled):
        self.cc_on=enabled
        self.db.do('update courses set cc=? where id=?',int(enabled),self.course['id'])
        if self.pipe:
            f=int(self.pipe.props.flags)
            self.pipe.props.flags=f|4 if enabled else f&~4
        self.paint_state()
    def tick(self):
        if self.closed:return False
        now=time.monotonic()
        if self.deadline and now>=self.deadline:self.pause();self.deadline=None;self.app.toast('Sleep timer ended')
        if self.seeking and now-self.seek_time>2:self.seeking=False
        self.sample()
        if self.loop_b is not None and self.playing and not self.seeking and self.position>=self.loop_b:self.seek(self.loop_a)
        if self.ready and self.playing and now-self.checkpoint>1.5:self.persist()
        self.update_time()
        self.hud.set_opacity(0. if self.playing and not self.dragging and now-self.motion_at>2.6 else 1.)
        return True
