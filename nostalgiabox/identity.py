"""Optional channel continuity, drawn by the existing player (no video filters)."""
from datetime import datetime
import math

from . import tv_osd as osd
from .tv_i18n import tr

SLOT = 83
# Accent, type, backing plate. User text never enters an ASS override.
STYLES = {
    'vintage': ('F2BA72', 'serif', '42302B'),
    'vhs': ('74FFD1', 'mono', '10162B'),
    'tv90': ('FFD640', 'sans', '452989'),
    'satellite': ('69BDFF', 'sans', '092E6C'),
    'modern': ('F5F7FA', 'sans', '15171D'),
    'custom': ('42D9FF', 'sans', '111724'),
}
FONTS = {'mono': 'DejaVu Sans Mono', 'serif': 'DejaVu Serif', 'sans': 'DejaVu Sans'}


def bgr(rgb):
    return rgb[4:6] + rgb[2:4] + rgb[:2]


def palette(rule, month):
    accent, face, plate = STYLES[rule['theme']]
    if rule['seasonal']:
        accent = ('8AD8FF', '94E77A', 'FFD23F', 'FF914D')[month % 12 // 3]
    elif rule['theme'] == 'custom':
        accent = rule['accent'][1:]
    font = FONTS[face if rule['face'] == 'auto' else rule['face']]
    return bgr(accent), font, bgr(plate)


def frame(rule, channel, wall, lines, phase, empty):
    accent, font, plate = palette(rule, wall.month)
    parts = []

    def box(x, y, width, height, color, alpha='00'):
        parts.append(osd._box(x, y, width, height, color).replace(
            r'\p1', rf'\alpha&H{alpha}&\p1', 1))

    def text(x, y, size, value, limit, color='FFFFFF'):
        parts.append(osd._text(x, y, size, value, limit, color).replace('DejaVu Sans Mono', font, 1))

    if empty and rule['idle'] != 'off':
        box(0, 0, 1280, 720, plate)
        if rule['idle'] == 'pattern':
            for i, rgb in enumerate(('ECECEC','FDE042','3FD2DC','3EC77D','C448AB','E64537','384AC4','171921')):
                box(i*160, 0, 160, 720, bgr(rgb))
                box(i*160, 535, 160, 100, f'{(7-i)*35:02X}'*3)
        else:
            box(120, 293, 1040, 3, accent)
            box(120, 435, 1040, 3, accent)
        box(120, 296, 1040, 139, '101010')
        text(165, 310, 29, f'{channel.number:02d}   {channel.name}', 36, accent)
        text(165, 364, 30, rule['caption'] or tr('no_program'), 48)
    if rule['clock']:
        x = 56 if rule['badge'] and rule['corner'] == 'tr' else 1086
        box(x, 58, 140, 50, plate, '38')
        text(x+17, 64, 34, wall.strftime('%H:%M'), 5, accent)
    if lines:
        modern = rule['theme'] == 'modern'
        box(145, 473, 990, 157, plate, '60' if modern else '12')
        box(145, 473, 9, 157, accent)
        if rule['theme'] == 'tv90':
            box(155, 465, 380, 8, accent)
            box(535, 465, 125, 8, '997AFF')
        elif rule['theme'] == 'satellite':
            box(155, 473, 980, 51, '9B4D15')
            box(155, 575, 980, 1, accent)
        elif rule['theme'] == 'vhs':
            for y in range(475, 630, 6):
                box(156, y, 977, 1, 'FFFFFF', 'E3')
        text(181, 481, 33, f'{channel.number:02d}   {channel.name}', 38, accent)
        for i, (label, title) in enumerate(lines):
            text(182, 535+i*43, 22, label, 13, accent)
            text(382, 529+i*43, 29, title, 39)
    if phase is not None:
        if rule['effect'] == 'wipe':
            box(phase*140, 0, 142, 720, plate, '60')
            box(phase*140+135, 0, 7, 720, accent)
        else:
            box(270, 293, 740, 128, '101010', '24')
            box(295, 377, 690, 3, accent)
            box(295+phase*75, 358, 8, 39, 'FFFFFF')
            text(310, 305, 37, f'CH {channel.number:02d}    {48.25 + phase*7:.2f} MHz', 31, accent)
            for i in range(12):
                box((127*i+phase*37)%1200, (i*37+phase*83)%720, 55+i*21, 2, 'FFFFFF', '88')
    return '\n'.join(parts)


class Identity:
    def __init__(self, tv):
        self.tv, self.local, self.app = tv, tv.local, tv.app
        self.last = ''
        self.clear()

    def show(self, ass):
        if ass != self.last:
            if ass:
                self.app.player.set_overlay(SLOT, ass, osd.WIDTH, osd.HEIGHT)
            else:
                self.app.player.clear_overlay(SLOT)
            self.last = ass

    def clear(self):
        self.show('')
        self.key = self.effect = self.rendered = None
        self.check_at = self.until = 0
        self.announced = False
        self.lines = ()

    def rule(self):
        station = getattr(self.local, 'station', None)
        if station:
            rule = station.rule(self.app.lineup.current)
            if rule.get('theme', 'off') != 'off':
                return rule
        return None

    def titles(self, now, following_only=False):
        label = self.tv._menu.label
        path = self.local.peek(self.app.lineup.current)
        self.lines = () if following_only else ((tr('now'), label(self.app._playing_path)),)
        if path:
            self.lines += ((tr('next'), label(path)),)
        self.until = now + 5

    def sync(self, now, *, zap=False, info=False):
        a, tv = self.app, self.tv
        rule = self.rule()
        if not rule or a.standby or tv.in_break or a._switch_deadline is not None:
            if self.key is not None:
                self.clear()
            return False
        ch = a.lineup.current
        key = (ch.number, a._playing_path, self.local.station.rev)
        if key != self.key:
            self.clear()
            self.key = key
        if zap and rule['effect'] != 'off':
            self.effect = now
        banner = (zap or info) and rule['banner'] and bool(a._playing_path)
        if banner:
            self.titles(now)
        if tv.page or tv._notice or self.local.pairing.active:
            self.show('')
            self.rendered = None
            return banner
        if (rule['announce'] and not self.announced and now >= self.check_at and a._playing_path
                and not self.local.station.paused and not self.local.onair.replaying):
            self.check_at = now + 1
            pos = a.player.get_time_pos()
            duration = self.local.station.duration()
            if pos is not None and math.isfinite(pos) and 0 < pos < duration <= pos + 30:
                self.announced = True
                if now >= self.until:
                    self.titles(now, following_only=True)
        phase = None
        if self.effect is not None:
            phase = int((now-self.effect)*9)
            if phase >= 9:
                self.effect = phase = None
        lines = self.lines if now < self.until else ()
        wall = datetime.now()
        stamp = (wall.month, wall.hour, wall.minute, phase, lines)
        if stamp != self.rendered:
            self.show(frame(rule, ch, wall, lines, phase, not a._playing_path))
            self.rendered = stamp
        return banner
