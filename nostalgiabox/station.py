"""Local-only programming preferences. All writes are serialized on the TV loop."""
from copy import deepcopy
import json
import logging
import math
import re

from .branding import Branding
from .local_tv import atomic, read_json
from .programming import Programming
from .viewing import MEDIA_ID, Viewing
from .tv_i18n import tr
from .rotation import MODES, sample

CONTROL = ('pause', 'skip_forward', 'skip_back', 'restart_episode', 'next_episode', 'previous_episode', 'audio_plus', 'audio_minus')
log = logging.getLogger(__name__)
DEFAULT = dict(controls=False, jump=15, delay=0, history=False, budget=False,
               weekday=90, weekend=120, reset='05:00', warning=5, finish=False,
               weekdays='00:00-24:00', weekends='00:00-24:00', channels={})
IDENTITY = dict(theme='off', accent='#42D9FF', face='auto', motion=False, clock=False,
                banner=False, announce=False, seasonal=False, effect='off', startup='',
                idle='off', caption='')
CHANNEL = dict(mode='legacy', block=2, avoid=5, unseen=False, breaks=False, suppress=False,
               every=1, minimum=0, maximum=90, count=2, folder='', intro='', outro='',
               badge=False, corner='tr', opacity=70, **IDENTITY)
CLOCK = r'(?:[01]\d|2[0-3]):[0-5]\d'


def upgrade(values):
    # Only migrate a complete pre-1.8 channel. Reject partial new rules.
    if type(values) is dict and type(values.get('channels')) is dict:
        for rule in values['channels'].values():
            if type(rule) is dict and rule.keys() == CHANNEL.keys() - IDENTITY.keys():
                rule.update(IDENTITY)


def valid(values):
    def shape(d, model):
        return (type(d) is dict and d.keys() == model.keys() and
                all(type(d[k]) is type(v) for k,v in model.items()))
    def windows(s):
        parts = s.split(',')
        return len(parts) <= 6 and all(re.fullmatch(CLOCK+'-(?:'+CLOCK+'|24:00)',p)
                                      and p[:5] < p[6:] for p in parts)
    if not shape(values, DEFAULT):
        return False
    if not (1 <= values['jump'] <= 600 and -5000 <= values['delay'] <= 5000
            and 0 <= values['warning'] <= 60 and re.fullmatch(CLOCK,values['reset'])
            and all(0 <= values[k] <= 1440 and windows(values[k+'s']) for k in ('weekday','weekend'))):
        return False
    for n,r in values['channels'].items():
        if not (type(n) is str and re.fullmatch('[0-9]{1,5}',n) and shape(r,CHANNEL)
                and r['mode'] in MODES and 1 <= r['block'] <= 10 and 0 <= r['avoid'] <= 50
                and 1 <= r['every'] <= 100 and 1 <= r['count'] <= 12
                and 0 <= r['minimum'] <= r['maximum'] <= 300 and r['maximum'] >= 1
                and r['corner'] in ('tl','tr','bl','br') and 1 <= r['opacity'] <= 100
                and r['theme'] in ('off','vintage','vhs','tv90','satellite','modern','custom')
                and r['face'] in ('auto','sans','mono','serif')
                and r['effect'] in ('off','wipe','tuning') and r['idle'] in ('off','pattern','closed')
                and re.fullmatch('#[0-9a-fA-F]{6}', r['accent'])
                and len(r['caption']) <= 48 and r['caption'].isprintable()
                and all(re.fullmatch('[a-f0-9]{20}|',r[k]) for k in ('folder','intro','outro','startup'))):
            return False
    return True


def save(path, data):
    atomic(path, json.dumps(data,allow_nan=False).encode())


