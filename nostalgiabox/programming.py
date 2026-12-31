"""Local-only EPG and search. Never open a media file on the control loop."""
from datetime import datetime, timedelta
import math
import time
import unicodedata
from . import rotation
from .branding import token
from .local_tv import read_json


def fold(text):
    return ''.join(x for x in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(x))


class Programming:
    def init_cache(self):
        self.cache_file=self.local.folder/'durations.json'
        self.measures=read_json(self.cache_file)
        self.indexed=None
        self.cache_dirty=False
        self.schedule_file=self.local.folder/'airing.json'
        self.saved_grid=read_json(self.schedule_file)

    def restore_grid(self):
        # Only resolve IDs against this lineup; saved data never selects a file path.
        for ch in self.a.lineup:
            row=self.saved_grid.get(str(ch.number))
            if not isinstance(row,dict) or not ch.episodes:
                continue
            if row.get('revision')!=self.local.revision or row.get('mode')!=self.rule(ch)['mode']:
                continue
            lap,epoch=row.get('lap'),row.get('epoch')
            if type(lap) is not int or abs(lap)>10**12:
                continue
            if ch.tune_in_mode!='broadcast':
                if ch._rotation:
                    ch._rotation.lap=lap
                    ch._rotation.order=ch._rotation.cycle(lap)
                    ch._rotation.index=-1
                continue
            if type(epoch) not in (int,float) or not -1e12<epoch<1e12:
                continue
            schedule=ch._ensure_broadcast(epoch=epoch)
            if ch._rotation:
                schedule.turn(lap)
            else:
                ids=row.get('order')
                paths={self.s.media.paths.get(p):p for p in ch.episodes}
                if (not isinstance(ids,list) or not all(type(i) is str for i in ids)
                        or len(ids)!=len(paths) or set(ids)!=paths.keys()):
                    ch._broadcast=None
                    continue
                durations=dict(zip(schedule._episodes,schedule._durations))
                schedule._episodes=[paths[i] for i in ids]
                schedule._durations=[durations[p] for p in schedule._episodes]
            schedule._epoch=epoch

    def persist_grid(self):
        from .station import save
        grid={}
        for ch in self.a.lineup:
            schedule=ch._broadcast
            if schedule is None and not ch._rotation:
                continue
            row=dict(revision=self.local.revision,mode=self.rule(ch)['mode'],
                     lap=getattr(schedule or ch._rotation,'lap',0))
            if schedule is not None:
                row['epoch']=schedule._epoch
                if not ch._rotation:
                    row['order']=[self.s.media.paths.get(p) for p in schedule._episodes]
            grid[str(ch.number)]=row
        if grid!=self.saved_grid:
            save(self.schedule_file,grid)
            self.saved_grid=grid

    def measure(self,path,duration):
        identity=self.s.index.signature.get(path)
        if identity and math.isfinite(duration) and 0<duration<=604800:
            self.s.air_times[path]=duration
            self.measures[token(path)]=[list(identity),duration]
            self.cache_dirty=True

    def policies(self):
        if self.s.index is not self.indexed:
            self.indexed=self.s.index
            self.s.air_times.clear()
            for path,signature in getattr(self.indexed,'signature',{}).items():
                row=self.measures.get(token(path))
                if (isinstance(row,list) and len(row)==2 and row[0]==list(signature)
                        and type(row[1]) in (float,int) and 0<row[1]<=604800):
                    self.s.air_times[path]=row[1]
        seen={p for p,i in self.s.media.paths.items() if self.v['history'] and self.items.get(i,{}).get('seen')}
        for ch in self.a.lineup:
            r=self.rule(ch)
            before=ch._rotation_key
            rotation.configure(ch,r['mode'],r['block'],r['avoid'],seen.intersection(ch.episodes) if r['unseen'] else set())
            if before!=ch._rotation_key:
                self.local.upcoming.pop(ch.number,None)

    def active(self,ch):
        return ch is self.a.lineup.current and not self.a.standby and not self.local.tv.in_break

    def search(self,q):
        if not isinstance(q,str) or not 1<=len(q.strip())<=120:
            return 400,{}
        words=fold(q).split()
        def matches(*fields):
            s=fold(' '.join(map(str,fields)))
            return all(w in s for w in words)
        channels, live, media=[],[],[]
        for ch in self.a.lineup:
            row=dict(number=ch.number,name=ch.name)
            if matches(str(ch.number).zfill(2),ch.name):
                channels.append(row)
            p=self.a._playing_path if self.active(ch) else self.local.peek(ch)
            if p and matches(ch.name,p.name,self.s.media.label(p)):
                live.append(dict(row,title=self.s.media.label(p)))
        channels.sort(key=lambda c:str(c['number'])!=q.strip())
        for i,(rel,auto,_,fields) in self.s.media.entries.items():
            if matches(rel,*auto.values(),*(fields.get(k,'') for k in ('title','episode','genre','subtitle'))):
                media.append(dict(id=i,title=self.s.media.meta(i).get('title') or rel.stem,file=rel.name,folder=rel.parts[0]))
                if len(media)==10:break
        return 200,dict(channels=channels[:8],live=live[:8],media=media)

    def timetable(self,d):
        offset=d.get('offset',0)
        page=d.get('page',0)
        if not (type(offset) is int and 0<=offset<=72 and type(page) is int and 0<=page<=1000):
            return 400,{}
        now=time.time()
        start=now+offset*3600
        end=start+10800
        rows=[]
        lineup=list(self.a.lineup)
        for ch in lineup[page*8:page*8+8]:
            current=self.a._playing_path if self.active(ch) else None
            pos=(self.a.player.get_time_pos() or 0) if current else 0
            if type(pos) not in (int,float) or not 0<=pos<1e12:
                pos=0
            r=self.rule(ch)
            items=[]
            for j,(p,t,stop,estimate) in enumerate(rotation.slots(ch,start,end,now,current,pos)):
                i=self.s.media.paths.get(p)
                due=(self.counts.get(ch.number,0)+j+1)%r['every']==0
                items.append(dict(start=t,end=stop,id=i,title=self.s.media.label(p),estimated=estimate,
                                  interlude=bool(self.clips and r['breaks'] and due)))
            rows.append(dict(number=ch.number,name=ch.name,items=items))
        events=[]
        for date in (datetime.fromtimestamp(start),datetime.fromtimestamp(start)+timedelta(days=1)):
            for item in self.local.schedule:
                h,m=map(int,item['time'].split(':'))
                when=date.replace(hour=h,minute=m,second=0,microsecond=0).timestamp()
                if start<=when<end and date.isoweekday() in item.get('days',range(1,8)):
                    i=item.get('episode')
                    events.append(dict(time=when,channel=item['channel'],title=self.s.media.meta(i).get('title','')))
        return 200,dict(rows=rows,events=events,now=now,start=start,end=end,more=len(lineup)>(page+1)*8)