"""Watch time counts only advancing playback, not wall time, pauses, jumps or interludes."""
from datetime import datetime, timedelta
import math
import re
import time
from .local_tv import read_json
from .tv_i18n import tr

MAX_AIRINGS = 100
MEDIA_ID = re.compile('[a-f0-9]{20}')


class Viewing:
    def init_viewing(self):
        self.usage = self.local.folder/'viewing.json'
        d = read_json(self.usage)
        self.day = d.get('day')
        self.used = d.get('used',0)
        if type(self.used) not in (int,float) or not 0 <= self.used <= 172800:
            self.used = 0
        self.items = {k:v for k,v in d.get('items',{}).items() if isinstance(v,dict)
                      and type(v.get('seen')) is bool and type(v.get('seconds')) is dict
                      and all(type(v.get(f)) in (int,float) and 0<=v[f]<1e12
                              for f in ('position','duration','date'))
                      and all(type(x) in (int,float) and 0<=x<1e12 for x in v['seconds'].values())
                      } if isinstance(d.get('items'),dict) else {}
        # A manual mark (including one in an old save) isn't proof of airing.
        self.airings = {}
        rows = d.get('airings')
        if isinstance(rows, list):
            for row in rows[-MAX_AIRINGS:]:
                if (isinstance(row, list) and len(row) == 3 and type(row[0]) is int
                        and type(row[1]) is str and MEDIA_ID.fullmatch(row[1])
                        and type(row[2]) in (int, float) and 0 < row[2] < 1e12):
                    self.airings[row[0], row[1]] = row[2]
        self.logged = None
        self.changed = False
        self.due = self.exempt = 0
        self.last = self.grace = self.warned = None
        self.elapsed = 0

    def flush(self):
        from .station import save
        self.persist_grid()
        if self.cache_dirty:
            save(self.cache_file,self.measures)
            self.cache_dirty=False
        if self.changed:
            airings = [[n, key, date] for (n, key), date in self.airings.items()]
            save(self.usage,dict(day=self.day,used=self.used,items=self.items,airings=airings))
            self.changed = False

    def allowance(self, wall=None):
        if not self.v['budget']:
            return None
        wall = wall or datetime.now()
        hm = wall.strftime('%H:%M')
        day = (wall-timedelta(days=int(hm<self.v['reset']))).date().isoformat()
        if self.day != day:
            self.day, self.used, self.warned, self.grace = day, 0, None, None
            self.changed = True
        k = 'weekend' if wall.weekday()>=5 else 'weekday'
        spans = self.v[k+'s'].split(',')
        allowed = any(s[:5] <= hm < s[6:] for s in spans)
        remaining = max(0,self.v[k]*60-self.used) if allowed else 0
        return math.ceil(max(remaining,self.exempt-self.a._clock()))

    def allowed(self):
        return self.allowance()!=0

    def ended(self):
        self.last = None
        if not self.allowed():
            self.grace = None
            self.a._toggle_standby()
            return True
        return False

    def sample(self, now):
        a, p = self.a,self.a.player
        path = a._playing_path
        live = not (a.standby or self.local.tv.in_break or a._switch_deadline is not None or not path)
        pos = p.get_time_pos() if live and not self.paused else None
        key = (a.lineup.current.number,path)
        previous = self.last
        self.last = (key,now,pos) if type(pos) in (float,int) and 0<=pos<1e12 else None
        if not self.last or not previous or previous[0]!=key:
            self.elapsed = 0
        elif 0 < now-previous[1] < 6 and 0 < pos-previous[2] <= 1+2*(now-previous[1]):
            delta = min(now-previous[1],pos-previous[2])
            self.elapsed += delta
            if self.v['budget']:
                self.allowance()
                self.used += delta
                self.changed = True
            if self.v['history'] and self.logged != key:
                self.log_airing(key)
            if self.v['history'] and self.elapsed >= 5:
                i = self.s.media.paths.get(path)
                if i:
                    r = self.record(i)
                    duration = self.duration()
                    r.update(position=pos, duration=duration, date=time.time())
                    n = str(key[0])
                    r['seconds'][n] = r['seconds'].get(n,0)+delta
                    if duration and pos>=duration*.9 and (sum(r['seconds'].values())>=duration*.75 or self.elapsed>=duration*.75):
                        if not r['seen']:
                            r['seen'] = True
                            self.policies()
        remaining = self.allowance()
        if a.standby or remaining!=0:
            self.grace = None
        elif not (self.v['finish'] and live and (self.grace == key or self.grace is None and previous and previous[0]==key)):
            a._toggle_standby()
        else:
            self.grace = key
        if remaining and not a.standby and self.warned!=self.day and remaining<=self.v['warning']*60:
            a.overlay.show_message(tr('remaining', minutes=math.ceil(remaining / 60)), duration=5)
            self.warned=self.day
        if now>=self.due:
            self.due=now+15
            try:
                self.flush()
            except OSError:
                pass

    def log_airing(self, key):
        number, path = key
        air = self.local.onair
        if air.trailer or air.replaying:
            return
        media_id = self.s.media.paths.get(path)
        if not media_id or air.resolve(number, media_id) != path:
            return
        self.logged = key
        self.airings.pop((number, media_id), None)
        self.airings[number, media_id] = time.time()
        if len(self.airings) > MAX_AIRINGS:
            del self.airings[next(iter(self.airings))]
        self.changed = True

    def replays(self):
        air = self.local.onair
        rows = []
        if self.v['history']:
            for (number, key), date in reversed(self.airings.items()):
                path = air.resolve(number, key)
                if path:
                    rows.append(dict(channel=number, id=key, date=date, title=self.s.media.label(path)))
        return 200, dict(items=rows, enabled=self.v['history'], replaying=air.replaying)

    def record(self,i):
        self.changed = True
        return self.items.setdefault(i,dict(position=0,duration=0,date=0,seen=False,seconds={}))

    def history(self,op,d):
        if op=='purge' and len(d)==2 and d.get('confirm') is True:
            self.items.clear()
            self.airings.clear()
            self.logged = None
            self.last=None
            self.changed=True
            self.flush()
            self.configure()
            return 200,{}
        if not self.v['history']:
            return 409,{}
        if op=='history' and len(d)==1:
            rows=[]
            for i,r in self.items.items():
                if i not in self.s.media.entries:
                    continue
                rel = self.s.media.entries[i][0]
                rows.append(dict(r,id=i,title=self.s.media.meta(i)['title'],series=rel.parts[0],
                                 file=rel.name,channel=self.members.get(i)))
            rows.sort(key=lambda r:r['date'],reverse=True)
            return 200,dict(items=rows)
        i = d.get('id')
        if type(i)!=str or i not in self.s.media.entries:
            return 400,{}
        if op=='mark' and len(d)==3 and type(d.get('seen')) is bool:
            r=self.record(i)
            r.update(seen=d['seen'],date=time.time(),position=0)
            self.flush()
            self.configure()
            return 200,{}
        if op=='resume' and len(d)==2 and i in self.items and i in self.members:
            return self.s.play(self.members[i],i,self.items[i]['position']),{}
        return 400,{}
