"""Per-station branding. Clip names and bytes never come from remote paths."""
import base64
import hashlib
import io
import random
from .identity import palette
from .tv_osd import clean
from datetime import datetime
from .local_tv import atomic


def token(path):
    return hashlib.sha256(str(path).encode()).hexdigest()[:20]


class Branding:
    def index_clips(self):
        self.clips = {token(p):p for p in self.local.break_clips}
        self.sounds = {token(p):p for p in getattr(self.s.index, 'sounds', ())}
        self.openings = {**self.clips, **self.sounds}
        self.folders = {token(p.parent):p.parent for p in self.clips.values()}

    def break_plan(self,ch):
        r = self.rule(ch)
        n = ch.number
        if not r['breaks']:
            return ([],0) if r['suppress'] else None
        self.counts[n] = self.counts.get(n,0)+1
        if self.counts[n]%r['every']:
            return [],0
        intro, outro = (self.clips.get(r[k]) for k in ('intro','outro'))
        pool = [p for p in self.clips.values() if p not in (intro,outro) and
                (not r['folder'] or p.parent==self.folders.get(r['folder']))]
        rng = random.Random(f'{n}/{self.counts[n]}')
        rng.shuffle(pool)
        if len(pool)>1 and self.last_clip.get(n)==pool[0]:
            pool[0],pool[-1]=pool[-1],pool[0]
        amount = rng.randint(1,r['count'])
        selected = []
        known = sum(self.s.air_times.get(p,0) for p in (intro,outro))
        for p in pool:
            if len(selected)>=r['count'] or (len(selected)>=amount and known>=r['minimum']):
                break
            length=self.s.air_times.get(p,0)
            if known+length<=r['maximum']:
                selected.append(p)
                known+=length
        if selected:
            self.last_clip[n]=selected[-1]
        return [p for p in [intro,*selected,outro] if p],r['maximum']

    def logo_file(self,n):
        return self.local.folder/'logos'/f'{n}.png'

    def logo_request(self,d):
        n=d.get('channel')
        if type(n)!=int or not self.a.lineup.has_number(n):
            return 400,{}
        if set(d)=={'op','channel'}:
            try:
                with self.logo_file(n).open('rb') as f:
                    png = f.read(80001)
            except FileNotFoundError:
                return 200,{'png':None}
            if len(png)>80000 or not png.startswith(b'\x89PNG\r\n\x1a\n'):
                return 400,{}
            return 200,{'png':base64.b64encode(png).decode('ascii')}
        if set(d)!={'op','channel','png'}:
            return 400,{}
        path=self.logo_file(n)
        if d['png'] is None:
            path.unlink(missing_ok=True)
        elif type(d['png']) is str and len(d['png'])<=90000:
            try:
                from PIL import Image
                with Image.open(io.BytesIO(base64.b64decode(d['png'],validate=True)),formats=['PNG']) as im:
                    if im.width>640 or im.height>360:
                        return 400,{}
                    clean=im.convert('RGBA')
                    clean.thumbnail((180,100))
                    buf=io.BytesIO()
                    clean.save(buf,'PNG')
            except (OSError,ValueError,ImportError,Image.DecompressionBombError):
                return 400,{}
            atomic(path,buf.getvalue())
        else:
            return 400,{}
        self.logo_revision = getattr(self, 'logo_revision', 0) + 1
        self.clear_badge()
        return 200,{}

    def clear_badge(self):
        if self.badge is not None:
            self.a.player.clear_overlay(82)
            self.badge=None
        if self.bitmap is not None:
            try:
                self.bitmap.remove()
            except (ValueError,RuntimeError,OSError):
                pass
            self.bitmap=None
        self._logo = None

    def draw_badge(self):
        a=self.a
        ch=a.lineup.current
        r=self.rule(ch)
        if a.standby or not r['badge'] or self.local.tv.in_break or a._switch_deadline is not None or not a._playing_path:
            self.clear_badge()
            return
        styled = r['theme'] != 'off'
        pulse = int(a._clock() * 2) % 4 if styled and r['motion'] else 0
        if self.badge == ch.number:
            if self._pulse == pulse:
                return
        else:
            self.clear_badge()
            self.badge = ch.number
            self._logo = self._read_logo(ch.number)
        self._pulse = pulse
        top,left=r['corner'][0]=='t',r['corner'][1]=='l'
        opacity = r['opacity']/100 * (1, .84, .66, .84)[pulse]
        if self._logo is not None:
            try:
                video = a.player._mpv
                im = self._logo.copy()
                im.putalpha(im.getchannel('A').point(lambda x: round(x*opacity)))
                pos = (32 if left else (video.osd_width or 1280)-im.width-32,
                       32 if top else (video.osd_height or 720)-im.height-32)
                if self.bitmap is None:
                    self.bitmap = video.create_image_overlay(im, pos=pos)
                else:
                    self.bitmap.update(im, pos=pos)
                return
            except (AttributeError, OSError, RuntimeError, ValueError, TypeError):
                self.clear_badge()
                self.badge = ch.number
        align = (7 if top else 1)+(0 if left else 2)
        text = r'{\an%d\pos(%d,%d)\fs26\bord2\alpha&H%02X&}' % (
            align, 36 if left else 1244, 32 if top else 688, round(255*(1-opacity)))
        if styled:
            accent, font, _ = palette(r, datetime.now().month)
            text += rf'{{\fn{font}\1c&H{accent}&}}'
        name = clean(ch.name[:30]).translate(str.maketrans({'{':'(', '}':')', '\\':'/'}))
        a.player.set_overlay(82, text+name, 1280, 720)

    def _read_logo(self, number):
        path = self.logo_file(number)
        if path.is_file():
            try:
                from PIL import Image
                with Image.open(path, formats=['PNG']) as im:
                    if im.width <= 180 and im.height <= 100:
                        return im.convert('RGBA')
            except (ImportError, OSError, ValueError):
                pass
        return None
