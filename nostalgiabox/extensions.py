"""Studio controls, isolated from the restricted home-automation API."""
from __future__ import annotations
import base64
import io
import json
from copy import deepcopy
from pathlib import Path

from .actions import Action, InputEvent

FLAGS = ('art_guide','live_guide','now_next','episode_browser','intermissions',
         'crt_remote','bedtime','mixed_channels','auto_scan','google_home','mosaic','teletext')
PAGE_DEFAULTS = dict(guide_size=6, guide_summary=True, mosaic_size=6,
                     mosaic_labels='channel', teletext_palette='classic', teletext_large=False)
TV_KEYS = ('guide','live_guide','browse','nav_up','nav_down','nav_left','nav_right',
           'back','crt','bedtime','enter')


def upgrade(values):
    """Migrate complete legacy flag sets only; never enable a previously hidden page."""
    legacy = set(FLAGS) - {'mosaic', 'teletext'}
    if type(values) is not dict or values.keys() not in (legacy, legacy | {'retro_pages'}):
        return False
    if not all(type(v) is bool for v in values.values()):
        return False
    active = values.pop('retro_pages', False) and values['art_guide']
    values.update(mosaic=active, teletext=active)
    return True


def valid_pages(pages):
    return (type(pages) is dict and pages.keys() == PAGE_DEFAULTS.keys()
            and all(type(pages[k]) is type(v) for k, v in PAGE_DEFAULTS.items())
            and pages['guide_size'] in (4, 6) and pages['mosaic_size'] in (4, 6)
            and pages['mosaic_labels'] in ('channel', 'program')
            and pages['teletext_palette'] in ('classic', 'amber'))


def valid(values):
    return (type(values) is dict and values.keys()==set(FLAGS)
            and all(type(v) is bool for v in values.values()))


class Extensions:
    def init_extensions(self):
        from .input.bindings import Bindings
        from .ir_power import IRPower
        from .local_tv import read_json
        from .television import Television
        from .voice import Voice
        self.feature_file=self.folder/'features.json'
        data=read_json(self.feature_file)
        self.features=dict.fromkeys(FLAGS,False)
        self.feature_rev=0
        self.pages=PAGE_DEFAULTS.copy()
        upgrade(data.get('values'))
        if valid(data.get('values')) and type(data.get('revision')) is int:
            if valid_pages(data.get('pages')):
                self.pages=data['pages']
            self.features=data['values']
            self.feature_rev=data['revision']
        self.remote=Bindings(self.folder,self.app.input.backends,self.app._clock)
        self.ir_power=IRPower(self)
        self.voice=Voice(self)
        self.tv=Television(self)
        self.last_capture=-1

    @property
    def break_clips(self):
        return getattr(self.studio.index,'clips',[]) if self.studio else []

    def options_request(self,d):
        from .local_tv import atomic
        if d:
            pages = d.get('pages', self.pages)
            if (set(d) - {'pages'} != {'values','revision'} or type(d['revision']) is not int
                or not valid(d['values']) or not valid_pages(pages)):
                return 400,{}
            if d['revision']!=self.feature_rev:
                return 409,{'error':'Options modifiées dans une autre session.'}
            data={'revision':self.feature_rev+1,'values':dict(d['values']), 'pages':dict(pages)}
            atomic(self.feature_file,json.dumps(data).encode())
            self.feature_rev+=1
            self.features=data['values']
            self.pages=data['pages']
            self.voice.sync()
            self.tv.tick(self.app._clock())
        return 200,{'revision':self.feature_rev,'values':dict(self.features),
                    'pages':dict(self.pages),'voice':self.voice.status(),'clips':len(self.break_clips)}

    def peek(self,ch):
        # Never consume a shuffle item, mutate the broadcast epoch or advance a cursor.
        if not ch.episodes:
            return None
        if ch is self.app.lineup.current and ch.number in self.upcoming:
            return self.upcoming[ch.number].path
        preview=deepcopy(ch,{id(ch.air_times):ch.air_times} if ch.air_times is not None else {})
        request=preview.advance() if ch is self.app.lineup.current else preview.tune_in()
        return request.path if request else None

    def play_path(self,n,path):
        if not self.studio or type(n) is not int or not isinstance(path,Path):
            return False
        row=next((x for x in self.studio.programs if x['number']==n),None)
        if not row:
            return False
        episode=next((i for i,p in self.studio.group(row).items() if p==path),None)
        return self.studio.play(n,episode)==200

    def capture(self):
        if self.pairing.active:
            return 409, {'error': 'Capture indisponible pendant l’association.'}
        if self.app.standby or not self.app._playing_path:
            return 409,{'error':'Pas de programme en lecture.'}
        now=self.app._clock()
        if now-self.last_capture<.75:
            return 429,{'error':'Attendez une seconde.'}
        self.last_capture=now
        mpv=getattr(self.app.player,'_mpv',None)
        for mode in (('video',) if now < self.pairing.window_after else ('window', 'video')):
            try:
                image=mpv.screenshot_raw(mode)
                image.thumbnail((1280,720))
                buf=io.BytesIO()
                image.convert('RGB').save(buf,'JPEG',quality=82)
                return 200,{'jpeg':base64.b64encode(buf.getvalue()).decode('ascii'),'mode':mode}
            except Exception:
                continue
        return 503,{'error':'Capture indisponible avec cette sortie mpv. Vérifiez Pillow.'}

    def extension(self,route,d):
        if route=='features':
            return self.options_request(d)
        if route=='ir':
            status, info = self.remote.request(d)
            if status == 200:
                cfg = self.app.config
                if self.app.volume_mode == 'tv':
                    floor = 'tv'
                elif not cfg.power_off_on_min_volume:
                    floor = 'disabled'
                else:
                    floor = 'local_command' if cfg.power_off_command else 'standby'
                info['volume_floor'] = floor
                if self.ir_power.device is not None and self.app.player.power_display_ready():
                    info['power_hold'] = {'seconds': self.ir_power.HOLD, 'confirm': self.ir_power.CONFIRM}
            return status, info
        if route=='capture' and not d:
            return self.capture()
        if route=='mix':
            if not self.features['mixed_channels']:
                return 409,{'error':'Activez les chaînes mixtes dans Options TV.'}
            return self.studio.mix(d)
        if route=='tv' and set(d)=={'action'} and d['action'] in TV_KEYS:
            if self.app.standby or self.app._switch_deadline is not None:
                return 409,{'error':'Téléviseur en veille ou transition en cours.'}
            if self.tv.handle(InputEvent(Action[d['action'].upper()])):
                return 200,{}
            return 409,{'error':'Activez cette fonction ou ouvrez le guide.'}
        return 400,{}