class Station(Viewing, Branding, Programming):
    def __init__(self, local):
        self.local, self.a, self.s = local,local.app,local.studio
        self.file = local.folder/'station.json'
        d = read_json(self.file)
        self.rev = 0
        self.v = deepcopy(DEFAULT)
        upgrade(d.get('values'))
        if valid(d.get('values')) and type(d.get('revision')) is int:
            self.v, self.rev = d['values'],d['revision']

        self.counts, self.last_clip = {}, {}
        self.badge = self.bitmap = None
        self.init_cache()
        self.init_viewing()
        self.previous = {}
        self.sync_audio()

    def configure(self):
        self.policies()
        self.index_clips()
        self.members = {}
        for ch in self.a.lineup:
            ch.air_times = self.s.air_times
            for path in ch.episodes:
                i = self.s.media.paths.get(path)
                if i:
                    self.members.setdefault(i,ch.number)

    def rule(self, ch):
        return self.v['channels'].get(str(ch.number), CHANNEL)

    def request(self, d):
        op = d.get('op')
        if op=='guide' and set(d)<={'op','page','offset'}:
            return self.timetable(d)
        if op=='forecast' and set(d)=={'op','channel','days'}:
            return self.forecast(d['days'], d['channel'])
        if op=='search' and len(d)==2:
            return self.search(d.get('q'))
        if op=='sample':
            return self.preview(d)
        if op=='logo':
            return self.logo_request(d)
        if op == 'replays' and len(d) == 1:
            return self.replays()
        if op == 'replay' and set(d) == {'op', 'id', 'channel'}:
            if type(d['channel']) is not int or type(d['id']) is not str or not MEDIA_ID.fullmatch(d['id']):
                return 400, {}
            return self.local.onair.replay(d['channel'], d['id']), {}
        if op == 'live' and len(d) == 1:
            return self.local.onair.live(), {}
        if op in ('history','mark','resume','purge'):
            return self.history(op,d)
        if op == 'extra' and len(d)==2 and type(d.get('minutes')) is int and 0<=d['minutes']<=180 and self.v['budget']:
            self.exempt = self.a._clock()+60*d['minutes']
            return 200,self.view()
        if op == 'control' and set(d)=={'op','action'} and d['action'] in CONTROL:
            self.local.ir_power.cancel()
            return self.control(d['action']),{}
        if op == 'save' and set(d)=={'op','revision','values'}:
            v = d['values']
            if type(d['revision']) is not int or not valid(v):
                return 400,{}
            if d['revision'] != self.rev:
                return 409,{}
            if set(v['channels']) - {str(ch.number) for ch in self.a.lineup}:
                return 400,{}
            for number, rule in v['channels'].items():
                clip = rule['startup']
                if clip and clip not in self.openings and clip != self.v['channels'].get(number, {}).get('startup'):
                    return 400, {}
            save(self.file,dict(revision=self.rev+1,values=v))
            self.rev += 1
            was_enabled = self.v['controls']
            self.v = deepcopy(v)
            if was_enabled and not v['controls']:
                self.pause(False)
            self.clear_badge()
            self.sync_audio(was_enabled)
            self.configure()
        elif op != 'read' or len(d)!=1:
            return 400,{}
        return 200,self.view()

    def preview(self, d):
        if (set(d) != {'op','channel','mode','block','avoid','unseen'}
                or type(d['channel']) is not int or d['mode'] not in MODES
                or type(d['block']) is not int or not 1 <= d['block'] <= 10
                or type(d['avoid']) is not int or not 0 <= d['avoid'] <= 50
                or type(d['unseen']) is not bool):
            return 400, {}
        ch = next((ch for ch in self.a.lineup if ch.number == d['channel']), None)
        if ch is None:
            return 400, {}
        seen = {p for p in ch.episodes if d['unseen'] and self.v['history'] and
                self.items.get(self.s.media.paths.get(p), {}).get('seen')}
        order = sample(ch, d['mode'], d['block'], d['avoid'], seen)
        numbers = {p:i for i,p in enumerate(ch.episodes, 1)}
        items = [dict(number=numbers[p], title=self.s.media.label(p)[:90], file=p.name[:140])
                 for p in order]
        return 200, dict(items=items, total=len(ch.episodes), shuffle=not ch._in_order)

    def view(self):
        v = deepcopy(self.v)
        v['channels'] = {str(c.number):self.rule(c).copy() for c in self.a.lineup
                         if str(c.number) in v['channels']}
        return dict(values=v,paused=bool(self.paused) if v['controls'] else False,remaining=self.allowance(),revision=self.rev,defaults=CHANNEL.copy(),
                    clips=[dict(id=k,name=p.relative_to(self.s.root).as_posix()) for k,p in self.clips.items()],
                    sounds=[dict(id=k,name=p.relative_to(self.s.root).as_posix()) for k,p in self.sounds.items()],
                    folders=[dict(id=k,name=p.relative_to(self.s.root).as_posix()) for k,p in self.folders.items()],
                    channels=[dict(number=c.number,name=c.name,logo=self.logo_file(c.number).is_file()) for c in self.a.lineup])
    def duration(self):
        try:
            duration = float(self.a.player._mpv.duration)
            if math.isfinite(duration) and duration > 0:
                return duration
        except (AttributeError, TypeError, ValueError, RuntimeError, OSError):
            pass
        return self.s.air_times.get(self.a._playing_path,0)

    @property
    def paused(self):
        p = self.a.player
        return p.is_paused() if hasattr(p,'is_paused') else getattr(p,'paused',False)

    def pause(self, value):
        p = self.a.player
        if hasattr(p,'_mpv'):
            p._mpv.pause = value
        else:
            p.paused = value
        self.pause_bar(value)

    def pause_bar(self, value):
        p = self.a.player
        if not value:
            p.clear_overlay(81)
            return
        pos, total = int(p.get_time_pos() or 0), int(self.duration())
        done = min(30,int(30*pos/max(total,pos,1))) if total else 0
        bar = '█'*done + '░'*(30-done)
        length = f'{total//60}:{total%60:02}' if total else '—'
        p.set_overlay(81, r'{\an2\pos(640,650)\fs30\bord3}' + tr('pause') + '   '
                      +f'{pos//60}:{pos%60:02}   {bar}   {length}',1280,720)

    def sync_audio(self, force=False):
        if self.v['controls'] or force:
            try:
                self.a.player._mpv.audio_delay = self.v['delay']/1000 if self.v['controls'] else 0
            except (AttributeError,RuntimeError,OSError):
                pass

    def control(self, action):
        a, p, ch = self.a,self.a.player,self.a.lineup.current
        if (not self.v['controls'] or a.standby or self.local.tv.in_break or self.local.pairing.active
                or a._switch_deadline is not None or a._playing_path not in ch.episodes):
            return 409
        if action in ('audio_plus','audio_minus'):
            d = max(-5000,min(5000,self.v['delay']+(50 if action=='audio_plus' else -50)))
            save(self.file,dict(revision=self.rev+1,values=dict(self.v,delay=d)))
            self.rev += 1
            self.v['delay'] = d
            self.sync_audio()
            a.overlay.show_message(tr('audio') + f'  {d:+} ms')
            return 200
        if action in ('next_episode','previous_episode'):
            if action=='next_episode':
                a._advance_current()
            else:
                target = self.previous.get(ch.number)
                if target not in ch.episodes:
                    target = ch.episodes[ch.episodes.index(a._playing_path)-1]
                return 200 if self.local.play_path(ch.number,target) else 409
        elif action=='pause':
            self.pause(not self.paused)
        else:
            paused = self.paused
            pos = (p.get_time_pos() or 0) + self.v['jump']*(1 if action=='skip_forward' else -1)
            if self.duration():
                pos = min(pos,self.duration()-1)
            p.seek(0 if action=='restart_episode' else max(0,pos))
            if paused:
                self.pause(True)
        return 200

    def before_play(self, path):
        self.logged = None
        ch = self.a.lineup.current
        if self.a._playing_path != path and self.a._playing_path in ch.episodes:
            self.previous[ch.number] = self.a._playing_path
        if self.v['controls']:
            self.pause_bar(False)
